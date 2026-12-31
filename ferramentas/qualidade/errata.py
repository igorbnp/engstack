"""Registro e verificação de Errata executável.

Vincula:
- ID da falha
- Commit defeituoso (e opcionalmente commit de correção)
- Teste de contraprova executável (`argv`, sem `shell=True`) que falha antes / passa depois
- Digest SHA-256 de integridade da entrada e do arquivo de teste.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import Any

from ferramentas.seguranca import safety

_HEX_SHA_RX = re.compile(r"^[0-9a-fA-F]{7,40}$")
_REGISTRY_LOCK_TIMEOUT_S = 10.0
_MAX_TIMEOUT_S = 86400.0


class ErrataError(ValueError):
    """Erro de validação ou integridade do registro de Errata."""


class ContraprovaNaoPassou(ErrataError):
    """A contraprova não passa agora; a errata não pode ser marcada corrigida."""


def _canonical_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _calcular_digest(entry: dict[str, Any]) -> str:
    base = {k: v for k, v in entry.items() if k != "digest"}
    return hashlib.sha256(_canonical_bytes(base)).hexdigest()


def _interpretar_registro(conteudo: bytes) -> dict[str, Any]:
    # Escrita e leitura usam o mesmo parser estrito e o mesmo teto em bytes.
    try:
        dados = safety.loads_json(conteudo, field="errata", check_secrets=True)
    except safety.SafetyError as exc:
        raise ErrataError(f"registro inválido: {exc}") from exc
    if not isinstance(dados, dict) or not isinstance(dados.get("entradas"), list):
        raise ErrataError("estrutura de registro de errata inválida")
    if type(dados.get("versao")) is not int or dados["versao"] != 1:
        raise ErrataError("versão de registro de errata inválida")
    return dados


def _carregar_registro(registro_path: pathlib.Path) -> dict[str, Any]:
    if not registro_path.exists():
        return {"versao": 1, "entradas": []}
    try:
        return _interpretar_registro(registro_path.read_bytes())
    except OSError as exc:
        raise ErrataError(f"registro inválido: {exc}") from exc


def _achados_estrutura(reg: dict[str, Any]) -> list[dict[str, Any]]:
    """Schema v1 e digest, sem abrir arquivos de contraprova nem executar argv."""
    achados: list[dict[str, Any]] = []
    vistos: set[str] = set()
    for idx, entry in enumerate(reg["entradas"]):
        if not isinstance(entry, dict):
            achados.append({"tipo": "entrada_invalida", "indice": idx})
            continue
        try:
            eid = safety.safe_id(entry.get("id"), field="id")
        except safety.SafetyError:
            eid = f"idx-{idx}"
            achados.append({"tipo": "id_invalido", "indice": idx})
        if eid in vistos:
            achados.append({"tipo": "id_duplicado", "id": eid})
        vistos.add(eid)
        try:
            safety.safe_text(entry.get("titulo"), field="titulo", allow_newlines=False, max_len=240)
        except safety.SafetyError:
            achados.append({"tipo": "titulo_invalido", "id": eid})
        if entry.get("status") not in ("aberta", "corrigida"):
            achados.append({"tipo": "status_invalido", "id": eid})
        if not isinstance(entry.get("criado_em"), str) or not entry["criado_em"]:
            achados.append({"tipo": "criado_em_invalido", "id": eid})
        if entry.get("digest") != _calcular_digest(entry):
            achados.append({"tipo": "digest_adulterado", "id": eid})

        commit_def = entry.get("commit_defeituoso")
        if not isinstance(commit_def, str) or not _HEX_SHA_RX.fullmatch(commit_def):
            achados.append({"tipo": "commit_invalido", "id": eid})
        commit_correcao = entry.get("commit_correcao")
        if commit_correcao is not None and (
            not isinstance(commit_correcao, str) or not _HEX_SHA_RX.fullmatch(commit_correcao)
        ):
            achados.append({"tipo": "commit_correcao_invalido", "id": eid})

        cp = entry.get("contraprova")
        if not isinstance(cp, dict):
            achados.append({"tipo": "contraprova_ausente", "id": eid})
            continue
        argv = cp.get("argv")
        if not isinstance(argv, list) or not argv or not all(isinstance(x, str) and x for x in argv):
            achados.append({"tipo": "argv_invalido", "id": eid})
        tp_raw = cp.get("teste_path")
        if not isinstance(tp_raw, str) or not tp_raw:
            achados.append({"tipo": "teste_path_invalido", "id": eid})
        sha = cp.get("teste_sha256")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            achados.append({"tipo": "teste_sha256_invalido", "id": eid})
        if cp.get("esperado_antes") != "fail" or cp.get("esperado_depois") != "pass":
            achados.append({"tipo": "expectativa_invalida", "id": eid})
    return achados


def _sincronizar_diretorio(pasta: pathlib.Path) -> None:
    """Confirma a troca do nome no diretorio em POSIX, quando suportado."""
    if os.name != "posix":
        # O fsync do arquivo (no Windows, _commit) continua obrigatorio;
        # Python nao fornece aqui o equivalente portavel para diretorios.
        return
    fd = os.open(pasta, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _gravar_registro(registro_path: pathlib.Path, registro: dict[str, Any]) -> None:
    """Publica uma unica versao completa; o chamador mantem a trava lateral."""
    try:
        conteudo = (json.dumps(registro, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    except (TypeError, ValueError, RecursionError) as exc:
        raise ErrataError("registro final não serializável em JSON UTF-8") from exc
    # Valide os bytes finais, inclusive o teto do leitor e entradas antigas,
    # antes de criar o temporário ou tocar a versão autoritativa.
    dados = _interpretar_registro(conteudo)
    achados = _achados_estrutura(dados)
    if achados:
        tipos = ", ".join(sorted({a["tipo"] for a in achados}))
        raise ErrataError(f"estrutura de registro final inválida: {tipos}")
    try:
        st = registro_path.stat()
    except FileNotFoundError:
        st = None
    if st is not None:
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            raise ErrataError("registro deve ser arquivo regular sem outros hardlinks")
        if not os.access(registro_path, os.W_OK):
            raise ErrataError("registro sem permissao de escrita")
    fd, nome = tempfile.mkstemp(
        prefix=f".{registro_path.name}.", suffix=".tmp", dir=registro_path.parent,
    )
    tmp = pathlib.Path(nome)
    try:
        with os.fdopen(fd, "wb") as arquivo:
            arquivo.write(conteudo)
            arquivo.flush()
            if st is not None and os.name == "posix":
                # Mantem as permissoes do arquivo existente sem reusar seu inode.
                os.fchmod(arquivo.fileno(), stat.S_IMODE(st.st_mode))
            os.fsync(arquivo.fileno())
        # Ponto de publicacao: antes, falhas nao alteram o arquivo antigo;
        # depois, o registro novo ja pode estar visivel aos leitores.
        from ferramentas.memoria.modelo import trocar_arquivo

        trocar_arquivo(tmp, registro_path)
        try:
            _sincronizar_diretorio(registro_path.parent)
        except OSError as exc:
            raise ErrataError(
                "registro substituido, durabilidade nao confirmada; verifique o ID antes de repetir"
            ) from exc
    finally:
        # Inclusive interrupcoes trataveis antes de replace. Um kill abrupto
        # pode deixar temporario orfao, que nunca e lido como registro.
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


def _marcar_python_atual(argv: list[str]) -> list[str]:
    """Grava '@python' quando argv[0] e o interpretador atual, como proof_run.py."""
    if argv[0] == "@python" or not sys.executable:
        return list(argv)
    try:
        alvo = argv[0] if os.path.dirname(argv[0]) else shutil.which(argv[0])
        if alvo and os.path.samefile(alvo, sys.executable):
            return ["@python", *argv[1:]]
    except OSError:
        pass
    return list(argv)


def _resolver_python(argv: list[str]) -> list[str]:
    """Troca o marcador '@python' pelo interpretador atual na hora de executar."""
    if argv[0] != "@python":
        return list(argv)
    executavel = pathlib.Path(sys.executable or "")
    if not executavel.is_absolute() or not executavel.is_file():
        raise ErrataError("interpretador Python atual indisponível")
    return [str(executavel), *argv[1:]]


def _git(pasta: pathlib.Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    # Variaveis herdadas de um hook apontariam para outro repositorio.
    env = {
        k: v for k, v in os.environ.items()
        if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")
    }
    env["LC_ALL"] = "C"
    try:
        return subprocess.run(
            ["git", "-C", str(pasta), *args], capture_output=True, env=env, timeout=60, shell=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ErrataError(f"falha ao executar git: {exc.__class__.__name__}") from exc


def _raiz_git(pasta: pathlib.Path) -> pathlib.Path | None:
    """Raiz do repositorio que contem `pasta`; None quando nao ha repositorio."""
    proc = _git(pasta, "rev-parse", "--show-toplevel")
    if proc.returncode == 0:
        return pathlib.Path(proc.stdout.decode("utf-8", "replace").strip()).resolve()
    if b"not a git repository" in proc.stderr:
        return None
    raise ErrataError("git nao conseguiu ler o repositorio")


def _exigir_commit(raiz: pathlib.Path, sha: str, campo: str) -> None:
    if _git(raiz, "cat-file", "-e", f"{sha}^{{commit}}").returncode != 0:
        raise ErrataError(f"{campo} não existe no repositório atual: {sha}")


def registrar_errata(
    registro_path: str | os.PathLike[str],
    *,
    id: str,
    titulo: str,
    commit_defeituoso: str,
    teste_path: str | os.PathLike[str],
    argv: list[str],
    commit_correcao: str | None = None,
    status: str = "aberta",
    base_dir: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Adiciona uma entrada executável e íntegra ao arquivo JSON de Errata."""
    safety.safe_id(id, field="id")
    safety.safe_text(titulo, field="titulo", allow_newlines=False, max_len=240)
    if not _HEX_SHA_RX.match(commit_defeituoso):
        raise ErrataError("commit_defeituoso deve ser SHA hexadecimal (7-40 chars)")
    if commit_correcao is not None and not _HEX_SHA_RX.match(commit_correcao):
        raise ErrataError("commit_correcao deve ser SHA hexadecimal (7-40 chars)")
    if status not in ("aberta", "corrigida"):
        raise ErrataError("status deve ser 'aberta' ou 'corrigida'")
    if not isinstance(argv, list) or not argv or not all(isinstance(x, str) and x for x in argv):
        raise ErrataError("argv deve ser lista não vazia de strings (sem shell=True)")
    argv = _marcar_python_atual(argv)

    caminho_informado = pathlib.Path(registro_path)
    base = pathlib.Path(base_dir) if base_dir is not None else caminho_informado.parent
    # Uma unica identidade de trava mesmo para caminho absoluto/relativo
    # ou symlink estavel. O diretorio e considerado confiavel.
    rp = caminho_informado.resolve()
    tp = pathlib.Path(teste_path)
    alvo_teste = tp if tp.is_absolute() else (base / tp)
    if not alvo_teste.is_file():
        raise ErrataError("arquivo de teste de contraprova não encontrado")

    raiz = _raiz_git(base)
    if raiz is not None:
        _exigir_commit(raiz, commit_defeituoso, "commit_defeituoso")
        if commit_correcao is not None:
            _exigir_commit(raiz, commit_correcao, "commit_correcao")

    # Reusa a trava local ja adotada pelo EngStack (fcntl/msvcrt + RLock).
    # Importacao local: nao ativa nem consulta memoria e mantem leitura isolada.
    from ferramentas.memoria.modelo import ErroLock, trava_arquivo

    lock_path = rp.with_name(f".{rp.name}.lock")
    try:
        with trava_arquivo(lock_path, timeout_s=_REGISTRY_LOCK_TIMEOUT_S):
            reg = _carregar_registro(rp)
            if any(e.get("id") == id for e in reg["entradas"] if isinstance(e, dict)):
                raise ErrataError(f"errata com id '{id}' já existe")

            try:
                teste_rel = alvo_teste.resolve().relative_to(base.resolve()).as_posix()
            except ValueError:
                teste_rel = str(tp).replace("\\", "/")

            entry: dict[str, Any] = {
                "id": id,
                "titulo": titulo,
                "commit_defeituoso": commit_defeituoso.lower(),
                "commit_correcao": commit_correcao.lower() if commit_correcao else None,
                "status": status,
                "contraprova": {
                    "teste_path": teste_rel,
                    "teste_sha256": _sha256_file(alvo_teste),
                    "argv": list(argv),
                    "esperado_antes": "fail",
                    "esperado_depois": "pass",
                },
                "criado_em": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            entry["digest"] = _calcular_digest(entry)
            reg["entradas"].append(entry)
            _gravar_registro(rp, reg)
            return entry
    except ErroLock as exc:
        raise ErrataError("registro ocupado; tente novamente sem alterar o ID") from exc


def verificar_integridade_errata(
    registro_path: str | os.PathLike[str],
    *,
    base_dir: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Verifica integridade de todas as entradas e hashes dos testes de contraprova."""
    _, parecer = _ler_e_verificar(pathlib.Path(registro_path), base_dir)
    return parecer


def _ler_e_verificar(
    rp: pathlib.Path, base_dir: str | os.PathLike[str] | None
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    if not rp.is_file():
        return None, {"veredito": "RECUSADO", "achados": [{"tipo": "registro_ausente"}], "total": 0}
    try:
        reg = _carregar_registro(rp)
    except ErrataError as exc:
        return None, {"veredito": "RECUSADO", "achados": [{"tipo": "registro_invalido", "detalhe": str(exc)}], "total": 0}

    return reg, _verificar_registro(reg, rp, base_dir)


def _verificar_registro(
    reg: dict[str, Any], rp: pathlib.Path, base_dir: str | os.PathLike[str] | None
) -> dict[str, Any]:
    base = pathlib.Path(base_dir) if base_dir is not None else rp.parent
    achados = _achados_estrutura(reg)

    # Integridade dos arquivos de teste é uma checagem separada da
    # estrutura do registro; a escrita não abre contraprovas antigas.
    for idx, entry in enumerate(reg["entradas"]):
        if not isinstance(entry, dict):
            continue
        eid = str(entry.get("id") or f"idx-{idx}")
        cp = entry.get("contraprova")
        if not isinstance(cp, dict):
            continue
        tp_raw = cp.get("teste_path")
        if not isinstance(tp_raw, str) or not tp_raw:
            continue
        tp = pathlib.Path(tp_raw)
        alvo = tp if tp.is_absolute() else (base / tp)
        if not alvo.is_file():
            achados.append({"tipo": "teste_ausente", "id": eid, "teste_path": tp_raw})
        elif _sha256_file(alvo) != cp.get("teste_sha256"):
            achados.append({"tipo": "teste_adulterado", "id": eid, "teste_path": tp_raw})

    return {
        "veredito": "RECUSADO" if achados else "INTEGRO",
        "achados": achados,
        "total": len(reg["entradas"]),
    }


def executar_contraprova(
    entry: dict[str, Any],
    *,
    cwd: str | os.PathLike[str] | None = None,
    timeout_s: float = 60.0,
) -> dict[str, Any]:
    """Executa o comando de contraprova sem `shell=True` e retorna `pass`/`fail`/`timeout`."""
    if (
        isinstance(timeout_s, bool)
        or not isinstance(timeout_s, (int, float))
        or not (0 < timeout_s <= _MAX_TIMEOUT_S)
    ):
        raise ErrataError(f"timeout_s deve ser número finito entre (0, {int(_MAX_TIMEOUT_S)}]")
    cp = entry.get("contraprova") if isinstance(entry, dict) else None
    if not isinstance(cp, dict):
        raise ErrataError("entrada sem contraprova")
    argv = cp.get("argv")
    if not isinstance(argv, list) or not argv or not all(isinstance(x, str) and x for x in argv):
        raise ErrataError("argv inválido na contraprova")
    try:
        proc = subprocess.run(
            _resolver_python(argv),
            cwd=str(cwd) if cwd is not None else None,
            shell=False,
            capture_output=True,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return {"resultado": "timeout", "returncode": -1}
    except OSError as exc:
        raise ErrataError(f"falha ao executar contraprova: {exc.__class__.__name__}") from exc
    return {
        "resultado": "pass" if proc.returncode == 0 else "fail",
        "returncode": proc.returncode,
    }


def executar_no_commit_defeituoso(
    entry: dict[str, Any],
    *,
    base: pathlib.Path,
    cwd: str | os.PathLike[str],
    timeout_s: float = 60.0,
) -> dict[str, Any]:
    """Executa a contraprova numa worktree temporaria do commit defeituoso.

    O arquivo de teste atual (ja conferido pelo hash) e copiado para a worktree,
    porque normalmente ele nasce depois do defeito. A worktree e sempre removida.
    """
    raiz = _raiz_git(base)
    if raiz is None:
        raise ErrataError("--antes exige um repositório git")
    sha = entry["commit_defeituoso"]
    _exigir_commit(raiz, sha, "commit_defeituoso")
    try:
        cwd_rel = pathlib.Path(cwd).resolve().relative_to(raiz)
    except ValueError as exc:
        raise ErrataError("--antes exige --cwd dentro do repositório") from exc
    teste = pathlib.Path(entry["contraprova"]["teste_path"])
    teste = (teste if teste.is_absolute() else base / teste).resolve()

    pasta = pathlib.Path(tempfile.mkdtemp(prefix="engstack_antes_")).resolve()
    wt = pasta / "wt"
    criada = False
    try:
        if _git(raiz, "worktree", "add", "--detach", str(wt), sha).returncode != 0:
            raise ErrataError("não foi possível criar a worktree do commit defeituoso")
        criada = True
        try:
            if teste.is_relative_to(raiz):
                destino = wt / teste.relative_to(raiz)
                # Um link no commit antigo nao pode levar a copia para fora.
                if not destino.parent.resolve().is_relative_to(wt):
                    raise ErrataError("caminho do teste sai da worktree")
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.unlink(missing_ok=True)
                shutil.copyfile(teste, destino)
        except OSError as exc:
            raise ErrataError("não foi possível copiar o teste para a worktree") from exc
        dir_exec = wt / cwd_rel
        if not dir_exec.is_dir():
            raise ErrataError("diretório de execução não existe no commit defeituoso")
        return executar_contraprova(entry, cwd=dir_exec, timeout_s=timeout_s)
    finally:
        falhou = criada and _git(raiz, "worktree", "remove", "--force", str(wt)).returncode != 0
        shutil.rmtree(pasta, ignore_errors=True)
        # Com a pasta ja apagada, o git ainda precisa esquecer esta worktree.
        if falhou and _git(raiz, "worktree", "remove", "--force", str(wt)).returncode != 0:
            print(f"aviso: worktree temporaria nao removida: {wt}", file=sys.stderr)


def corrigir_errata(
    registro_path: str | os.PathLike[str],
    *,
    id: str,
    commit_correcao: str,
    base_dir: str | os.PathLike[str] | None = None,
    cwd: str | os.PathLike[str] | None = None,
    timeout_s: float = 60.0,
) -> dict[str, Any]:
    """Marca a errata como corrigida somente se a contraprova passa agora."""
    if not _HEX_SHA_RX.fullmatch(commit_correcao):
        raise ErrataError("commit_correcao deve ser SHA hexadecimal (7-40 chars)")
    caminho = pathlib.Path(registro_path)
    base = pathlib.Path(base_dir) if base_dir is not None else caminho.parent
    rp = caminho.resolve()

    def ler_alvo() -> tuple[dict[str, Any], dict[str, Any]]:
        reg, ver = _ler_e_verificar(rp, base)
        if reg is None or ver["veredito"] != "INTEGRO":
            raise ErrataError("registro ou contraprova falhou na verificacao de integridade")
        alvo = next((e for e in reg["entradas"] if e.get("id") == id), None)
        if alvo is None:
            raise ErrataError(f"errata '{id}' nao encontrada")
        return reg, alvo

    _, alvo = ler_alvo()
    raiz = _raiz_git(base)
    if raiz is not None:
        _exigir_commit(raiz, commit_correcao, "commit_correcao")
    # A contraprova roda fora da trava; o digest e reconferido antes de gravar.
    res = executar_contraprova(alvo, cwd=cwd if cwd is not None else base, timeout_s=timeout_s)
    if res["resultado"] != "pass":
        raise ContraprovaNaoPassou(
            f"contraprova não passa agora ({res['resultado']}, rc={res['returncode']}); errata não alterada"
        )

    from ferramentas.memoria.modelo import ErroLock, trava_arquivo

    try:
        with trava_arquivo(rp.with_name(f".{rp.name}.lock"), timeout_s=_REGISTRY_LOCK_TIMEOUT_S):
            reg, atual = ler_alvo()
            if atual["digest"] != alvo["digest"]:
                raise ErrataError("entrada mudou durante a contraprova; tente novamente")
            anterior = {k: atual.get(k) for k in ("status", "commit_correcao", "digest")}
            anterior["substituido_em"] = dt.datetime.now(dt.timezone.utc).isoformat()
            atual["historico"] = [*atual.get("historico", []), anterior]
            atual["status"] = "corrigida"
            atual["commit_correcao"] = commit_correcao.lower()
            atual["digest"] = _calcular_digest(atual)
            _gravar_registro(rp, reg)
            return atual
    except ErroLock as exc:
        raise ErrataError("registro ocupado; tente novamente sem alterar o ID") from exc


def _emitir_errata(payload: dict[str, Any], em_json: bool) -> None:
    if em_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    if "veredito" in payload:
        print(f"errata verificar: {payload['veredito']} (total={payload.get('total', 0)})")
        for achado in payload.get("achados", []):
            print(f"  - {achado}")
    elif "resultado" in payload:
        print(f"errata executar [{payload.get('id', '?')}]: {payload['resultado']} (rc={payload.get('returncode')})"
              f" antes: {payload['antes']}")
        if payload.get("motivo"):
            print(f"  - {payload['motivo']}")
    elif "historico" in payload:
        print(f"errata corrigir: {payload.get('id', '?')} ({payload.get('status', '?')})")
    else:
        print(f"errata registrar: {payload.get('id', '?')} ({payload.get('status', '?')})")


def _timeout_positivo(raw: str) -> float:
    try:
        valor = float(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"timeout deve ser número finito entre (0, {int(_MAX_TIMEOUT_S)}]") from exc
    if not math.isfinite(valor) or valor <= 0 or valor > _MAX_TIMEOUT_S:
        raise argparse.ArgumentTypeError(f"timeout deve ser número finito entre (0, {int(_MAX_TIMEOUT_S)}]")
    return valor


def cli_errata(argv: list[str] | None = None) -> int:
    """CLI para registrar, verificar e executar contraprovas de Errata."""
    ap = argparse.ArgumentParser(prog="engstack errata")
    sub = ap.add_subparsers(dest="acao", required=True)

    p_reg = sub.add_parser("registrar", help="Adiciona uma entrada executavel ao registro JSON.")
    p_reg.add_argument("--registro", required=True, help="Caminho do registro JSON de erratas.")
    p_reg.add_argument("--id", required=True, help="Identificador unico da errata (ex.: ERR-001).")
    p_reg.add_argument("--titulo", required=True, help="Resumo curto da falha.")
    p_reg.add_argument("--commit-defeituoso", required=True, help="SHA hexadecimal do commit defeituoso.")
    p_reg.add_argument("--teste", required=True, help="Caminho do arquivo de teste de contraprova.")
    p_reg.add_argument("--commit-correcao", default=None, help="SHA hexadecimal do commit corrigido.")
    p_reg.add_argument("--status", choices=("aberta", "corrigida"), default="aberta")
    p_reg.add_argument("--base-dir", default=None, help="Diretorio base para resolver teste_path.")
    p_reg.add_argument("--json", action="store_true", dest="em_json")
    p_reg.add_argument(
        "cmd_argv",
        nargs=argparse.REMAINDER,
        help="Comando argv da contraprova (use -- antes de flags do comando).",
    )

    p_ver = sub.add_parser("verificar", help="Verifica integridade e hashes do registro de Errata.")
    p_ver.add_argument("--registro", required=True, help="Caminho do registro JSON de erratas.")
    p_ver.add_argument("--base-dir", default=None, help="Diretorio base para resolver teste_path.")
    p_ver.add_argument("--json", action="store_true", dest="em_json")

    p_exe = sub.add_parser("executar", help="Valida integridade da entrada e executa sua contraprova.")
    p_exe.add_argument("--registro", required=True, help="Caminho do registro JSON de erratas.")
    p_exe.add_argument("--id", required=True, help="ID da errata a executar.")
    p_exe.add_argument("--base-dir", default=None, help="Diretorio base para validar teste_path.")
    p_exe.add_argument("--cwd", default=None, help="Diretorio de execucao do comando (padrao: --base-dir ou pasta do registro).")
    p_exe.add_argument("--timeout", type=_timeout_positivo, default=60.0, help="Timeout finito positivo em segundos.")
    p_exe.add_argument("--antes", action="store_true",
                       help="Exige que a contraprova falhe no commit defeituoso (worktree temporaria).")
    p_exe.add_argument("--json", action="store_true", dest="em_json")

    p_cor = sub.add_parser("corrigir", help="Marca a errata como corrigida se a contraprova passa agora.")
    p_cor.add_argument("--registro", required=True, help="Caminho do registro JSON de erratas.")
    p_cor.add_argument("--id", required=True, help="ID da errata corrigida.")
    p_cor.add_argument("--commit-correcao", required=True, help="SHA hexadecimal do commit corrigido.")
    p_cor.add_argument("--base-dir", default=None, help="Diretorio base para validar teste_path.")
    p_cor.add_argument("--cwd", default=None, help="Diretorio de execucao do comando (padrao: --base-dir ou pasta do registro).")
    p_cor.add_argument("--timeout", type=_timeout_positivo, default=60.0, help="Timeout finito positivo em segundos.")
    p_cor.add_argument("--json", action="store_true", dest="em_json")

    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0

    if args.acao == "registrar":
        cmd = list(args.cmd_argv)
        if cmd and cmd[0] == "--":
            cmd = cmd[1:]
        try:
            entry = registrar_errata(
                args.registro,
                id=args.id,
                titulo=args.titulo,
                commit_defeituoso=args.commit_defeituoso,
                teste_path=args.teste,
                argv=cmd,
                commit_correcao=args.commit_correcao,
                status=args.status,
                base_dir=args.base_dir,
            )
        except (ErrataError, safety.SafetyError) as exc:
            print(f"erro: {exc}", file=sys.stderr)
            return 2
        _emitir_errata(entry, args.em_json)
        return 0

    if args.acao == "verificar":
        res = verificar_integridade_errata(args.registro, base_dir=args.base_dir)
        _emitir_errata(res, args.em_json)
        return 0 if res["veredito"] == "INTEGRO" else 1

    if args.acao == "corrigir":
        try:
            entry = corrigir_errata(
                args.registro,
                id=args.id,
                commit_correcao=args.commit_correcao,
                base_dir=args.base_dir,
                cwd=args.cwd,
                timeout_s=args.timeout,
            )
        except ContraprovaNaoPassou as exc:
            print(f"erro: {exc}", file=sys.stderr)
            return 1
        except (ErrataError, safety.SafetyError) as exc:
            print(f"erro: {exc}", file=sys.stderr)
            return 2
        _emitir_errata(entry, args.em_json)
        return 0

    # acao == "executar": fail-closed antes de disparar o subprocesso.
    rp = pathlib.Path(args.registro)
    reg, ver = _ler_e_verificar(rp, args.base_dir)
    if reg is None or ver["veredito"] != "INTEGRO":
        print("erro: registro ou contraprova falhou na verificacao de integridade", file=sys.stderr)
        if args.em_json:
            print(json.dumps(ver, ensure_ascii=False, indent=2))
        return 2
    alvo = next((e for e in reg["entradas"] if isinstance(e, dict) and e.get("id") == args.id), None)
    if alvo is None:
        print(f"erro: errata '{args.id}' nao encontrada", file=sys.stderr)
        return 2
    cwd = args.cwd if args.cwd is not None else (args.base_dir if args.base_dir is not None else str(rp.parent))
    antes = "NAO_MEDIDO"
    try:
        if args.antes:
            base = pathlib.Path(args.base_dir) if args.base_dir is not None else rp.parent
            antes = executar_no_commit_defeituoso(alvo, base=base, cwd=cwd, timeout_s=args.timeout)["resultado"]
        res_exec = executar_contraprova(alvo, cwd=cwd, timeout_s=args.timeout)
    except ErrataError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2
    payload = {"id": args.id, **res_exec, "antes": antes}
    antes_recusado = args.antes and antes != "fail"
    if antes_recusado:
        payload["motivo"] = "contraprova nao falhou no commit defeituoso"
    _emitir_errata(payload, args.em_json)
    return 0 if res_exec["resultado"] == "pass" and not antes_recusado else 1
