"""Verificador opt-in de manifesto *declarado* de artefato local já revisado.

Não descobre dependências, não importa/instala/executa bytes, não consulta rede,
não atualiza hashes, não analisa licenças, CVEs, assinatura ou procedência.
Usar somente em uma raiz de artefato explícita, isolada e congelada.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import unicodedata
from typing import Any

from . import safety

MAX_MANIFEST = 512 * 1024
MAX_ENTRIES = 4096
MAX_DEPTH = 16
MAX_BYTES = 512 * 1024 * 1024
HEX = re.compile(r"[a-f0-9]{64}")
REV = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
EXACT_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+~-]{0,95}")
KINDS = {"first-party", "direct", "transitive", "asset", "toolchain"}
SCOPES = {"shipped", "external-runtime", "build"}
DOS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


class InventoryError(ValueError):
    def __init__(self, code: str, status: str = "FALHOU") -> None:
        self.code, self.status = code, status
        super().__init__(code)


def reject(condition: bool, code: str, status: str = "FALHOU") -> None:
    if condition:
        raise InventoryError(code, status)


def exact_fields(obj: Any, names: set[str]) -> bool:
    return isinstance(obj, dict) and set(obj) == names


def relative_path(value: Any) -> str:
    # Only names inside an explicit exported tree; no credential/config areas.
    s = safety.safe_text(value, max_len=300, allow_newlines=False, allow_tabs=False)
    parts = s.split("/")
    reject(unicodedata.normalize("NFC", s) != s, "PATH_INVALID")
    for part in parts:
        low = part.casefold()
        deny_name = (
            low.startswith(".") or low in {"credentials", "secrets", "private", "home", "users"}
            or low.endswith((".pem", ".p12", ".pfx", ".key", ".kdbx", ".env"))
            or low.startswith(("id_" + "rsa", "id_" + "ed25519", "credentials.", "secrets."))
        )
        reject(
            not part or deny_name or part[-1:] in {".", " "}
            or part.split(".", 1)[0].upper() in DOS_RESERVED
            or bool(re.search(r'[\\:*?"<>|]', part)), "PATH_INVALID"
        )
    # Invalid syntax/policy always fails; a well-formed over-deep path is a budget refusal.
    reject(len(parts) > MAX_DEPTH, "DEPTH_LIMIT", "NAO_MEDIDO")
    return s


def unresolved_license(value: str) -> bool:
    """Recognize common uncertainty markers, not a license or SPDX validator.

    Normalization is used only to identify placeholders; no declaration is rewritten.
    Both a bare placeholder and one embedded in a claimed expression count as uncertain.
    """
    text = unicodedata.normalize("NFKD", value).casefold()
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    canonical = re.sub(r"[^a-z0-9]+", " ", text).strip()
    if canonical in {"", "na", "n a", "none", "not applicable", "not available", "no assertion", "not reviewed", "not assessed", "not verified", "not known",
                     "a definir", "a confirmar", "nao informado", "nao informada",
                     "nao aplicavel", "nao revisado", "nao revisada", "sem licenca", "to be determined"}:
        return True
    markers = {"tbd", "unknown", "noassertion", "unlicensed", "unlicenced",
               "pending", "unreviewed", "unverified", "undetermined", "desconhecido", "desconhecida",
               "pendente", "indefinido", "indefinida"}
    if markers.intersection(canonical.split()):
        return True
    # Multi-word placeholders may occur after a claimed concrete license.
    return bool(re.search(r"\b(?:n a|no assertion|not applicable|not available|not reviewed|not assessed|not verified|not known|a definir|a confirmar|nao informado|nao informada|nao aplicavel|nao revisado|nao revisada|sem licenca|to be determined)\b", canonical))


def is_reparse(st: os.stat_result) -> bool:
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def regular(st: os.stat_result) -> bool:
    return stat.S_ISREG(st.st_mode) and not is_reparse(st) and st.st_nlink == 1


def same_stat(a: os.stat_result, b: os.stat_result) -> bool:
    return (a.st_dev, a.st_ino, a.st_size, a.st_mtime_ns) == (b.st_dev, b.st_ino, b.st_size, b.st_mtime_ns)


def read_or_hash(path: Path, *, limit: int, digest: bool = True) -> str | bytes:
    before = path.lstat()
    reject(not regular(before), "NOT_REGULAR")
    reject(before.st_size > limit, "SIZE_LIMIT", "NAO_MEDIDO")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        reject(not regular(opened) or not same_stat(before, opened), "FILE_CHANGED")
        h = hashlib.sha256()
        data = bytearray()
        size = 0
        while chunk := stream.read(65536):
            size += len(chunk)
            reject(size > limit, "SIZE_LIMIT", "NAO_MEDIDO")
            if digest:
                h.update(chunk)
            else:
                data.extend(chunk)
        after = os.fstat(stream.fileno())
        reject(size != before.st_size or not same_stat(before, after) or not same_stat(before, path.lstat()), "FILE_CHANGED")
    return h.hexdigest() if digest else bytes(data)


def manifest(raw: bytes) -> tuple[dict[str, str], int, bool]:
    obj = safety.loads_json(raw, field="inventario", max_bytes=MAX_MANIFEST, max_depth=8)
    reject(not exact_fields(obj, {"version", "source_revision", "target", "components", "files"}), "MANIFEST_SHAPE")
    reject(type(obj["version"]) is not int or obj["version"] != 1, "MANIFEST_VERSION")
    reject(not isinstance(obj["source_revision"], str) or not REV.fullmatch(obj["source_revision"]), "REVISION")
    safety.safe_id(obj["target"], field="target")
    components, files = obj["components"], obj["files"]
    reject(not isinstance(components, list) or not isinstance(files, list) or not components or not files, "MANIFEST_EMPTY")
    reject(len(components) + len(files) > MAX_ENTRIES, "ENTRY_LIMIT", "NAO_MEDIDO")
    by_component: dict[str, dict] = {}
    ids: set[str] = set()
    unresolved = False
    for c in components:
        reject(not exact_fields(c, {"id", "kind", "scope", "version", "source", "license", "notice"}), "COMPONENT_SHAPE")
        key = safety.safe_id(c["id"], field="component")
        reject(key.casefold() in ids, "DUPLICATE_COMPONENT")
        ids.add(key.casefold())
        reject(not isinstance(c["kind"], str) or c["kind"] not in KINDS or not isinstance(c["scope"], str) or c["scope"] not in SCOPES, "COMPONENT_KIND_SCOPE")
        version = safety.safe_text(c["version"], max_len=96, allow_newlines=False, allow_tabs=False)
        reject(not EXACT_VERSION.fullmatch(version) or version.lower() in {"latest", "main", "master", "unknown", "head", "stable"} or bool(re.search(r"(?:^|[.-])[xX](?:$|[.-])", version)), "VERSION_NOT_PINNED")
        origin = safety.safe_text(c["source"], max_len=500, allow_newlines=False, allow_tabs=False)
        reject(not origin.strip(), "MISSING_SOURCE")
        lic = safety.safe_text(c["license"], max_len=300, allow_newlines=False, allow_tabs=False)
        license_uncertain = unresolved_license(lic)
        if license_uncertain:
            unresolved = True
        if c["notice"] is not None:
            relative_path(c["notice"])
        elif c["scope"] == "shipped" and not license_uncertain:
            raise InventoryError("MISSING_NOTICE")
        by_component[key] = c
    expected: dict[str, str] = {}
    folded: set[str] = set()
    covered: set[str] = set()
    for f in files:
        reject(not exact_fields(f, {"path", "sha256", "component"}), "FILE_SHAPE")
        path = relative_path(f["path"])
        reject(path.casefold() in folded, "DUPLICATE_PATH")
        folded.add(path.casefold())
        reject(not isinstance(f["sha256"], str) or not HEX.fullmatch(f["sha256"]), "DIGEST")
        key = safety.safe_id(f["component"], field="file.component")
        reject(key not in by_component or by_component[key]["scope"] != "shipped", "UNDECLARED_COMPONENT")
        expected[path] = f["sha256"]
        covered.add(key)
    for key, c in by_component.items():
        if c["scope"] == "shipped":
            reject(key not in covered, "SHIPPED_WITHOUT_FILE")
        if c["notice"] is not None:
            reject(c["notice"] not in expected, "MISSING_NOTICE")
    return expected, len(components), unresolved


def tree(root: Path) -> dict[str, os.stat_result]:
    """List names and metadata only. Do not descend links or read contents."""
    root_status = root.lstat()
    reject(not stat.S_ISDIR(root_status.st_mode) or is_reparse(root_status), "ROOT_INVALID")
    pending = [(root, "")]
    found: dict[str, os.stat_result] = {}
    seen: set[str] = set()
    total = entries = 0
    while pending:
        folder, prefix = pending.pop()
        # Caller freezes this tree; not a sandbox against a concurrent attacker.
        reject(is_reparse(folder.lstat()), "NOT_REGULAR")
        with os.scandir(folder) as it:
            for entry in it:
                entries += 1
                reject(entries > MAX_ENTRIES, "ENTRY_LIMIT", "NAO_MEDIDO")
                rel = relative_path(prefix + entry.name)
                reject(rel.casefold() in seen, "DUPLICATE_PATH")
                seen.add(rel.casefold())
                st = entry.stat(follow_symlinks=False)
                reject(is_reparse(st), "NOT_REGULAR")
                if stat.S_ISDIR(st.st_mode):
                    pending.append((Path(entry.path), rel + "/"))
                    continue
                reject(not regular(st), "NOT_REGULAR")
                total += st.st_size
                reject(total > MAX_BYTES, "SIZE_LIMIT", "NAO_MEDIDO")
                found[rel] = st
    return found


def verify(root: Path, spec: Path) -> dict[str, Any]:
    """PASSOU means exactly manifest conformance in the file-set scope, nothing more."""
    result: dict[str, Any] = {
        "status": "NAO_MEDIDO", "scope": "declared-file-set",
        "files": 0, "components_declared": 0, "files_hashed": 0,
        "integrity": "NAO_MEDIDO", "declaration": "NAO_MEDIDO",
        "installed_dependency_graph": "NAO_MEDIDO", "license_review": "NAO_MEDIDO",
        "provenance_authenticity": "NAO_MEDIDO", "vulnerabilities": "NAO_MEDIDO",
        "reproducibility": "NAO_MEDIDO",
    }
    try:
        relative_path(spec.name)
        reject(spec.name not in {"inventory.json", "inventario.json"} and not spec.name.endswith((".inventory.json", ".inventario.json")), "MANIFEST_NAME")
        # Reject a loop/link before resolve or reading the manifest.
        reject(not regular(spec.lstat()), "NOT_REGULAR")
        root_status = root.lstat()
        reject(not stat.S_ISDIR(root_status.st_mode) or is_reparse(root_status), "ROOT_INVALID")
        reject(spec.resolve(strict=True).is_relative_to(root.resolve(strict=True)), "MANIFEST_INSIDE_TREE")
        raw = read_or_hash(spec, limit=MAX_MANIFEST, digest=False)
        assert isinstance(raw, bytes)
        expected, count, unresolved = manifest(raw)
        result["files"], result["components_declared"] = len(expected), count
        result["declaration"] = "NAO_MEDIDO" if unresolved else "PASSOU"
        found = tree(root)
        reject(set(found) != set(expected), "FILE_SET_MISMATCH")
        for name in sorted(expected):
            path = root.joinpath(*name.split("/"))
            reject(not same_stat(found[name], path.lstat()), "FILE_CHANGED")
            digest = read_or_hash(path, limit=MAX_BYTES)
            result["files_hashed"] += 1
            reject(digest != expected[name], "DIGEST_MISMATCH")
        final = tree(root)
        reject(set(final) != set(found) or any(not same_stat(found[k], final[k]) for k in found), "FILE_CHANGED")
        result["integrity"] = "PASSOU"
        result["status"] = "NAO_MEDIDO" if unresolved else "PASSOU"
        result["reason"] = "LICENSE_UNRESOLVED" if unresolved else "EXACT_DECLARED_BYTES"
    except InventoryError as exc:
        result["status"], result["reason"] = exc.status, exc.code
        result["integrity"] = exc.status if result["files"] and result["declaration"] != "FALHOU" else "NAO_MEDIDO"
    except safety.SafetyError:
        result.update(status="FALHOU", reason="MANIFEST_OR_PATH_REJECTED")
    except PermissionError:
        result.update(status="NAO_MEDIDO", reason="PERMISSION_UNAVAILABLE")
    except (OSError, ValueError, RuntimeError):
        result.update(status="FALHOU", reason="IO_OR_INVALID")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args(argv)
    result = verify(args.root, args.manifest)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return {"PASSOU": 0, "FALHOU": 1, "NAO_MEDIDO": 2}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
