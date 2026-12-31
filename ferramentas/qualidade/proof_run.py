"""Contrato executável `inspect -> run --approve TOKEN -> verify` com recibo STALE.

Garantias:
- Comandos sempre em `argv` (lista de strings), NUNCA `shell=True`.
- Timeout obrigatório.
- SHA-256 dos inputs, spec e saídas.
- Se qualquer byte da spec, input ou saída mudar (ou desaparecer), `verify` devolve `STALE`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import hmac
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
from typing import Any

from ferramentas.seguranca import safety

NOTA_VALID = "bytes conferem com o recibo; nada foi reexecutado"
NOTA_REEXECUTAR = "para reexecutar: proof inspect SPEC e proof run SPEC --approve TOKEN"
DEFAULT_TIMEOUT_S = 60.0
MAX_TIMEOUT_S = 600.0
_SAFE_ENV_KEYS = ("PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "HOME", "USERPROFILE", "LANG", "LC_ALL", "PYTHONUTF8", "PYTHONIOENCODING")


class ProofError(ValueError):
    """Erro de especificação ou aprovação inválida no proof_run."""


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            bloco = fh.read(65536)
            if not bloco:
                break
            h.update(bloco)
    return h.hexdigest()


def _canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _carregar_spec(spec_path: str | os.PathLike[str]) -> tuple[dict[str, Any], str, pathlib.Path]:
    sp = pathlib.Path(spec_path).resolve()
    if not sp.is_file():
        raise ProofError("arquivo de especificação inexistente")
    raw = sp.read_bytes()
    spec_sha = _sha256_bytes(raw)
    try:
        dados = safety.loads_json(raw, field="spec", check_secrets=True)
    except safety.SafetyError as exc:
        raise ProofError(f"especificação inválida: {exc}") from exc
    if not isinstance(dados, dict):
        raise ProofError("especificação deve ser um objeto JSON")

    spec_id = dados.get("id")
    try:
        safety.safe_id(spec_id, field="id")
    except safety.SafetyError as exc:
        raise ProofError(str(exc)) from exc

    comando = dados.get("comando")
    if not isinstance(comando, list) or not comando or not all(isinstance(x, str) and x for x in comando):
        raise ProofError("campo 'comando' deve ser lista não vazia de strings (argv, sem shell=True)")

    # Marcador explícito e restrito a argv[0]. A resolução vem ANTES do token
    # e permanece no comando exibido/aprovado; nunca substituímos "python"
    # silenciosamente depois da aprovação.
    comando = list(comando)
    if comando[0] == "@python":
        if not sys.executable:
            raise ProofError("interpretador Python atual indisponível")
        executavel = pathlib.Path(sys.executable)
        if not executavel.is_absolute() or not executavel.is_file():
            raise ProofError("interpretador Python atual indisponível")
        comando[0] = str(executavel)

    inputs = dados.get("inputs", [])
    if not isinstance(inputs, list) or not all(isinstance(x, str) and x for x in inputs):
        raise ProofError("campo 'inputs' deve ser lista de strings")

    outputs = dados.get("outputs", [])
    if not isinstance(outputs, list) or not all(isinstance(x, str) and x for x in outputs):
        raise ProofError("campo 'outputs' deve ser lista de strings")

    exigir_outputs_novos = dados.get("exigir_outputs_novos", False)
    if not isinstance(exigir_outputs_novos, bool):
        raise ProofError("campo 'exigir_outputs_novos' deve ser booleano")
    if exigir_outputs_novos and not outputs:
        raise ProofError("exigir_outputs_novos requer pelo menos um output")

    timeout_s = dados.get("timeout_s", DEFAULT_TIMEOUT_S)
    if isinstance(timeout_s, bool) or not isinstance(timeout_s, (int, float)) or timeout_s <= 0 or timeout_s > MAX_TIMEOUT_S:
        raise ProofError(f"campo 'timeout_s' deve estar entre 0 e {MAX_TIMEOUT_S}")

    cwd_raw = dados.get("cwd")
    if cwd_raw is not None:
        if not isinstance(cwd_raw, str) or not cwd_raw.strip():
            raise ProofError("campo 'cwd' inválido")
        cwd = pathlib.Path(cwd_raw)
        if not cwd.is_absolute():
            cwd = (sp.parent / cwd).resolve()
    else:
        cwd = sp.parent

    env_allow = dados.get("env_allow", [])
    if not isinstance(env_allow, list) or not all(isinstance(x, str) and x for x in env_allow):
        raise ProofError("campo 'env_allow' deve ser lista de nomes de variável")

    norm = {
        "id": spec_id,
        "comando": list(comando),
        "cwd": str(cwd),
        "inputs": list(inputs),
        "outputs": list(outputs),
        "exigir_outputs_novos": exigir_outputs_novos,
        "timeout_s": float(timeout_s),
        "env_allow": list(env_allow),
    }
    return norm, spec_sha, cwd


def _resolver_arquivo(rel_or_abs: str, base: pathlib.Path) -> pathlib.Path:
    p = pathlib.Path(rel_or_abs)
    return p if p.is_absolute() else (base / p)


def _hash_lista(itens: list[str], base: pathlib.Path, *, exigir_existir: bool) -> dict[str, str | None]:
    hashes: dict[str, str | None] = {}
    for item in itens:
        alvo = _resolver_arquivo(item, base)
        if alvo.is_file():
            hashes[item] = _sha256_file(alvo)
        elif exigir_existir:
            raise ProofError(f"arquivo obrigatório ausente: {item}")
        else:
            hashes[item] = None
    return hashes


def _verificar_outputs_novos(spec: dict[str, Any], cwd: pathlib.Path) -> None:
    if not spec["exigir_outputs_novos"]:
        return
    for item in spec["outputs"]:
        alvo = _resolver_arquivo(item, cwd)
        if alvo.exists() or alvo.is_symlink():
            raise ProofError(f"output deve estar ausente antes da prova: {item}")


def _verificar_destino_recibo(
    destino: pathlib.Path,
    protegidos: list[pathlib.Path],
    esperado: pathlib.Path | None = None,
) -> pathlib.Path:
    """Checa identidade e caminho antes e depois da execução isolada."""
    try:
        resolvido = destino.resolve()
        if destino.is_symlink() or (esperado is not None and resolvido != esperado):
            raise ProofError("destino do recibo mudou ou e link simbolico")
        for protegido in protegidos:
            if resolvido == protegido.resolve() or (
                destino.exists() and protegido.exists() and destino.samefile(protegido)
            ):
                raise ProofError("recibo nao pode substituir spec, input ou output")
    except (OSError, RuntimeError) as exc:
        raise ProofError("falha ao verificar destino do recibo") from exc
    return resolvido


def _gravar_recibo_atomico(
    destino: pathlib.Path,
    protegidos: list[pathlib.Path],
    esperado: pathlib.Path,
    recibo: dict[str, Any],
) -> None:
    """Troca o nome, nunca escreve no inode existente (inclusive hardlink)."""
    temporario: pathlib.Path | None = None
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
        _verificar_destino_recibo(destino, protegidos, esperado)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destino.parent,
            prefix=".proof-receipt-", delete=False,
        ) as arquivo:
            temporario = pathlib.Path(arquivo.name)
            arquivo.write(json.dumps(recibo, ensure_ascii=False, indent=2) + "\n")
            arquivo.flush()
            os.fsync(arquivo.fileno())
        # Revalida após o comando e imediatamente antes da troca de nome.
        _verificar_destino_recibo(destino, protegidos, esperado)
        os.replace(temporario, destino)
        temporario = None
    except OSError as exc:
        raise ProofError("falha ao gravar recibo atomicamente") from exc
    finally:
        if temporario is not None:
            try:
                temporario.unlink(missing_ok=True)
            except OSError as exc:
                raise ProofError("falha ao limpar recibo temporario") from exc


def _calcular_token(spec_sha: str, spec: dict[str, Any], input_hashes: dict[str, str | None]) -> str:
    payload = {
        "spec_sha256": spec_sha,
        "comando": spec["comando"],
        "cwd": spec["cwd"],
        "inputs": input_hashes,
        "outputs": spec["outputs"],
        "timeout_s": spec["timeout_s"],
    }
    return _sha256_bytes(_canonical_json(payload))[:24]


def inspect_spec(spec_path: str | os.PathLike[str]) -> dict[str, Any]:
    """Inspeciona spec e inputs e devolve o TOKEN determinístico de aprovação."""
    spec, spec_sha, cwd = _carregar_spec(spec_path)
    if not cwd.is_dir():
        raise ProofError("diretório cwd inexistente")
    input_hashes = _hash_lista(spec["inputs"], cwd, exigir_existir=True)
    _verificar_outputs_novos(spec, cwd)
    token = _calcular_token(spec_sha, spec, input_hashes)
    return {
        "status": "INSPECTED",
        "id": spec["id"],
        "spec_sha256": spec_sha,
        "token": token,
        "comando": spec["comando"],
        "cwd": spec["cwd"],
        "inputs": input_hashes,
        "outputs": spec["outputs"],
        "exigir_outputs_novos": spec["exigir_outputs_novos"],
        "timeout_s": spec["timeout_s"],
    }


def run_spec(
    spec_path: str | os.PathLike[str],
    approve_token: str,
    receipt_path: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Executa comando aprovado em `argv` (sem `shell=True`) e grava recibo com SHA-256.

    Snapshot unico em memoria: spec, hash, input_hashes e token sao calculados uma unica vez
    antes da verificacao do approve_token, e o comando executado e exatamente o objeto aprovado.
    """
    sp = pathlib.Path(spec_path).resolve()
    spec, spec_sha, cwd = _carregar_spec(sp)
    if not cwd.is_dir():
        raise ProofError("diretório cwd inexistente")
    input_hashes = _hash_lista(spec["inputs"], cwd, exigir_existir=True)
    token_calculado = _calcular_token(spec_sha, spec, input_hashes)
    if not approve_token or not hmac.compare_digest(str(approve_token), token_calculado):
        raise ProofError("token de aprovação inválido ou desatualizado")

    _verificar_outputs_novos(spec, cwd)
    destino_recibo = pathlib.Path(receipt_path).absolute() if receipt_path is not None else None
    protegidos = [sp, *(
        _resolver_arquivo(nome, cwd) for nome in spec["inputs"] + spec["outputs"]
    )]
    destino_resolvido = (
        _verificar_destino_recibo(destino_recibo, protegidos) if destino_recibo is not None else None
    )

    env = {k: os.environ[k] for k in _SAFE_ENV_KEYS if k in os.environ}
    for k in spec["env_allow"]:
        if k in os.environ:
            env[k] = os.environ[k]

    inicio = time.monotonic()
    timed_out = False
    try:
        proc = subprocess.run(
            spec["comando"],
            cwd=str(cwd),
            shell=False,
            capture_output=True,
            env=env,
            timeout=spec["timeout_s"],
        )
        rc = proc.returncode
        stdout_sha = _sha256_bytes(proc.stdout)
        stderr_sha = _sha256_bytes(proc.stderr)
    except subprocess.TimeoutExpired:
        timed_out = True
        rc = -1
        stdout_sha = _sha256_bytes(b"")
        stderr_sha = _sha256_bytes(b"")
    except OSError as exc:
        raise ProofError(f"falha ao executar comando: {exc.__class__.__name__}") from exc
    duracao = round(time.monotonic() - inicio, 4)

    # O comando pode ter criado um alias para um arquivo protegido: nunca
    # grave um recibo antes de revalidar os nomes e identidades resultantes.
    if destino_recibo is not None:
        _verificar_destino_recibo(destino_recibo, protegidos, destino_resolvido)

    try:
        spec_sha_pos = _sha256_bytes(sp.read_bytes()) if sp.is_file() else None
    except OSError:
        spec_sha_pos = None
    spec_imutavel = spec_sha_pos == spec_sha

    inputs_pos = _hash_lista(spec["inputs"], cwd, exigir_existir=False)
    outputs_hashes = _hash_lista(spec["outputs"], cwd, exigir_existir=False)
    inputs_imutaveis = inputs_pos == input_hashes
    outputs_ok = all(v is not None for v in outputs_hashes.values())
    if spec["exigir_outputs_novos"]:
        outputs_ok = outputs_ok and not any(
            _resolver_arquivo(nome, cwd).is_symlink() for nome in spec["outputs"]
        )

    if not spec_imutavel or not inputs_imutaveis:
        status = "STALE"
    elif timed_out:
        status = "TIMEOUT"
    elif rc == 0 and outputs_ok:
        status = "PASS"
    else:
        status = "FAIL"

    recibo = {
        "versao": 1,
        "id": spec["id"],
        "status": status,
        "spec_sha256": spec_sha,
        "spec_imutavel": spec_imutavel,
        "token": token_calculado,
        "comando": spec["comando"],
        "cwd": spec["cwd"],
        "returncode": rc,
        "duration_s": duracao,
        "inputs": input_hashes,
        "inputs_imutaveis": inputs_imutaveis,
        "outputs": outputs_hashes,
        "outputs_novos_exigidos": spec["exigir_outputs_novos"],
        "stdout_sha256": stdout_sha,
        "stderr_sha256": stderr_sha,
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    if destino_recibo is not None and destino_resolvido is not None:
        _gravar_recibo_atomico(destino_recibo, protegidos, destino_resolvido, recibo)
    return recibo


def verify_receipt(
    spec_path: str | os.PathLike[str],
    receipt_path: str | os.PathLike[str],
) -> dict[str, Any]:
    """Verifica recibo contra spec, inputs e outputs atuais. Qualquer alteração vira STALE."""
    rp = pathlib.Path(receipt_path)
    if not rp.is_file():
        return {"status": "NAO_MEDIDO", "motivos": ["recibo ausente"]}
    try:
        recibo = safety.loads_json(rp.read_bytes(), field="receipt", check_secrets=True)
    except (OSError, safety.SafetyError) as exc:
        return {"status": "STALE", "motivos": [f"recibo inválido: {exc}"]}
    if not isinstance(recibo, dict):
        return {"status": "STALE", "motivos": ["recibo deve ser objeto JSON"]}

    try:
        spec, spec_sha, cwd = _carregar_spec(spec_path)
    except ProofError as exc:
        return {"status": "STALE", "motivos": [f"spec inválida: {exc}"]}

    motivos: list[str] = []
    if recibo.get("spec_sha256") != spec_sha:
        motivos.append("spec alterada desde a execução")
    if spec["exigir_outputs_novos"] and recibo.get("outputs_novos_exigidos") is not True:
        motivos.append("recibo sem pre-condicao de outputs novos")
    if recibo.get("comando") != spec["comando"]:
        motivos.append("comando alterado")

    inputs_atuais = _hash_lista(spec["inputs"], cwd, exigir_existir=False)
    inputs_raw = recibo.get("inputs")
    if inputs_raw is not None and not isinstance(inputs_raw, dict):
        return {"status": "STALE", "id": spec["id"], "motivos": ["recibo corrompido: campo 'inputs' deve ser objeto"]}
    inputs_recibo = inputs_raw or {}
    for nome in sorted(set(inputs_atuais) | set(inputs_recibo)):
        if inputs_atuais.get(nome) != inputs_recibo.get(nome):
            motivos.append(f"input alterado ou ausente: {nome}")

    if spec["exigir_outputs_novos"] and any(
        _resolver_arquivo(nome, cwd).is_symlink() for nome in spec["outputs"]
    ):
        motivos.append("output novo deve ser arquivo regular, nao link simbolico")
    outputs_atuais = _hash_lista(spec["outputs"], cwd, exigir_existir=False)
    outputs_raw = recibo.get("outputs")
    if outputs_raw is not None and not isinstance(outputs_raw, dict):
        return {"status": "STALE", "id": spec["id"], "motivos": ["recibo corrompido: campo 'outputs' deve ser objeto"]}
    outputs_recibo = outputs_raw or {}
    for nome in sorted(set(outputs_atuais) | set(outputs_recibo)):
        if outputs_atuais.get(nome) is None:
            motivos.append(f"output ausente: {nome}")
        elif outputs_atuais.get(nome) != outputs_recibo.get(nome):
            motivos.append(f"output alterado: {nome}")

    if motivos:
        return {"status": "STALE", "id": spec["id"], "motivos": motivos}
    if recibo.get("status") != "PASS" or recibo.get("returncode") != 0:
        return {"status": "FAIL", "id": spec["id"], "motivos": [f"execução original com status {recibo.get('status')}"]}
    return {
        "status": "VALID", "id": spec["id"], "motivos": [],
        "significado": NOTA_VALID, "reexecutar": NOTA_REEXECUTAR,
    }


def cli_proof(argv: list[str] | None = None) -> int:
    """CLI para `inspect`, `run --approve TOKEN` e `verify`."""
    ap = argparse.ArgumentParser(prog="engstack proof")
    sub = ap.add_subparsers(dest="acao", required=True)

    p_ins = sub.add_parser("inspect")
    p_ins.add_argument("spec")
    p_ins.add_argument("--json", action="store_true", dest="em_json")

    p_run = sub.add_parser("run")
    p_run.add_argument("spec")
    p_run.add_argument("--approve", required=True)
    p_run.add_argument("--receipt")
    p_run.add_argument("--json", action="store_true", dest="em_json")

    p_ver = sub.add_parser("verify")
    p_ver.add_argument("spec")
    p_ver.add_argument("--receipt", required=True)
    p_ver.add_argument("--json", action="store_true", dest="em_json")

    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0

    try:
        if args.acao == "inspect":
            res = inspect_spec(args.spec)
            rc = 0
        elif args.acao == "run":
            res = run_spec(args.spec, args.approve, receipt_path=args.receipt)
            rc = 0 if res["status"] == "PASS" else 1
        else:
            res = verify_receipt(args.spec, args.receipt)
            rc = {"VALID": 0, "NAO_MEDIDO": 2}.get(res["status"], 1)
    except ProofError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2

    if args.em_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"status: {res['status']}")
        if res.get("token"):
            print(f"token: {res['token']}")
        for m in res.get("motivos", []):
            print(f"  - {m}")
        if res.get("significado"):
            print(f"  {res['significado']}")
            print(f"  {res['reexecutar']}")
    return rc
