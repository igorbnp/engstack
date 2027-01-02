"""Sonda Git somente leitura para identidade do checkout atribuido.

Detecta colisao acidental de gitfile/copias, nao autentica a origem do repositorio.
O SHA esperado vem do orquestrador, nao deve ser derivado do proprio alvo.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess


class CheckoutError(Exception):
    """Uma precondicao da prova nao foi atendida."""


# Env Git inherited from a hook/job can redirect repository or index resolution.
_REDIRECT = {
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_NAMESPACE", "GIT_CONFIG", "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS",
    "GIT_REPLACE_REF_BASE", "GIT_EXTERNAL_DIFF",
}


def _run(root: Path, *args: str, ok_codes: tuple[int, ...] = (0,), input_bytes: bytes | None = None, quiet: bool = False) -> bytes:
    try:
        p = subprocess.run(
            ["git", "--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false",
             "-c", "core.untrackedCache=false", "-C", str(root), *args],
            input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            timeout=15, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CheckoutError("Git indisponivel ou consulta excedeu o limite.") from exc
    if p.returncode not in ok_codes or quiet and p.stderr:
        # Do not dump repo config, paths, or arbitrary stderr.
        raise CheckoutError("Consulta Git recusada; confirme raiz e registro.")
    return p.stdout


def _line(raw: bytes) -> bytes:
    # Git prints exactly one line terminator. A POSIX filename may end in LF
    # or CR; stripping all whitespace changes the assigned path.
    eol = b"\r\n" if os.name == "nt" and raw.endswith(b"\r\n") else b"\n"
    if not raw.endswith(eol):
        raise CheckoutError("Git nao retornou terminador esperado.")
    return raw[:-len(eol)]


def _path(raw: bytes) -> Path:
    try:
        return Path(os.fsdecode(raw)).resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as exc:
        raise CheckoutError("Caminho Git nao resolvido.") from exc


def _hex(raw: bytes) -> str:
    result = raw.decode("ascii", errors="replace").strip()
    if not re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", result):
        raise CheckoutError("Git nao retornou SHA completo.")
    return result


def _location(path: str | Path) -> tuple[Path, Path, Path]:
    root = _path(os.fsencode(path))
    if not root.is_dir() or not (root / ".git").exists():
        raise CheckoutError("Informe a raiz exata de um checkout Git nao bare.")
    if _run(root, "rev-parse", "--is-inside-work-tree").strip() != b"true":
        raise CheckoutError("Alvo nao e uma arvore de trabalho.")
    if _path(_line(_run(root, "rev-parse", "--show-toplevel"))) != root:
        raise CheckoutError("Raiz Git diverge da pasta atribuida.")
    admin = _path(_line(_run(root, "rev-parse", "--absolute-git-dir")))
    common = _path(_line(_run(root, "rev-parse", "--path-format=absolute",
                        "--git-common-dir")))
    # rev-parse alone accepts copied gitfiles redirecting to another worktree.
    # The common repository's registry must identify this exact path, not the
    # path of the original folder. NUL framing handles whitespace/newlines.
    records = _run(root, "worktree", "list", "--porcelain", "-z").split(b"\0")
    registered = []
    for record in records:
        if record.startswith(b"worktree "):
            registered.append(Path(os.fsdecode(record[len(b"worktree "):])).resolve())
    if registered.count(root) != 1:
        if admin == common and admin in registered and (root / ".git").is_file():
            raise CheckoutError("Administracao Git separada sem vinculo verificavel a raiz; layout nao suportado. Use clone convencional ou worktree registrado.")
        raise CheckoutError("Pasta nao coincide com um checkout registrado no Git.")
    return root, admin, common


def _check_relevant_filters(root: Path, paths: list[bytes]) -> None:
    # Config alone is not enough (Git LFS is globally installed in many CI
    # runners). Match configured executable drivers to actual tracked paths,
    # without invoking clean/process. Check both working and cached attributes.
    configured = _run(root, "config", "--includes", "--null", "--name-only",
                      "--get-regexp", r"^filter\..*\.(clean|process)$", ok_codes=(0, 1), quiet=True)
    if not configured or not paths:
        return
    if not configured.endswith(b"\0"):
        raise CheckoutError("Configuracao de filtros Git incompleta.")
    drivers = set()
    for key in configured[:-1].split(b"\0"):
        if not key.startswith(b"filter.") or not key.endswith((b".clean", b".process")):
            raise CheckoutError("Configuracao de filtros Git nao reconhecida.")
        drivers.add(key[len(b"filter."):].rsplit(b".", 1)[0])
    # Batches bound command output and avoid argv limits; NUL records preserve
    # filenames with spaces, line breaks and Unicode.
    for offset in range(0, len(paths), 4096):
        batch = paths[offset:offset + 4096]
        stdin = b"\0".join(batch) + b"\0"
        for cached in (False, True):
            raw = _run(root, "check-attr", *(("--cached",) if cached else ()),
                       "-z", "--stdin", "filter", input_bytes=stdin, quiet=True)
            fields = raw.split(b"\0")
            if fields[-1] != b"" or len(fields) != 3 * len(batch) + 1:
                raise CheckoutError("Atributos Git incompletos; status nao executado.")
            for i, path in enumerate(batch):
                name, attr, value = fields[3*i:3*i+3]
                if name != path or attr != b"filter":
                    raise CheckoutError("Atributos Git divergem do indice; status nao executado.")
                if value in drivers:
                    raise CheckoutError("Filtros Git clean/process aplicaveis; status nao executado.")


def verify_checkout(
    repo: str | Path, *, head: str, source: str | Path | None = None,
    clean: bool = False, branch: str | None = None,
) -> dict[str, object]:
    """Verifica raiz, registro, SHA e (opcional) isolamento e limpeza."""
    if any(key in os.environ for key in _REDIRECT):
        raise CheckoutError("Ambiente contem redirecionamento Git; use sessao limpa.")
    if not re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", head):
        raise CheckoutError("Informe o SHA completo e esperado da atribuicao.")
    root, admin, common = _location(repo)
    if _run(root, "for-each-ref", "--format=%(refname)", "refs/replace/"):
        raise CheckoutError("Repositorio contem refs de substituicao; prova do SHA canonico recusada.")
    actual = _hex(_run(root, "rev-parse", "--verify", "HEAD"))
    if actual != head:
        raise CheckoutError("HEAD nao corresponde ao SHA esperado.")
    tree = _hex(_run(root, "rev-parse", "--verify", "HEAD^{tree}"))
    if branch is not None:
        expected = os.fsencode("refs/heads/" + branch)
        if _line(_run(root, "symbolic-ref", "HEAD")) != expected:
            raise CheckoutError("Branch atual nao coincide com a atribuicao.")
        registered = _run(root, "worktree", "list", "--porcelain", "-z").split(b"\0")
        if registered.count(b"branch " + expected) != 1:
            raise CheckoutError("Branch atribuida esta registrada em mais de um checkout.")
    if source is not None:
        original, original_admin, original_common = _location(source)
        if original == root or original_admin == admin:
            raise CheckoutError("Alvo reutiliza a raiz ou administracao Git da origem.")
        isolation = "worktree-registrado" if common == original_common else "repositorio-distinto"
    else:
        isolation = "NAO_MEDIDO"
    # Nested repositories have their own config/filter environment. The small
    # checkout guard cannot promise a read-only clean scan of nested Gitlinks.
    indexed = _run(root, "ls-files", "--stage", "-z").split(b"\0")
    if any(entry.startswith(b"160000 ") for entry in indexed):
        raise CheckoutError("Checkout com submodulos Git nao suportado por esta sonda.")
    paths = _run(root, "ls-files", "-z")
    if paths and not paths.endswith(b"\0"):
        raise CheckoutError("Indice Git incompleto; status nao executado.")
    _check_relevant_filters(root, list(dict.fromkeys(paths[:-1].split(b"\0"))) if paths else [])
    dirty = bool(_run(root, "status", "--porcelain=v1", "-z",
                      "--untracked-files=all", "--ignore-submodules=none"))
    tracked = _run(root, "ls-files", "-v", "-z").split(b"\0")
    hidden = any(row[:1] == b"S" or row[:1].islower() for row in tracked)
    if clean and hidden:
        raise CheckoutError("Indice contem flags que podem ocultar modificacoes.")
    if _hex(_run(root, "rev-parse", "--verify", "HEAD")) != actual:
        raise CheckoutError("HEAD mudou durante a consulta; repita em fatia congelada.")
    if clean and dirty:
        raise CheckoutError("Checkout de prova contem alteracoes ou arquivos nao rastreados.")
    return {
        "status": "PASSOU", "head": actual, "tree": tree,
        "isolamento": isolation, "limpo": not dirty and not hidden,
        "branch": "PASSOU" if branch is not None else "NAO_MEDIDO",
    }


def cli_checkout(args: argparse.Namespace) -> int:
    try:
        result = verify_checkout(
            args.repo, head=args.head, source=args.source, clean=args.clean, branch=args.branch,
        )
    except CheckoutError as exc:
        print(json.dumps({"status": "FALHOU", "motivo": str(exc)}, ensure_ascii=False))
        return 2
    except (OSError, RuntimeError, ValueError):
        print(json.dumps({"status": "FALHOU", "motivo": "Falha ao resolver checkout."}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0
