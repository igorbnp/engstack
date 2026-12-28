"""Varredura de blobs do histórico Git e segurança estática de pacotes `.git`.

Inclui:
- `varrer_pacote_git`: inspeciona `.git/hooks` e `.git/config` sem executar o Git no repo não confiável.
- `varrer_historico`: varre todos os blobs (`git rev-list --objects --all`), metadados de commits,
  tags anotadas e nomes de arquivos sem ecoar segredos/PII.
"""
from __future__ import annotations

import os
import pathlib
import re
from typing import Iterable

from . import pii, safety, staged_audit

_RX_GIT_CONFIG_PERIGOSO = re.compile(
    r"(?im)^\s*(?:(?:core\.)?(?:hookspath|fsmonitor|sshcommand|pager|editor|askpass|"
    r"(?:credential\.)?helper|alias\.[^=\s]+)|(?:diff\.)?external|filter\.[^=\s]+)\s*="
    r"|^\s*\[(?:filter\s+|alias\s*\])"
)


def _eh_atalho_fs(p: pathlib.Path) -> bool:
    try:
        st = os.lstat(p)
    except OSError:
        return False
    return p.is_symlink() or bool(getattr(st, "st_file_attributes", 0) & 0x400)


def _achado(tipo: str, caminho: str, linha: int, conteudo: bytes | str = b"", **extra) -> dict:
    item = {
        "tipo": tipo,
        "caminho": caminho,
        "linha": linha,
        "marca": safety.marca_segura(tipo, caminho, linha, conteudo),
    }
    item.update(extra)
    return item


def varrer_pacote_git(raiz: str | os.PathLike[str], rel_base: str = "") -> list[dict]:
    """Inspeciona `.git/hooks` e `.git/config` diretamente no filesystem (sem rodar Git)."""
    gitdir = pathlib.Path(raiz) / ".git"
    if not gitdir.exists():
        return []
    if _eh_atalho_fs(gitdir):
        return [_achado("atalho_gitdir", f"{rel_base}.git", 1, "gitdir")]
    if gitdir.is_file():
        return []
    if not gitdir.is_dir():
        return []

    achados: list[dict] = []
    hooks = gitdir / "hooks"
    cfg = gitdir / "config"

    for item in (hooks, cfg):
        if os.path.lexists(item) and _eh_atalho_fs(item):
            achados.append(_achado("atalho_gitdir", f"{rel_base}.git/{item.name}", 1, item.name))

    if hooks.is_dir() and not _eh_atalho_fs(hooks):
        for p in sorted(hooks.iterdir(), key=lambda x: x.name.lower()):
            rel = f"{rel_base}.git/hooks/{p.name}"
            if _eh_atalho_fs(p):
                achados.append(_achado("atalho_hook", rel, 1, p.name))
                continue
            if p.name.endswith(".sample") or not p.is_file():
                continue
            try:
                bruto = p.read_bytes()
            except OSError:
                bruto = b""
            achados.append(_achado("gancho_git", rel, 1, bruto, hook=p.name))

    if cfg.is_file() and not _eh_atalho_fs(cfg):
        try:
            bruto = cfg.read_bytes()
        except OSError:
            bruto = b""
        texto = bruto.decode("utf-8", errors="replace")
        for numero, linha in enumerate(texto.splitlines(), start=1):
            if _RX_GIT_CONFIG_PERIGOSO.search(linha):
                achados.append(_achado("config_git_perigosa", f"{rel_base}.git/config", numero, bruto))

    return achados


def _exigir_repo_completo(repo: pathlib.Path) -> None:
    if not repo.is_dir():
        raise staged_audit.GitNaoMedido("alvo inexistente ou não é pasta")
    if not (repo / ".git").exists():
        raise staged_audit.GitNaoMedido("pasta sem repositório Git")
    raso = staged_audit.run_git(repo, "rev-parse", "--is-shallow-repository").stdout
    if raso.decode("utf-8", errors="replace").strip().lower() == "true" or (repo / ".git" / "shallow").is_file():
        raise staged_audit.GitNaoMedido("histórico raso: não é possível provar limpo")


def _varrer_metadados(
    repo: pathlib.Path,
    nomes_rx,
    emails: list[str],
    caminhos_objs: list[str],
) -> list[dict]:
    achados: list[dict] = []
    proc = staged_audit.run_git(
        repo, "log", "--all", "--format=%h%x00%an%x00%ae%x00%cn%x00%ce%x00%B%x00",
        check=True,
    )
    partes = proc.stdout.decode("utf-8", errors="replace").split("\x00")
    i = 0
    while i + 5 < len(partes):
        commit, an, ae, cn, ce, corpo = partes[i : i + 6]
        commit = commit.strip()
        if commit:
            for campo, valor in (
                ("autor", an),
                ("autor-email", ae),
                ("committer", cn),
                ("committer-email", ce),
                ("mensagem", corpo),
            ):
                if not valor:
                    continue
                for tipo in pii.varrer_linha_pii(valor, nomes_rx=nomes_rx, emails_extra=emails):
                    achados.append(_achado(tipo, campo, 1, valor, commit=commit, commits=[commit]))
        i += 6

    refs = staged_audit.run_git(
        repo, "for-each-ref", "refs/tags", "--format=%(objecttype) %(objectname)",
        check=True,
    )
    for linha in refs.stdout.decode("utf-8", errors="replace").splitlines():
        bits = linha.split()
        if len(bits) >= 2 and bits[0] == "tag":
            tag_raw = staged_audit.run_git(repo, "cat-file", "-p", bits[1]).stdout
            tag_txt = tag_raw.decode("utf-8", errors="replace")
            for tipo in pii.varrer_linha_pii(tag_txt, nomes_rx=nomes_rx, emails_extra=emails):
                achados.append(_achado(tipo, "tag", 1, tag_raw, commit=bits[1][:7], commits=[bits[1][:7]]))

    vistos: set[str] = set()
    for caminho in caminhos_objs:
        if not caminho or caminho in vistos:
            continue
        vistos.add(caminho)
        proibido = staged_audit.verificar_arquivo_proibido(caminho)
        if proibido:
            achados.append(_achado(proibido, caminho, 1, caminho))
        for tipo in pii.varrer_linha_pii(caminho, nomes_rx=nomes_rx, emails_extra=emails):
            achados.append(_achado(tipo, "nome-arquivo", 1, caminho))
    return achados


def varrer_historico(
    repo: str | os.PathLike[str],
    *,
    nomes: Iterable[str] = (),
    emails: Iterable[str] = (),
    nomes_status: str | None = None,
    verificar_gitdir: bool = True,
) -> dict:
    """Varre `.git` (hooks/config), todos os blobs do histórico, metadados e tags."""
    repo_path = pathlib.Path(repo)
    nomes_list = [str(n).strip() for n in nomes if str(n).strip()]
    emails_list = [str(e).strip() for e in emails if str(e).strip()]
    status_nomes = nomes_status if nomes_status is not None else ("OK" if nomes_list else "NAO_MEDIDO")

    achados: list[dict] = []
    if verificar_gitdir:
        achados.extend(varrer_pacote_git(repo_path))

    try:
        _exigir_repo_completo(repo_path)
        saida_objs = staged_audit.run_git(repo_path, "rev-list", "--objects", "--all").stdout
    except staged_audit.GitNaoMedido as exc:
        if achados:
            return {
                "veredito": "RECUSADO",
                "motivo": str(exc),
                "achados": achados,
                "lidos": 0,
                "pulados": 0,
                "nomes_pessoais_status": status_nomes,
            }
        return {
            "veredito": "NAO_MEDIDO",
            "motivo": str(exc),
            "achados": [],
            "lidos": 0,
            "pulados": 0,
            "nomes_pessoais_status": status_nomes,
        }

    caminhos: dict[str, list[str]] = {}
    todos_caminhos: list[str] = []
    for linha in saida_objs.decode("utf-8", errors="replace").splitlines():
        partes = linha.split(" ", 1)
        if len(partes) == 2 and partes[1]:
            caminhos.setdefault(partes[0], []).append(partes[1])
            todos_caminhos.append(partes[1])
        elif partes and partes[0]:
            caminhos.setdefault(partes[0], [])

    if not caminhos:
        return {
            "veredito": "NAO_MEDIDO" if not achados else "RECUSADO",
            "motivo": "histórico vazio ou sem objetos",
            "achados": achados,
            "lidos": 0,
            "pulados": 0,
            "nomes_pessoais_status": status_nomes,
        }

    try:
        shas = sorted(caminhos)
        checagem = staged_audit.run_git(
            repo_path,
            "cat-file",
            "--batch-check=%(objectname) %(objecttype) %(objectsize)",
            "--buffer",
            entrada=("\n".join(shas) + "\n").encode("ascii"),
        ).stdout
        blobs_shas: list[str] = []
        linhas_checagem = checagem.decode("utf-8", errors="replace").splitlines()
        for linha in linhas_checagem:
            linha_limpa = linha.rstrip()
            if linha_limpa.endswith(" missing"):
                sha_ausente = linha_limpa.split()[0] if linha_limpa.split() else "?"
                raise staged_audit.GitNaoMedido(
                    f"objeto ausente no banco Git (cat-file --batch-check): {sha_ausente[:12]}"
                )
            partes = linha_limpa.split()
            if len(partes) == 3 and partes[1] == "blob":
                blobs_shas.append(partes[0])
            elif len(partes) < 2 or partes[1] not in ("blob", "tree", "commit", "tag"):
                raise staged_audit.GitNaoMedido(
                    "resposta inesperada do git cat-file --batch-check"
                )
        if len(linhas_checagem) != len(shas):
            raise staged_audit.GitNaoMedido(
                "resposta incompleta do git cat-file --batch-check"
            )
        if not blobs_shas:
            return {
                "veredito": "NAO_MEDIDO" if not achados else "RECUSADO",
                "motivo": "nenhum blob no histórico",
                "achados": achados,
                "lidos": 0,
                "pulados": 0,
                "nomes_pessoais_status": status_nomes,
            }
        blobs = staged_audit._ler_blobs_batch(repo_path, blobs_shas)
    except staged_audit.GitNaoMedido as exc:
        return {
            "veredito": "NAO_MEDIDO" if not achados else "RECUSADO",
            "motivo": str(exc),
            "achados": achados,
            "lidos": 0,
            "pulados": 0,
            "nomes_pessoais_status": status_nomes,
        }

    nomes_rx = pii.compilar_nomes(nomes_list)
    lidos = 0
    pulados = 0
    try:
        for sha in blobs_shas:
            conteudo = blobs.get(sha)
            if conteudo is None:
                raise staged_audit.GitNaoMedido(f"blob não pôde ser lido: {sha[:12]}")
            caminho_principal = (caminhos.get(sha) or ["?"])[0]
            if staged_audit._eh_so_por_fora(caminho_principal, conteudo):
                pulados += 1
            lidos += 1
            encontrados = staged_audit._varrer_conteudo_blob(
                caminho_principal, conteudo, nomes_list, nomes_rx, emails_list
            )
            for item in encontrados:
                item["blob"] = sha
                item["caminhos"] = caminhos.get(sha, [])
                achados.append(item)

        # Mapeia commits para achados vindos de blobs (fail-closed em erro Git)
        for item in achados:
            if "blob" in item and "commits" not in item:
                proc = staged_audit.run_git(
                    repo_path, "log", "--all", "--format=%h", f"--find-object={item['blob']}",
                    check=True,
                )
                item["commits"] = sorted(set(proc.stdout.decode("utf-8", errors="replace").split()))

        achados.extend(_varrer_metadados(repo_path, nomes_rx, emails_list, todos_caminhos))
    except staged_audit.GitNaoMedido as exc:
        return {
            "veredito": "NAO_MEDIDO" if not achados else "RECUSADO",
            "motivo": str(exc),
            "achados": achados,
            "lidos": lidos,
            "pulados": pulados,
            "nomes_pessoais_status": status_nomes,
        }

    veredito = "RECUSADO" if achados else "LIMPO"
    return {
        "veredito": veredito,
        "achados": achados,
        "lidos": lidos,
        "pulados": pulados,
        "nomes_pessoais_status": status_nomes,
    }
