"""Errata do laboratório: mutações específicas, somente em cópias sintéticas."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
import tempfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(text, original, replacement):
    if text.count(original) != 1:
        raise RuntimeError("mutation target absent or ambiguous")
    return text.replace(original, replacement, 1)


def run(source):
    with tempfile.TemporaryDirectory() as directory:
        script = Path(directory) / "synthetic.py"
        script.write_text(source, encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-B", str(script)], capture_output=True,
            text=True, encoding="utf-8", timeout=30, check=False,
        )


def check():
    path = Path(__file__).with_name("oraculos.py")
    source = path.read_text(encoding="utf-8")
    healthy = run(source)
    if healthy.returncode != 0:
        raise RuntimeError("unmodified fixture did not pass")
    json.loads(healthy.stdout)  # Runner must have produced a valid result.
    # The old oracle accepted balance 13 because it only checked that the
    # business contract was false. Change only the interrupted split attempt.
    mutations = [
        ("partial_increment",
         'db.execute("update counter set n=n+7")',
         'db.execute("update counter set n=n+6" if variant == "two_commits" and mode =='
         ' "interrupted" else "update counter set n=n+7")',
         ("recovery mismatch: two_commits/interrupted:", "'balance': 13",
          "'rows_seen': 1", "'seen_ids': ['job-1']")),
        ("wrong_durable_id",
         'db.execute("insert into seen values(\'job-1\')")',
         'db.execute("insert into seen values(\'job-2\')" if variant == "two_commits" and db.execute("select n from counter").fetchone()[0] == 14 else "insert into seen values(\'job-1\')")',
         ("recovery mismatch: two_commits/interrupted:", "'balance': 14",
          "'rows_seen': 1", "'seen_ids': ['job-2']")),
        # A false property alone also cannot certify the particular rate 1/2.
        ("wrong_rate",
         'return sum(Fraction(success, trials) for success, trials in rows) / len(rows)',
         'return Fraction(2, 3) if len(rows) > 1 else Fraction(rows[0][0], rows[0][1])',
         ("aggregation mismatch: mean_of_means:", "'split_result': '2/3'")),
        # Constante: passa o exemplo 1/10, mas não o de 3 em 7 que depende das entradas.
        ("constant_rate",
         'return Fraction(sum(x for x, _ in rows), sum(n for _, n in rows))',
         'return Fraction(1, 10)',
         ("aggregation mismatch: correct:", "'example_three_of_seven': False")),
    ]
    results = []
    for name, original, replacement, fragments in mutations:
        mutated = once(source, original, replacement)
        proc = run(mutated)
        if proc.returncode != 1 or not all(f in proc.stderr for f in fragments):
            raise RuntimeError(f"mutation not rejected by the exact intended assertion: {name}")
        results.append({"case": name, "exit_code": proc.returncode,
                        "result": "rejected_by_exact_assertion",
                        "assertion_fragments": fragments})
    return {"schema": 1, "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
            "source_sha256": sha(path.read_bytes()),
            "test_sha256": sha(Path(__file__).read_bytes()),
            "control_exit_code": healthy.returncode, "mutations": results}


if __name__ == "__main__":
    print(json.dumps(check(), ensure_ascii=False, indent=2))
