"""Fixtures independently declared; no real package, license or credential."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from ferramentas.seguranca import inventario as inv

ROOT = Path(__file__).resolve().parents[1]
PAYLOADS = {"fontes/Ação.txt": b"fixture: estudo\n", "NOTICE.txt": b"synthetic notice, not a legal determination\n", "lib.txt": b"fixture: dep\n"}
REV = "1234567890abcdef0123456789abcdef01234567"


def independent_fixture(base):
    artifact = base / "saída com espaço"
    artifact.mkdir()
    for name, content in PAYLOADS.items():
        f = artifact / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(content)
    data = {"version": 1, "source_revision": REV, "target": "web", "components": [
        {"id": "app", "kind": "first-party", "scope": "shipped", "version": "1.0.0", "source": "git:" + REV, "license": "MIT", "notice": "NOTICE.txt"},
        {"id": "lib", "kind": "transitive", "scope": "shipped", "version": "2.1.0", "source": "https://example.invalid/lib/2.1.0", "license": "Apache-2.0", "notice": "NOTICE.txt"},
        {"id": "runtime", "kind": "toolchain", "scope": "build", "version": "3.12.0", "source": "https://example.invalid/runtime/3.12.0", "license": "PSF-2.0", "notice": None},
    ], "files": [{"path": k, "sha256": hashlib.sha256(v).hexdigest(), "component": "lib" if k == "lib.txt" else "app"} for k, v in PAYLOADS.items()]}
    spec = base / "inventory.json"
    spec.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return artifact, spec, data


class TestInventory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="inventory-test-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root, self.spec, self.data = independent_fixture(self.base)
    def save(self):
        self.spec.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
    def status(self, expected, reason=None):
        r = inv.verify(self.root, self.spec)
        self.assertEqual(r["status"], expected, r)
        if reason:
            self.assertEqual(r["reason"], reason, r)
        return r

    def test_independent_rebuild_equal_and_no_overclaim(self):
        r = self.status("PASSOU", "EXACT_DECLARED_BYTES")
        self.assertEqual(r["files_hashed"], 3)
        self.assertEqual(r["components_declared"], 3)
        for sub in ("installed_dependency_graph", "license_review", "provenance_authenticity", "vulnerabilities", "reproducibility"):
            self.assertEqual(r[sub], "NAO_MEDIDO")
        other = self.base / "independent"
        other.mkdir()
        a, s, data = independent_fixture(other)
        self.assertEqual(self.data, data)
        self.assertEqual(inv.verify(a, s), r)
        self.assertEqual({k: (a/k).read_bytes() for k in PAYLOADS}, PAYLOADS)

    def test_tamper_missing_extra_fail_no_golden_regeneration(self):
        victim = self.root / "lib.txt"
        original = self.spec.read_bytes()
        victim.write_bytes(b"changed")
        self.status("FALHOU", "DIGEST_MISMATCH")
        self.assertEqual(self.spec.read_bytes(), original)
        victim.unlink()
        self.status("FALHOU", "FILE_SET_MISMATCH")
        victim.write_bytes(PAYLOADS["lib.txt"])
        (self.root / "undeclared.txt").write_text("synthetic extra")
        # Unknown artifact content must not be read; only manifest bytes are read.
        real = inv.read_or_hash
        with mock.patch.object(inv, "read_or_hash", wraps=real) as reader:
            self.status("FALHOU", "FILE_SET_MISMATCH")
            self.assertEqual(reader.call_count, 1)

    def test_traversal_absolute_and_sensitive_names_rejected_before_hashing(self):
        for path in ["../outside.txt", "/fixture-only", "x\\y", "x//y", "x/./y", "C:artifact", ".private-fixture", "sample.pem", "COM1.txt", "x."]:
            with self.subTest(path=path):
                self.data["files"][0]["path"] = path
                self.save()
                self.assertEqual(self.status("FALHOU")["files_hashed"], 0)

    def test_symlink_and_hardlink_never_follow(self):
        outside = self.base / "outside.txt"
        outside.write_text("synthetic outside")
        target = self.root / "lib.txt"
        target.unlink()
        try:
            target.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not available")
        self.status("FALHOU", "NOT_REGULAR")
        self.assertEqual(outside.read_text(), "synthetic outside")
        target.unlink()
        try:
            os.link(outside, target)
        except OSError:
            self.skipTest("hardlinks not available")
        self.status("FALHOU", "NOT_REGULAR")

    def test_unknown_license_is_unmeasured_not_clean(self):
        self.data["components"][1]["license"] = "NOASSERTION"
        self.data["components"][1]["notice"] = None
        self.save()
        r = self.status("NAO_MEDIDO", "LICENSE_UNRESOLVED")
        self.assertEqual(r["integrity"], "PASSOU")
        self.assertEqual(r["license_review"], "NAO_MEDIDO")

    def test_depth_budget_and_invalid_path_precedence(self):
        normal = "/".join(["valid"] * (inv.MAX_DEPTH + 1))
        self.data["files"][0]["path"] = normal
        self.save()
        self.assertEqual(self.status("NAO_MEDIDO", "DEPTH_LIMIT")["files_hashed"], 0)
        parts = normal.split("/")
        parts[-1] = ".."
        self.data["files"][0]["path"] = "/".join(parts)
        self.save()
        self.assertEqual(self.status("FALHOU", "PATH_INVALID")["files_hashed"], 0)

    def test_license_placeholders_not_declared_pass_even_with_notice(self):
        uncertain = ["TBD", "N/A", "n.a.", "TＢＤ", "a definir", "Não informado", "pending", "NO ASSERTION", "not-reviewed", "not verified",
                     "UNLICENSED", "MIT OR NOASSERTION", "LicenseRef-Unknown", "Whitespace unknown"]
        for label in uncertain:
            with self.subTest(label=label):
                self.data["components"][1]["license"] = label
                self.save()
                r = self.status("NAO_MEDIDO", "LICENSE_UNRESOLVED")
                self.assertEqual(r["integrity"], "PASSOU")
                self.assertEqual(r["license_review"], "NAO_MEDIDO")
        self.data["components"][1]["license"] = "MIT OR Apache-2.0"
        self.save()
        r = self.status("PASSOU", "EXACT_DECLARED_BYTES")
        self.assertEqual(r["license_review"], "NAO_MEDIDO")

    def test_declaration_negative(self):
        variants = [
            ("duplicate", lambda d: d["components"].append(copy.deepcopy(d["components"][0])), "DUPLICATE_COMPONENT"),
            ("version", lambda d: d["components"][1].update(version="latest"), "VERSION_NOT_PINNED"),
            ("range", lambda d: d["components"][1].update(version="1.x"), "VERSION_NOT_PINNED"),
            ("no origin", lambda d: d["components"][1].update(source=""), "MISSING_SOURCE"),
            ("missing notice", lambda d: d["components"][1].update(notice="gone.txt"), "MISSING_NOTICE"),
            ("unmapped file", lambda d: d["files"][0].update(component="runtime"), "UNDECLARED_COMPONENT"),
            ("casefold", lambda d: d["files"].append({**d["files"][0], "path": d["files"][0]["path"].upper()}), "DUPLICATE_PATH"),
        ]
        original = self.data
        for label, mutate, code in variants:
            with self.subTest(label=label):
                self.data = copy.deepcopy(original); mutate(self.data); self.save()
                self.assertEqual(self.status("FALHOU", code)["files_hashed"], 0)

    def test_tree_depth_budget_and_manifest_names(self):
        folder = self.root
        for _ in range(inv.MAX_DEPTH + 1):
            folder /= "x"
            folder.mkdir()
        r = self.status("NAO_MEDIDO", "DEPTH_LIMIT")
        self.assertEqual(r["files_hashed"], 0)
        wrong_name = self.base / "manifesto.json"
        wrong_name.write_bytes(self.spec.read_bytes())
        result = inv.verify(self.root, wrong_name)
        self.assertEqual(result["status"], "FALHOU")
        self.assertEqual(result["reason"], "MANIFEST_NAME")

    def test_circular_manifest_symlink_fails_without_resolving_or_reading(self):
        loop = self.base / "loop.inventory.json"
        try:
            loop.symlink_to(loop.name)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not available")
        with mock.patch.object(inv, "read_or_hash") as reader:
            r = inv.verify(self.root, loop)
            self.assertEqual(r["status"], "FALHOU", r)
            self.assertEqual(r["reason"], "NOT_REGULAR")
            reader.assert_not_called()
        proc = subprocess.run([sys.executable, "-B", "-m", "ferramentas.seguranca.inventario", "--root", str(self.root), "--manifest", str(loop)], cwd=ROOT, capture_output=True, text=True, timeout=10)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stderr, "")
        self.assertEqual(json.loads(proc.stdout)["reason"], "NOT_REGULAR")

    def test_invalid_json_shape_and_duplicate_keys(self):
        for raw in [b'{"version":1,"version":1}', b'null', b'{"version":NaN}']:
            self.spec.write_bytes(raw)
            self.assertEqual(self.status("FALHOU")["files_hashed"], 0)

    def test_budget_is_not_measured(self):
        with mock.patch.object(inv, "MAX_BYTES", 1):
            self.status("NAO_MEDIDO", "SIZE_LIMIT")

    def test_cli_three_exit_codes(self):
        def run():
            r = subprocess.run([sys.executable, "-B", "-m", "ferramentas.seguranca.inventario", "--root", str(self.root), "--manifest", str(self.spec)], cwd=ROOT, text=True, capture_output=True, timeout=10)
            self.assertEqual(r.stderr, "")
            return r.returncode, json.loads(r.stdout)
        self.assertEqual(run()[0], 0)
        self.data["components"][1]["license"] = "NOASSERTION"
        self.save()
        self.assertEqual(run()[0], 2)
        (self.root / "lib.txt").write_bytes(b"bad")
        self.assertEqual(run()[0], 1)


if __name__ == "__main__":
    unittest.main()
