"""Exportação allowlist de HEAD para cópia Git limpa isolada.

Garantias:
- Recusa symlinks (120000) e submódulos (160000) entre os permitidos.
- Executa `staged_audit` e `historico` antes de liberar o destino final.
- NUNCA executa `git push` nem `--force`.
- Se bloqueada, mantém a cópia isolada em pasta `.nao-publicar-<uuid>` e retorna erro.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
import uuid
from typing import Iterable

from . import historico, pii, safety, staged_audit


def _normalizar_lista(itens: Iterable[str]) -> list[str]:
    limpos: list[str] = []
    for raw in itens:
        item = str(raw).replace("\\", "/").strip().strip("/")
        if not item:
            continue
        if ".." in item.split("/") or item.startswith("/") or (len(item) >= 2 and item[1] == ":"):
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
    norm = rel.replace("\\", "/")
    return any(norm == p or norm.startswith(p + "/") for p in allowlist)


def _repo_sujo(repo: pathlib.Path) -> bool:
    proc = staged_audit.run_git(repo, "status", "--porcelain", "-z")
    for entry in proc.stdout.decode("utf-8", errors="replace").split("\0"):
        if not entry.strip():
            continue
        caminho = entry[3:].replace("\\", "/").strip()
        if caminho == "vivo" or caminho.startswith("vivo/"):
            continue
        return True
    return False


def _git_local(dest: pathlib.Path, *args: str, env: dict[str, str]) -> None:
    proc = subprocess.run(
        ["git", "-C", str(dest), *args],
        capture_output=True,
        env=env,
        timeout=staged_audit.TIMEOUT_GIT,
    )
    if proc.returncode != 0:
        raise staged_audit.GitNaoMedido(f"git local falhou ({args[0]}): código {proc.returncode}")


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

        arvore = staged_audit.run_git(repo_path, "ls-tree", "-r", "-z", "HEAD").stdout.decode(
            "utf-8", errors="replace"
        )
        entradas: list[tuple[str, str]] = []
        for raw in arvore.split("\0"):
            if not raw.strip() or "\t" not in raw:
                continue
            meta, caminho = raw.split("\t", 1)
            modo = meta.split()[0]
            entradas.append((modo, caminho))

        existem = [c for _m, c in entradas]
        ausentes = [p for p in allowlist if not any(_esta_permitido(c, [p]) for c in existem)]
        if ausentes:
            raise staged_audit.GitNaoMedido(
                f"allowlist referencia caminhos inexistentes em HEAD: {', '.join(ausentes)}"
            )

        selecionados = [(m, c) for m, c in entradas if _esta_permitido(c, allowlist)]
        for modo, caminho in selecionados:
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

        staging = final.with_name(f".nao-publicar-{uuid.uuid4().hex}")
        staging.mkdir(parents=True)
        for _modo, caminho in selecionados:
            alvo = staging / caminho
            alvo.parent.mkdir(parents=True, exist_ok=True)
            alvo.write_bytes(staged_audit.run_git(repo_path, "show", f"HEAD:{caminho}").stdout)

        env = staged_audit.git_env()
        env["GIT_AUTHOR_NAME"] = autor
        env["GIT_AUTHOR_EMAIL"] = email
        env["GIT_COMMITTER_NAME"] = autor
        env["GIT_COMMITTER_EMAIL"] = email

        _git_local(staging, "init", "-q", env=env)
        _git_local(staging, "config", "core.autocrlf", "false", env=env)
        _git_local(staging, "add", "-A", env=env)
    except staged_audit.GitNaoMedido as exc:
        return {
            "veredito": "NAO_MEDIDO",
            "motivo": str(exc),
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
        _git_local(
            staging, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "copia limpa para publicar",
            env=env,
        )
    except staged_audit.GitNaoMedido as exc:
        return {
            "veredito": "NAO_MEDIDO",
            "motivo": str(exc),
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
