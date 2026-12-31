"""Two local counterproofs. No network or third-party Python packages."""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
import tempfile


def pooled(rows, variant):
    if variant == "mean_of_means":
        return sum(Fraction(success, trials) for success, trials in rows) / len(rows)
    return Fraction(sum(x for x, _ in rows), sum(n for _, n in rows))


def measure_pool(variant):
    # Independent fixture: merge/split the SAME ten trials. 1 success, 9 failures.
    one, split = [(1, 10)], [(1, 1), (0, 9)]
    # Second example, different total: 3 successes in 7 trials. A constant rate fails here.
    three_of_seven = [(3, 7)]
    checks = {
        "example_single_bucket": pooled(one, variant) == Fraction(1, 10),
        "example_three_of_seven": pooled(three_of_seven, variant) == Fraction(3, 7),
        "rate_in_range": 0 <= pooled(split, variant) <= 1,
        "permutation_invariant": pooled(split, variant) == pooled(split[::-1], variant),
        "partition_invariant": pooled(one, variant) == pooled(split, variant),
        "golden_ten_individual_trials": pooled(split, variant) == Fraction(1, 10),
    }
    return {"checks": checks, "split_result": str(pooled(split, variant))}


def write_job(path, variant, mode):
    db = sqlite3.connect(path, isolation_level=None)
    db.execute("BEGIN")
    if db.execute("select 1 from seen where id='job-1'").fetchone():
        db.execute("COMMIT")
        db.close()
        return
    db.execute("update counter set n=n+7")
    if variant == "two_commits":
        db.execute("COMMIT")
        db.execute("BEGIN")
    if mode == "interrupted":
        import os
        os._exit(17)  # Fixture terminates only its own worker, before recording job-1.
    db.execute("insert into seen values('job-1')")
    db.execute("COMMIT")
    db.close()


def measure_recovery(variant):
    results = {}
    for mode in ("normal", "interrupted"):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "model.db"
            with sqlite3.connect(path) as db:
                db.executescript("create table counter(n integer); insert into counter values(0); create table seen(id text primary key)")
            db.close()
            def run(how):
                return subprocess.run([sys.executable, __file__, "write-job", str(path), variant, how], timeout=10, check=False).returncode
            first, final = run(mode), run("normal")  # new process; retry exact operation
            with sqlite3.connect(path) as db:
                counters = db.execute("select n from counter order by n").fetchall()
                marked = db.execute("select count(*) from seen").fetchone()[0]
                seen_ids = [row[0] for row in db.execute("select id from seen order by id")]
                ok = db.execute("pragma integrity_check").fetchone()[0] == "ok"
            db.close()
            if (first, final) != ((17 if mode == "interrupted" else 0), 0):
                raise RuntimeError(("worker exits", first, final))
            results[mode] = {"balance": counters[0][0] if len(counters) == 1 else None,
                             "counter_rows": len(counters), "rows_seen": marked, "seen_ids": seen_ids,
                             "sqlite_integrity_check": ok, "exit_codes": [first, final],
                             "business_contract": counters == [(7,)] and marked == 1 and seen_ids == ["job-1"]}
    return results


def result():
    pools = {v: measure_pool(v) for v in ("correct", "mean_of_means")}
    recoveries = {v: measure_recovery(v) for v in ("atomic", "two_commits")}
    for variant, r in pools.items():
        expected = {
            "example_single_bucket": True, "example_three_of_seven": True,
            "golden_ten_individual_trials": variant == "correct",
            "partition_invariant": variant == "correct", "permutation_invariant": True,
            "rate_in_range": True,
        }
        exact_rate = "1/10" if variant == "correct" else "1/2"
        if r != {"checks": expected, "split_result": exact_rate}:
            raise RuntimeError(f"aggregation mismatch: {variant}: {r!r}")
    for v, modes in recoveries.items():
        if set(modes) != {"normal", "interrupted"}:
            raise RuntimeError(f"recovery scenarios missing or unexpected: {v}")
        for m, observed in modes.items():
            atomic_effect = v == "atomic" or m == "normal"
            expected = {
                "balance": 7 if atomic_effect else 14,
                "counter_rows": 1,
                "rows_seen": 1,
                "seen_ids": ["job-1"],
                "sqlite_integrity_check": True,
                "exit_codes": [17 if m == "interrupted" else 0, 0],
                "business_contract": atomic_effect,
            }
            if observed != expected:
                raise RuntimeError(f"recovery mismatch: {v}/{m}: {observed!r}")
    return {"schema": 2, "scope": "synthetic fixtures, bounded cases; no project affected",
            "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
            "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "aggregation": pools, "recovery": recoveries}


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "write-job":
        write_job(*sys.argv[2:])
    elif len(sys.argv) == 1:
        print(json.dumps(result(), indent=2, sort_keys=True))
    else:
        sys.exit("Usage: python oraculos.py")
