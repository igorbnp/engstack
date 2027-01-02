"""Real Git regressions: no repository under test contains personal data."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from ferramentas.qualidade.checkout import CheckoutError, verify_checkout


class TestCheckout(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.repo = self.root / "origin fixture"
        self.repo.mkdir()
        self.git(self.repo, "init", "-q")
        self.git(self.repo, "config", "user.name", "Synthetic Test")
        self.git(self.repo, "config", "user.email", "synthetic@example.invalid")
        self.git(self.repo, "config", "core.autocrlf", "false")
        (self.repo / "proof.txt").write_bytes(b"synthetic\n")
        self.git(self.repo, "add", "proof.txt")
        self.git(self.repo, "commit", "-qm", "fixture")
        self.head = self.git(self.repo, "rev-parse", "HEAD").strip()
        self.linked = self.root / "worker actual"
        self.git(self.repo, "worktree", "add", "-qb", "worker", str(self.linked), self.head)

    def git(self, repo: Path, *args: str) -> str:
        return subprocess.check_output(
            ["git", "-C", str(repo), *args], text=True, stderr=subprocess.PIPE,
        )

    def test_registered_linked_and_independent_clone(self) -> None:
        result = verify_checkout(self.linked, head=self.head, source=self.repo, clean=True, branch="worker")
        self.assertEqual(result["isolamento"], "worktree-registrado")
        self.assertTrue(result["limpo"])
        self.assertEqual(result["branch"], "PASSOU")
        with self.assertRaisesRegex(CheckoutError, "Branch atual"):
            verify_checkout(self.linked, head=self.head, branch="other-worker")
        clone = self.root / "independent clone"
        self.git(self.root, "clone", "-q", "--no-hardlinks", str(self.repo), str(clone))
        self.assertEqual(verify_checkout(clone, head=self.head, source=self.repo, clean=True)["isolamento"], "repositorio-distinto")
        self.assertEqual(verify_checkout(self.repo, head=self.head)["isolamento"], "NAO_MEDIDO")

    def test_real_copied_gitfile_reports_correct_root_and_wrong_admin_but_is_rejected(self) -> None:
        copied = self.root / "worker copy"
        shutil.copytree(self.linked, copied)
        # The previous procedure (HEAD + root) misleadingly passes on a copy.
        self.assertEqual(self.git(copied, "rev-parse", "HEAD").strip(), self.head)
        self.assertEqual(Path(self.git(copied, "rev-parse", "--show-toplevel").strip()).resolve(), copied)
        self.assertEqual(self.git(copied, "rev-parse", "--absolute-git-dir"), self.git(self.linked, "rev-parse", "--absolute-git-dir"))
        self.assertIn(str(self.linked).replace("\\", "/"), self.git(copied, "worktree", "list", "--porcelain").replace("\\", "/"))
        head_before = self.git(self.linked, "rev-parse", "HEAD")
        with self.assertRaisesRegex(CheckoutError, "checkout registrado"):
            verify_checkout(copied, head=self.head, source=self.repo)
        self.assertEqual(self.git(self.linked, "rev-parse", "HEAD"), head_before)
        self.assertTrue(verify_checkout(self.linked, head=self.head, source=self.repo, clean=True)["limpo"])

    def test_forced_duplicate_branch_in_distinct_registered_paths_fails(self) -> None:
        duplicate = self.root / "forced duplicate"
        self.git(self.repo, "worktree", "add", "--force", str(duplicate), "worker")
        self.assertNotEqual(self.git(duplicate, "rev-parse", "--absolute-git-dir"), self.git(self.linked, "rev-parse", "--absolute-git-dir"))
        with self.assertRaisesRegex(CheckoutError, "mais de um checkout"):
            verify_checkout(duplicate, head=self.head, source=self.repo, branch="worker")

    def test_wrong_root_source_or_head_fail_closed_and_no_writes(self) -> None:
        for args in [
            (self.repo / "missing", self.head, None),
            (self.repo, "0"*len(self.head), None),
            (self.repo, self.head, self.repo),
            (self.repo, "HEAD", None),
        ]:
            with self.subTest(args=args), self.assertRaises(CheckoutError):
                verify_checkout(args[0], head=args[1], source=args[2])
        nested = self.repo / "nested"
        nested.mkdir()
        with self.assertRaises(CheckoutError):
            verify_checkout(nested, head=self.head)
        with patch.dict(os.environ, {"GIT_DIR": str(self.repo / ".git")}):
            with self.assertRaisesRegex(CheckoutError, "redirecionamento"):
                verify_checkout(self.linked, head=self.head)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD").strip(), self.head)

    def test_clean_rejects_tracked_untracked_and_hidden_index_flags(self) -> None:
        item = self.linked / "proof.txt"
        item.write_text("dirty content\n", encoding="utf-8")
        self.assertFalse(verify_checkout(self.linked, head=self.head)["limpo"])
        with self.assertRaisesRegex(CheckoutError, "alteracoes"):
            verify_checkout(self.linked, head=self.head, clean=True)
        self.git(self.linked, "update-index", "--assume-unchanged", "proof.txt")
        self.assertFalse(verify_checkout(self.linked, head=self.head)["limpo"])
        with self.assertRaisesRegex(CheckoutError, "flags"):
            verify_checkout(self.linked, head=self.head, clean=True)
        self.git(self.linked, "update-index", "--no-assume-unchanged", "proof.txt")
        item.write_bytes(b"synthetic\n")
        self.assertTrue(verify_checkout(self.linked, head=self.head, clean=True)["limpo"])
        new = self.linked / "untracked.txt"
        new.write_text("untracked\n", encoding="utf-8")
        with self.assertRaisesRegex(CheckoutError, "alteracoes"):
            verify_checkout(self.linked, head=self.head, clean=True)
        self.assertEqual(new.read_text(encoding="utf-8"), "untracked\n")

    def test_replacement_object_same_head_false_green_is_rejected(self) -> None:
        item = self.linked / "proof.txt"
        item.write_text("replacement bytes\n", encoding="utf-8")
        self.git(self.linked, "commit", "-qam", "synthetic replacement")
        replacement = self.git(self.linked, "rev-parse", "HEAD").strip()
        # Index/worktree remain replacement bytes; only the canonical ref moves.
        self.git(self.linked, "update-ref", "HEAD", self.head)
        self.git(self.linked, "replace", self.head, replacement)
        self.assertEqual(self.git(self.linked, "rev-parse", "HEAD").strip(), self.head)
        self.assertEqual(self.git(self.linked, "status", "--porcelain"), "")
        self.assertNotEqual(self.git(self.linked, "rev-parse", "HEAD^{tree}"),
                            self.git(self.linked, "--no-replace-objects", "rev-parse", "HEAD^{tree}"))
        with self.assertRaisesRegex(CheckoutError, "substituicao"):
            verify_checkout(self.linked, head=self.head, source=self.repo, clean=True)
        self.assertEqual(item.read_text(encoding="utf-8"), "replacement bytes\n")
        self.assertEqual(self.git(self.linked, "rev-parse", "HEAD").strip(), self.head)

    @unittest.skipIf(os.name == "nt", "Windows does not admit newline in filename")
    def test_registered_path_ending_in_newline_preserves_exact_root(self) -> None:
        unusual = self.root / "worker trailing LF\n"
        self.git(self.repo, "worktree", "add", "-qb", "newline", str(unusual), self.head)
        result = verify_checkout(unusual, head=self.head, source=self.repo, branch="newline", clean=True)
        self.assertEqual(result["isolamento"], "worktree-registrado")
        self.assertTrue(result["limpo"])

    def test_separate_git_dir_without_registered_work_root_is_explicitly_unsupported(self) -> None:
        clone, admin = self.root / "split clone", self.root / "split admin"
        self.git(self.root, "clone", "-q", "--separate-git-dir", str(admin), str(self.repo), str(clone))
        self.assertEqual(self.git(clone, "rev-parse", "HEAD").strip(), self.head)
        self.assertEqual(Path(self.git(clone, "rev-parse", "--show-toplevel").strip()).resolve(), clone)
        # The registry identifies admin, not the working root, so accepting this
        # would also accept an arbitrary copied gitfile with that same admin.
        with self.assertRaisesRegex(CheckoutError, "layout nao suportado"):
            verify_checkout(clone, head=self.head, source=self.repo, clean=True)
        copied = self.root / "split copy"
        shutil.copytree(clone, copied)
        with self.assertRaisesRegex(CheckoutError, "layout nao suportado"):
            verify_checkout(copied, head=self.head, source=self.repo, clean=True)

    def test_clean_or_process_filter_rejected_before_any_execution(self) -> None:
        marker, script = self.root / "filter-ran.txt", self.root / "synthetic-filter.py"
        script.write_text(
            "import pathlib,sys\n"
            "pathlib.Path(sys.argv[1]).write_text('synthetic side effect')\n"
            "sys.stdout.buffer.write(sys.stdin.buffer.read())\n",
            encoding="utf-8",
        )
        attrs = self.linked / ".gitattributes"
        attrs.write_text("proof.txt filter=probe\n", encoding="utf-8")
        self.git(self.linked, "add", ".gitattributes")
        self.git(self.linked, "commit", "-qm", "synthetic attributes")
        head = self.git(self.linked, "rev-parse", "HEAD").strip()
        item = self.linked / "proof.txt"
        prior = item.stat()
        item.write_bytes(b"SYNTHETIC\n")
        os.utime(item, ns=(prior.st_atime_ns, prior.st_mtime_ns + 5_000_000_000))
        # A harmless local test filter with observable side effect.
        command = " ".join(shlex.quote(arg.replace("\\", "/")) for arg in (sys.executable, str(script), str(marker)))
        for key in ("filter.probe.clean", "filter.probe.process"):
            self.git(self.linked, "config", key, command)
            with self.subTest(key=key), self.assertRaisesRegex(CheckoutError, "clean/process"):
                verify_checkout(self.linked, head=head, source=self.repo, clean=True)
            self.assertFalse(marker.exists())
            self.git(self.linked, "config", "--unset", key)
        # Negative control for the old unguarded procedure: real Git status
        # invokes the benign clean filter; this remains inside disposable test.
        self.git(self.linked, "config", "filter.probe.clean", command)
        self.git(self.linked, "status", "--porcelain")
        self.assertTrue(marker.exists())

    def test_global_inactive_lfs_filter_does_not_block_checkout_but_active_paths_do(self) -> None:
        config = self.root / "synthetic-global.gitconfig"
        marker = self.root / "global-filter-ran.txt"
        script = self.root / "global-filter.py"
        script.write_text("import pathlib,sys\npathlib.Path(sys.argv[1]).touch()\nif len(sys.argv)==2: sys.stdout.buffer.write(sys.stdin.buffer.read())\n", encoding="utf-8")
        command = " ".join(shlex.quote(arg.replace("\\", "/")) for arg in (sys.executable, str(script), str(marker)))
        self.git(self.root, "config", "--file", str(config), "filter.lfs.clean", command)
        self.git(self.root, "config", "--file", str(config), "filter.lfs.process", command + " process")
        with patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(config)}):
            # Typical CI: LFS is configured globally, but no tracked path uses it.
            result = verify_checkout(self.linked, head=self.head, source=self.repo, branch="worker", clean=True)
            self.assertTrue(result["limpo"])
            self.assertFalse(marker.exists())
            attrs = self.linked / ".gitattributes"
            attrs.write_text("untracked.bin filter=lfs\n", encoding="utf-8")
            (self.linked / "untracked.bin").write_text("untracked", encoding="utf-8")
            result = verify_checkout(self.linked, head=self.head, source=self.repo)
            self.assertFalse(result["limpo"])
            self.assertFalse(marker.exists())
            # Working tree attributes alone may make a tracked path active.
            attrs.write_text("proof.txt filter=lfs\n", encoding="utf-8")
            with self.assertRaisesRegex(CheckoutError, "aplicaveis"):
                verify_checkout(self.linked, head=self.head, source=self.repo)
            self.assertFalse(marker.exists())
            # Index attributes also count, even if an unstaged edit removes them.
            disabled = self.root / "empty.gitconfig"
            disabled.write_text("", encoding="utf-8")
            with patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(disabled)}):
                blob = self.git(self.linked, "hash-object", "-w", "--no-filters", ".gitattributes").strip()
                self.git(self.linked, "update-index", "--add", "--cacheinfo", f"100644,{blob},.gitattributes")
            attrs.write_text("# locally removed\n", encoding="utf-8")
            self.assertFalse(marker.exists())
            with self.assertRaisesRegex(CheckoutError, "aplicaveis"):
                verify_checkout(self.linked, head=self.head, source=self.repo)
            self.assertFalse(marker.exists())
            with patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(disabled)}):
                self.git(self.linked, "update-index", "--force-remove", ".gitattributes")
            attrs.unlink()
            # Global attributes file selects same driver, without repository attrs.
            global_attrs = self.root / "global-attributes"
            global_attrs.write_text("proof.txt filter=lfs\n", encoding="utf-8")
            self.git(self.root, "config", "--file", str(config), "core.attributesfile", str(global_attrs))
            with self.assertRaisesRegex(CheckoutError, "aplicaveis"):
                verify_checkout(self.linked, head=self.head, source=self.repo)
            self.assertFalse(marker.exists())

    def test_gitlinks_fail_before_nested_status(self) -> None:
        self.git(self.linked, "update-index", "--add", "--cacheinfo", f"160000,{self.head},nested")
        self.git(self.linked, "commit", "-qm", "synthetic gitlink")
        head = self.git(self.linked, "rev-parse", "HEAD").strip()
        with self.assertRaisesRegex(CheckoutError, "submodulos"):
            verify_checkout(self.linked, head=head, clean=True)

    def test_cli_exit_and_no_sensitive_paths(self) -> None:
        cli = Path(__file__).resolve().parents[1] / "engstack.py"
        for head, rc in [(self.head, 0), ("0"*len(self.head), 2)]:
            p = subprocess.run(
                [sys.executable, str(cli), "checkout", "--repo", str(self.linked),
                 "--source", str(self.repo), "--head", head, "--clean"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(p.returncode, rc, p.stdout + p.stderr)
            self.assertEqual(json.loads(p.stdout)["status"], "PASSOU" if rc == 0 else "FALHOU")
            self.assertNotIn(str(self.root), p.stdout)


if __name__ == "__main__":
    unittest.main()
