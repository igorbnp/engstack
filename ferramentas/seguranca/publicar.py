"""Exportação allowlist de HEAD para cópia Git limpa isolada.

Garantias:
- Recusa symlinks (120000) e submódulos (160000) entre os permitidos.
- Preserva caminhos, bytes originais de HEAD e modos Git selecionados (100644/100755).
- Seleção por caminhos Git UTF-8; caminhos fora da allowlist não são importados.
- Executa `staged_audit` e `historico` antes de liberar o destino final.
- NUNCA executa `git push` nem `--force`.
- Se bloqueada, mantém a cópia isolada em pasta `.nao-publicar-<uuid>` e retorna erro.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import uuid
from typing import Iterable

from . import historico, pii, safety, staged_audit


def _normalizar_lista(itens: Iterable[str]) -> list[str]:
    """Valida caminhos Git relativos; o nome escolhido nunca é reescrito."""
    if isinstance(itens, (str, bytes, dict)):
        raise staged_audit.GitNaoMedido("allowlist deve conter uma coleção de caminhos")
    try:
        iterator = iter(itens)
    except TypeError as exc:
        raise staged_audit.GitNaoMedido("allowlist deve conter uma coleção de caminhos") from exc
    limpos: list[str] = []
    for item in iterator:
        if not isinstance(item, str) or not item or not item.strip():
            raise staged_audit.GitNaoMedido("item inválido na allowlist")
        try:
            # A validação não converte espaços, separadores nem Unicode.
            item.encode("utf-8", errors="strict")
        except UnicodeError as exc:
            raise staged_audit.GitNaoMedido("item inválido na allowlist") from exc
        if ("\x00" in item or "\\" in item or
                any(parte in {"", ".", ".."} for parte in item.split("/")) or
                (len(item) >= 2 and item[1] == ":")):
            raise staged_audit.GitNaoMedido("item inválido na allowlist")
        limpos.append(item)
    return limpos


def _carregar_allowlist(caminho: pathlib.Path) -> list[str]:
    try:
        bruto = caminho.read_bytes()
        dados = safety.loads_json(bruto, field="publicar.json", check_secrets=True)
    except (OSError, safety.SafetyError) as exc:
        raise staged_audit.GitNaoMedido(f"não leu allowlist: {exc}") from exc
    itens = dados.get("permitidos") if isinstance(dados, dict) else None
    if not isinstance(itens, list) or not itens:
        raise staged_audit.GitNaoMedido("allowlist vazia ou inválida")
    limpos = _normalizar_lista(itens)
    if not limpos:
        raise staged_audit.GitNaoMedido("allowlist sem entradas válidas")
    return limpos


def _esta_permitido(rel: str, allowlist: list[str]) -> bool:
    # ls-tree usa separadores "/" no próprio caminho Git. Não confunda
    # uma barra invertida literal da origem com um separador de diretório.
    return any(rel == p or rel.startswith(p + "/") for p in allowlist)


def _repo_sujo(repo: pathlib.Path) -> bool:
    # -z devolve nomes Git literais; sem renames, cada registro contém um
    # único nome. Ignorar apenas vivo/ real, nunca um caminho parecido.
    proc = staged_audit.run_git(repo, "--no-replace-objects", "status", "--porcelain", "-z", "--no-renames")
    for entry in proc.stdout.split(b"\0"):
        if not entry:
            continue
        if len(entry) < 4 or entry[2:3] != b" ":
            return True
        caminho = entry[3:]
        if caminho == b"vivo" or caminho.startswith(b"vivo/"):
            continue
        return True
    return False


def _git_local(
    dest: pathlib.Path, *args: str, env: dict[str, str], entrada: bytes | None = None
) -> bytes:
    try:
        proc = subprocess.run(
            ["git", "-C", str(dest), *args],
            input=entrada, capture_output=True, env=env,
            timeout=staged_audit.TIMEOUT_GIT,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise staged_audit.GitNaoMedido(f"git local falhou: {exc.__class__.__name__}") from exc
    if proc.returncode != 0:
        raise staged_audit.GitNaoMedido(f"git local falhou ({args[0]}): código {proc.returncode}")
    return proc.stdout


def _ler_arvore(
    repo: pathlib.Path, ref: str, allowlist: list[str] | None = None
) -> dict[str, tuple[str, str]]:
    """Lê caminhos/objetos originais; filtra por bytes antes de decodificar nomes."""
    bruto = staged_audit.run_git(repo, "--no-replace-objects", "ls-tree", "-r", "-z", ref).stdout
    arvore: dict[str, tuple[str, str]] = {}
    try:
        prefixos = None if allowlist is None else [p.encode("utf-8") for p in allowlist]
        for raw in bruto.split(b"\0"):
            if not raw:
                continue
            meta, caminho_bruto = raw.split(b"\t", 1)
            if prefixos is not None and not any(
                caminho_bruto == p or caminho_bruto.startswith(p + b"/") for p in prefixos
            ):
                # Nome não portável fora do escopo não bloqueia nem entra na cópia.
                continue
            caminho = caminho_bruto.decode("utf-8", errors="strict")
            modo, _tipo, objeto = meta.decode("ascii").split()
            if not caminho or caminho in arvore:
                raise ValueError("caminho inválido ou duplicado")
            arvore[caminho] = (modo, objeto)
    except (UnicodeError, ValueError) as exc:
        raise staged_audit.GitNaoMedido("não foi possível ler a árvore Git selecionada sem perdas") from exc
    return arvore


def _montar_indice(
    repo: pathlib.Path, staging: pathlib.Path, selecionados: dict[str, tuple[str, str]],
    env: dict[str, str],
) -> tuple[dict[str, tuple[str, str]], str]:
    """Importa só blobs selecionados e modos, sem filtros, ignores ou histórico da origem."""
    esperado = {}
    registros = []
    for caminho, (modo, objeto) in selecionados.items():
        bruto = staged_audit.run_git(repo, "--no-replace-objects", "cat-file", "blob", objeto).stdout
        # Recalcula o OID com o formato de objetos da origem, sem escrever nela.
        # Comparar só com o hash novo do destino não prova identidade original.
        confirmado = staged_audit.run_git(
            repo, "--no-replace-objects", "hash-object", "--stdin", "--no-filters", entrada=bruto
        ).stdout.strip()
        if confirmado != objeto.encode("ascii"):
            raise staged_audit.GitNaoMedido("bytes do blob divergem do objeto selecionado em HEAD")
        novo_objeto = _git_local(
            staging, "hash-object", "-w", "--stdin", "--no-filters", env=env, entrada=bruto
        ).decode("ascii").strip()
        esperado[caminho] = (modo, novo_objeto)
        registros.append(f"{modo} {novo_objeto}\t{caminho}\0".encode("utf-8"))
    _git_local(staging, "update-index", "-z", "--index-info", env=env, entrada=b"".join(registros))
    arvore = _git_local(staging, "write-tree", env=env).decode("ascii").strip()
    if _ler_arvore(staging, arvore) != esperado:
        raise staged_audit.GitNaoMedido("índice da cópia diverge da árvore selecionada")
    return esperado, arvore


def _materializar(
    staging: pathlib.Path, selecionados: dict[str, tuple[str, str]],
) -> None:
    """Materializa os bytes já auditados; modo de execução no índice vale também no Windows."""
    for caminho, (modo, objeto) in selecionados.items():
        alvo = staging / caminho
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_bytes(staged_audit.run_git(staging, "--no-replace-objects", "cat-file", "blob", objeto).stdout)
        if modo == "100755" and os.name == "posix":
            permissoes = alvo.stat().st_mode & 0o777
            # Acrescenta execução a quem tem leitura, sem ampliar acesso concedido pelo umask.
            alvo.chmod(permissoes | ((permissoes & 0o444) >> 2))


def exportar_copia_limpa(
    repo: str | pathlib.Path,
    destino: str | pathlib.Path,
    *,
    permitidos: Iterable[str] | None = None,
    caminho_lista: str | pathlib.Path | None = None,
    pessoal: str | pathlib.Path | None = None,
    permitir_sem_pii_local: bool = False,
    autor: str = "Exportador",
    email: str = "exportador@example.invalid",
) -> dict:
    """Exporta apenas caminhos permitidos de HEAD para repositório novo, audita e nunca envia."""
    repo_path = pathlib.Path(repo)
    final = pathlib.Path(destino)

    if final.exists():
        return {"veredito": "NAO_MEDIDO", "motivo": "destino já existe", "achados": []}
    if not repo_path.is_dir() or not (repo_path / ".git").exists():
        return {"veredito": "NAO_MEDIDO", "motivo": "origem não é repositório Git", "achados": []}

    nomes, emails, nomes_status = pii.carregar_nomes_locais(pessoal)
    if nomes_status == "NAO_MEDIDO" and not permitir_sem_pii_local:
        return {
            "veredito": "NAO_MEDIDO",
            "motivo": (
                "lista local de PII ausente ou invalida (nomes_pessoais_status=NAO_MEDIDO); "
                "informe --pessoal/--pii-config valido ou --permitir-sem-pii-local"
            ),
            "achados": [],
            "nomes_pessoais_status": nomes_status,
        }

    staging = None
    try:
        if _repo_sujo(repo_path):
            raise staged_audit.GitNaoMedido("há mudanças não commitadas na origem")

        if permitidos is not None:
            allowlist = _normalizar_lista(permitidos)
            if not allowlist:
                raise staged_audit.GitNaoMedido("allowlist vazia")
        else:
            lista_arq = pathlib.Path(caminho_lista) if caminho_lista else (repo_path / "publicar.json")
            allowlist = _carregar_allowlist(lista_arq)

        entradas = _ler_arvore(repo_path, "HEAD", allowlist)
        ausentes = [p for p in allowlist if not any(_esta_permitido(c, [p]) for c in entradas)]
        if ausentes:
            raise staged_audit.GitNaoMedido(
                f"allowlist referencia caminhos inexistentes em HEAD: {', '.join(ausentes)}"
            )

        selecionados = entradas
        for caminho, (modo, _objeto) in selecionados.items():
            if modo == "120000":
                return {
                    "veredito": "RECUSADO",
                    "motivo": "symlink entre os permitidos: exportação recusada",
                    "achados": [{"tipo": "symlink", "caminho": caminho, "linha": 1}],
                    "nomes_pessoais_status": nomes_status,
                }
            if modo == "160000":
                return {
                    "veredito": "RECUSADO",
                    "motivo": "submódulo entre os permitidos: exportação recusada",
                    "achados": [{"tipo": "submodulo", "caminho": caminho, "linha": 1}],
                    "nomes_pessoais_status": nomes_status,
                }

            if modo not in ("100644", "100755"):
                raise staged_audit.GitNaoMedido("modo Git não suportado entre os permitidos")

        staging = final.with_name(f".nao-publicar-{uuid.uuid4().hex}")
        staging.mkdir(parents=True)

        env = staged_audit.git_env()
        env["GIT_AUTHOR_NAME"] = autor
        env["GIT_AUTHOR_EMAIL"] = email
        env["GIT_COMMITTER_NAME"] = autor
        env["GIT_COMMITTER_EMAIL"] = email

        _git_local(staging, "init", "-q", env=env)
        _git_local(staging, "config", "core.autocrlf", "false", env=env)
        esperado, arvore_validada = _montar_indice(repo_path, staging, selecionados, env)
    except (staged_audit.GitNaoMedido, OSError) as exc:
        return {
            "veredito": "NAO_MEDIDO",
            "motivo": str(exc) if isinstance(exc, staged_audit.GitNaoMedido) else "falha de E/S na cópia",
            **({"copia_isolada": str(staging)} if staging is not None and staging.is_dir() else {}),
            "achados": [],
            "nomes_pessoais_status": nomes_status,
        }

    aud_staged = staged_audit.auditar_staged(
        staging, nomes=nomes, emails=emails, nomes_status=nomes_status
    )
    if aud_staged["veredito"] != "LIMPO":
        return {
            "veredito": aud_staged["veredito"],
            "motivo": "bloqueado na auditoria staged da cópia",
            "copia_isolada": str(staging),
            "achados": aud_staged["achados"],
            "nomes_pessoais_status": nomes_status,
        }

    try:
        if (aud_staged["arquivos_staged"] != len(esperado)
                or aud_staged["blobs_lidos"] != len(esperado)):
            raise staged_audit.GitNaoMedido("auditoria staged não cobriu toda a árvore selecionada")
        _materializar(staging, esperado)
        _git_local(
            staging, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "copia limpa para publicar",
            env=env,
        )
        arvore_final = staged_audit.run_git(staging, "rev-parse", "HEAD^{tree}").stdout.decode("ascii").strip()
        if arvore_final != arvore_validada:
            raise staged_audit.GitNaoMedido("commit da cópia diverge da árvore selecionada e auditada")
    except (staged_audit.GitNaoMedido, OSError) as exc:
        return {
            "veredito": "NAO_MEDIDO",
            "motivo": str(exc) if isinstance(exc, staged_audit.GitNaoMedido) else "falha de E/S na cópia",
            "copia_isolada": str(staging),
            "achados": [],
            "nomes_pessoais_status": nomes_status,
        }

    aud_hist = historico.varrer_historico(
        staging, nomes=nomes, emails=emails, nomes_status=nomes_status, verificar_gitdir=True
    )
    if aud_hist["veredito"] != "LIMPO":
        return {
            "veredito": aud_hist["veredito"],
            "motivo": "bloqueado na auditoria de histórico da cópia",
            "copia_isolada": str(staging),
            "achados": aud_hist["achados"],
            "nomes_pessoais_status": nomes_status,
        }

    if final.exists():
        return {
            "veredito": "NAO_MEDIDO",
            "motivo": "destino passou a existir durante a exportação",
            "copia_isolada": str(staging),
            "achados": [],
            "nomes_pessoais_status": nomes_status,
        }
    staging.rename(final)
    return {
        "veredito": "LIMPO",
        "destino": str(final),
        "arquivos_exportados": len(selecionados),
        "achados": [],
        "nomes_pessoais_status": nomes_status,
        "enviado": False,
    }


def cli_publicar(argv: list[str] | argparse.Namespace | None = None) -> int:
    """CLI de exportação allowlist para cópia limpa (nunca envia para remoto).

    Aceita tanto lista `argv` quanto `argparse.Namespace` (usado por `engstack.py publicar`).
    """
    if isinstance(argv, argparse.Namespace):
        repo = getattr(argv, "repo", ".")
        destino = getattr(argv, "destino", None)
        lista = getattr(argv, "lista", None) or getattr(argv, "allowlist", None)
        pessoal = getattr(argv, "pessoal", None) or getattr(argv, "pii_config", None)
        permitir_sem_pii_local = bool(getattr(argv, "permitir_sem_pii_local", False))
        autor = getattr(argv, "autor", "Exportador")
        email = getattr(argv, "email", "exportador@example.invalid")
        em_json = bool(getattr(argv, "em_json", False) or getattr(argv, "json", False))
        if not destino:
            print("erro: destino não informado", file=sys.stderr)
            return 2
    else:
        ap = argparse.ArgumentParser(prog="engstack publicar")
        ap.add_argument("repo", help="repositório Git de origem")
        ap.add_argument("--destino", required=True, help="pasta de destino da cópia limpa (não deve existir)")
        ap.add_argument("--lista", "--allowlist", dest="lista", help="arquivo JSON com {'permitidos': [...]}")
        ap.add_argument("--pessoal", "--pii-config", dest="pessoal", help="arquivo local com nomes/emails pessoais")
        ap.add_argument(
            "--permitir-sem-pii-local",
            action="store_true",
            help="permite exportar mesmo sem lista local de PII (ex.: CI/testes sinteticos)",
        )
        ap.add_argument("--autor", default="Exportador")
        ap.add_argument("--email", default="exportador@example.invalid")
        ap.add_argument("--json", action="store_true", dest="em_json")
        try:
            args = ap.parse_args(argv)
        except SystemExit as exc:
            return 2 if exc.code else 0
        repo = args.repo
        destino = args.destino
        lista = args.lista
        pessoal = args.pessoal
        permitir_sem_pii_local = args.permitir_sem_pii_local
        autor = args.autor
        email = args.email
        em_json = args.em_json

    resultado = exportar_copia_limpa(
        repo,
        destino,
        caminho_lista=lista,
        pessoal=pessoal,
        permitir_sem_pii_local=permitir_sem_pii_local,
        autor=autor,
        email=email,
    )
    if em_json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        print(f"veredito: {resultado['veredito']}")
        if resultado.get("motivo"):
            print(f"motivo: {resultado['motivo']}", file=sys.stderr)
        if resultado.get("copia_isolada"):
            print(f"copia_isolada: {resultado['copia_isolada']}", file=sys.stderr)
        for a in resultado.get("achados", []):
            print(f"  {a.get('caminho', '?')}:{a.get('linha', '?')}: {a.get('tipo', '?')}")
        if resultado["veredito"] == "LIMPO":
            print(f"copia pronta em {resultado['destino']} (nao enviou nada)")

    if resultado["veredito"] == "LIMPO":
        return 0
    if resultado["veredito"] == "RECUSADO":
        return 1
    return 2
