"""Didactic causal scenario: aggregate green does not imply end-to-end green.

Synthetic SQLite authority only; not a product or a scale benchmark.
"""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest


def _initial(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
        CREATE TABLE custody (site TEXT PRIMARY KEY, qty INTEGER CHECK(qty>=0));
        INSERT INTO custody VALUES ('A',10), ('B',4), ('C',0), ('reserved',0), ('transit',0);
        CREATE TABLE orders (id TEXT PRIMARY KEY, status TEXT, due INTEGER, delivered INTEGER);
        INSERT INTO orders VALUES ('target','new',3,NULL), ('other','new',9,NULL);
        CREATE TABLE journal (day INTEGER, command TEXT, order_id TEXT);
        """)


def _command(path, phase, day, mode, qty=3):
    # Each call reopens the same authority and commits the physical effects.
    with closing(sqlite3.connect(path)) as db, db:
        status = db.execute("SELECT status FROM orders WHERE id='target'").fetchone()[0]
        if phase == "reserve" and status == "new":
            src, dst, next_status = "A", "reserved", "reserved"
        elif phase == "dispatch" and status == "reserved":
            src, dst, next_status = "reserved", "transit", "in_transit"
        elif phase == "receive" and status == "in_transit":
            src, dst, next_status = "transit", "C" if mode == "wrong_destination" else "B", "received"
        else:
            return {"ok": False, "reason": "invalid-transition"}
        stock = db.execute("SELECT qty FROM custody WHERE site=?", (src,)).fetchone()[0]
        if stock < qty:
            return {"ok": False, "reason": "insufficient-stock"}
        db.execute("UPDATE custody SET qty=qty-? WHERE site=?", (qty, src))
        db.execute("UPDATE custody SET qty=qty+? WHERE site=?", (qty, dst))
        delivered = day if phase == "receive" or (phase == "dispatch" and mode == "early_settle") else None
        db.execute("UPDATE orders SET status=?, delivered=? WHERE id='target'", (next_status, delivered))
        db.execute("INSERT INTO journal VALUES (?, ?, 'target')", (day, phase))
        return {"ok": True}


def _observe(path):
    # Independent oracle reads primary rows, not a candidate-produced report.
    with closing(sqlite3.connect(path)) as db:
        return (dict(db.execute("SELECT site,qty FROM custody")),
                db.execute("SELECT id,status,due,delivered FROM orders ORDER BY id").fetchall(),
                db.execute("SELECT day,command,order_id FROM journal ORDER BY day").fetchall())


class TestCenarioCausal(unittest.TestCase):
    def test_aggregate_green_can_hide_invalid_causal_journey(self):
        with tempfile.TemporaryDirectory() as folder:
            for mode in ("correct", "early_settle", "wrong_destination"):
                with self.subTest(mode=mode):
                    path = Path(folder) / (mode + ".sqlite3")
                    _initial(path)
                    history = [_observe(path)]
                    accepted = []
                    for day, phase in enumerate(("reserve", "dispatch", "receive"), 1):
                        accepted.append(_command(path, phase, day, mode))
                        history.append(_observe(path))
                    # Local/aggregate checks stay green for both wrong modes.
                    self.assertEqual(accepted, [{"ok": True}] * 3)
                    self.assertTrue(all(sum(custody.values()) == 14 for custody, _, _ in history))
                    self.assertEqual(len(history[-1][2]), 3)

                    def causal_oracle():
                        expected_custody = [
                            {"A":10,"B":4,"C":0,"reserved":0,"transit":0},
                            {"A":7,"B":4,"C":0,"reserved":3,"transit":0},
                            {"A":7,"B":4,"C":0,"reserved":0,"transit":3},
                            {"A":7,"B":7,"C":0,"reserved":0,"transit":0},
                        ]
                        expected_statuses = ("new", "reserved", "in_transit", "received")
                        expected_journal = [(1,"reserve","target"), (2,"dispatch","target"), (3,"receive","target")]
                        for i, (custody, orders, journal) in enumerate(history):
                            self.assertEqual(custody, expected_custody[i], "spatial custody")
                            self.assertEqual(orders, [
                                ("other","new",9,None),
                                ("target",expected_statuses[i],3,3 if i == 3 else None),
                            ], "identity and actual obligation")
                            self.assertEqual(journal, expected_journal[:i], "canonical chronology")

                    if mode == "correct":
                        causal_oracle()
                    else:
                        expected = "identity and actual obligation" if mode == "early_settle" else "spatial custody"
                        with self.assertRaisesRegex(AssertionError, expected):
                            causal_oracle()
                    # Reopening never silently changes the final observations.
                    self.assertEqual(_observe(path), history[-1])

    def test_insufficient_stock_refuses_whole_scenario_without_fake_success(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "refusal.sqlite3"
            _initial(path)
            before = _observe(path)
            self.assertEqual(_command(path, "reserve", 1, "correct", qty=11),
                             {"ok": False, "reason": "insufficient-stock"})
            self.assertEqual(_command(path, "dispatch", 2, "correct"),
                             {"ok": False, "reason": "invalid-transition"})
            self.assertEqual(_observe(path), before)


if __name__ == "__main__":
    unittest.main()
