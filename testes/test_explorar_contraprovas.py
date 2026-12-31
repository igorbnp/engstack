"""Controles didáticos da revisão da skill Explorar. Dados integralmente sintéticos.
Execute: python -B -m unittest testes.test_explorar_contraprovas -v
Medidas de custo nesta demonstração são contagens, não tempo/RSS.
"""
import json
import io
import warnings
import zipfile
import unittest
from decimal import Decimal


def strict_pairs(pairs):
    result = {}
    for key, val in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = val
    return result


def strict_json(s):
    def invalid(c):
        raise ValueError(c)
    return json.loads(s, object_pairs_hook=strict_pairs,
                      parse_float=Decimal, parse_int=Decimal,
                      parse_constant=invalid)


def equivalent(a, b, *, order_matters):
    # Explicitly chooses exact numeric value, JSON value type, array order (or
    # multiplicity-sensitive multiset when order is waived), unordered objects.
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equivalent(a[k], b[k], order_matters=order_matters) for k in a)
    if isinstance(a, list):
        if len(a) != len(b):
            return False
        if order_matters:
            return all(equivalent(x, y, order_matters=True) for x, y in zip(a, b))
        unmatched = list(b)
        for x in a:
            for i, y in enumerate(unmatched):
                if equivalent(x, y, order_matters=False):
                    unmatched.pop(i)
                    break
            else:
                return False
        return True
    return a == b


def same_json(left, right, order_matters=True):
    return equivalent(strict_json(left), strict_json(right), order_matters=order_matters)


def document_status(records):
    """Synthetic directed register: status belongs to record, not title."""
    identity = {r["id"] for r in records}
    if len(identity) != len(records):
        raise ValueError("duplicate record")
    status = {r["id"]:"ordinary" for r in records}
    for row in records:
        if row["kind"] == "notice":
            if row["target"] not in identity:
                raise ValueError("unknown target")
            status[row["target"]] = "retracted"
    for row in records:
        if row["kind"] == "correction" and status[row["id"]] != "retracted":
            if row["target"] not in identity:
                raise ValueError("unknown target")
            if status[row["target"]] != "retracted":
                status[row["target"]] = "corrected"
    return status


def scan(values, queries):
    answers, operations = [], 0
    for query in queries:
        found = False
        for value in values:
            operations += 1
            if query == value:
                found = True
                break
        answers.append(found)
    return answers, {"prepare":0,"lookup":operations}


def indexed(values, queries):
    table = set(values)
    # Cost model: one insertion attempt or membership query = one operation.
    # This does not measure actual hash collisions or memory or latency.
    return [query in table for query in queries], {
        "prepare":len(values),"lookup":len(queries)}


def classify_separation(own_author, reviewer_distinct, holdouts_not_sent,
                        access_prevented, head_frozen):
    if own_author or not reviewer_distinct:
        return "SELF"
    if not head_frozen:
        return "REVIEW_ONLY"
    if holdouts_not_sent and access_prevented:
        return "TECHNICALLY_ISOLATED"
    if holdouts_not_sent:
        return "PROCEDURALLY_RESERVED"
    return "REVIEW_ONLY"


class Contraprovas(unittest.TestCase):
    def test_1_identity_precision_order_multiplicity(self):
        # Baseline loses duplicate fields; strict comparator refuses ambiguity.
        self.assertEqual(json.loads('{"a":1,"a":2}'), json.loads('{"a":2}'))
        with self.assertRaises(ValueError):
            same_json('{"a":1,"a":2}', '{"a":2}')
        self.assertEqual(json.loads('1.0000000000000000001'), json.loads('1.0'))
        self.assertFalse(same_json('1.0000000000000000001','1.0'))
        self.assertTrue(same_json('1.0','1.00'))  # exact numeric not textual equivalence
        self.assertFalse(same_json('["A","B"]','["B","A"]'))
        self.assertTrue(same_json('["A","B"]','["B","A"]',order_matters=False))
        self.assertFalse(same_json('["A","A","B"]','["A","B","B"]',order_matters=False))
        self.assertFalse(same_json('{}','{"a":null}'))
        self.assertFalse(same_json('true','1'))
        self.assertFalse(same_json('"001"','"1"'))
        self.assertTrue(same_json('{"a":1,"b":2}','{"b":2,"a":1}'))

    def test_2_directed_status(self):
        title = "Título fictício igual"
        records = [
            {"id":"SINTETICO:ART","kind":"paper","title":title},
            {"id":"SINTETICO:COR1","kind":"correction","target":"SINTETICO:ART","title":title},
            {"id":"SINTETICO:AVISO","kind":"notice","target":"SINTETICO:COR1","title":title},
            {"id":"SINTETICO:COR2","kind":"correction","target":"SINTETICO:ART","title":title},
        ]
        naive = {r["id"]:"retracted" for r in records if r["title"]==title}
        self.assertEqual(naive["SINTETICO:ART"],"retracted")
        expected = {"SINTETICO:ART":"corrected","SINTETICO:COR1":"retracted",
                    "SINTETICO:AVISO":"ordinary","SINTETICO:COR2":"ordinary"}
        self.assertEqual(document_status(records),expected)
        self.assertEqual(document_status(reversed_list:=list(reversed(records))),expected)
        with self.assertRaises(ValueError):
            document_status(reversed_list + [records[0]])

    def test_3_break_even_profiles(self):
        values = list(range(100))
        profiles = {"one_early_hit":[0],
                    "repeated_misses":[101]*20,
                    "repeated_early_hits":[0]*20}
        costs = {}
        for profile, queries in profiles.items():
            a, ac = scan(values,queries)
            b, bc = indexed(values,queries)
            self.assertEqual(a,b)
            costs[profile] = (sum(ac.values()),sum(bc.values()))
        # Exact counts, NOT latency/memory: both methods equal by result.
        self.assertEqual(costs, {"one_early_hit":(1,101),
                                 "repeated_misses":(2000,120),
                                 "repeated_early_hits":(20,120)})
        self.assertLess(costs["one_early_hit"][0],costs["one_early_hit"][1])
        self.assertGreater(costs["repeated_misses"][0],costs["repeated_misses"][1])

    def test_4_separation_is_not_blindness(self):
        self.assertEqual(classify_separation(False,True,True,False,True),
                         "PROCEDURALLY_RESERVED")
        self.assertEqual(classify_separation(False,True,True,True,True),
                         "TECHNICALLY_ISOLATED")
        self.assertEqual(classify_separation(False,True,True,False,False),"REVIEW_ONLY")
        self.assertEqual(classify_separation(True,False,True,True,True),"SELF")
        self.assertEqual(classify_separation(False,True,False,True,True),"REVIEW_ONLY")


    def test_5_archive_bytes_and_member_identity_are_distinct(self):
        source = [("a/001", b""), ("b/001", b"\0"), ("中文", b"\xff"),
                  ("é", b"e"), ("e\u0301", b"d")]
        def archive(items, year=1980):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as z:
                for name, value in items:
                    info = zipfile.ZipInfo(name, (year, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    z.writestr(info, value)
            return buf.getvalue()
        def members(blob):
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                infos = z.infolist()
                names = [i.filename for i in infos]
                if len(names) != len(set(names)):
                    raise ValueError("duplicate member")
                return {i.filename: z.read(i) for i in infos}
        canonical = archive(sorted(source))
        self.assertEqual(canonical, archive(sorted(reversed(source))))
        other_metadata = archive(sorted(source), 2020)
        self.assertNotEqual(canonical, other_metadata)
        self.assertEqual(members(canonical), members(other_metadata))
        self.assertEqual(members(canonical), dict(source))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            duplicate = archive(source + [source[0]])
        with zipfile.ZipFile(io.BytesIO(duplicate)) as z:
            naive = {name: z.read(name) for name in z.namelist()}
        self.assertEqual(naive, dict(source))
        with self.assertRaises(ValueError):
            members(duplicate)


    def test_6_mutation_score_does_not_prove_requirement_coverage(self):
        expected = dict(enumerate([100,200,300,400,500,600,700,800,900,950,1050], 1))
        def correct(q):
            return q*100 - (50 if q>=10 else 0)
        def killed(fn, suite):
            return any(fn(q) != expected[q] for q in suite)
        generated = [lambda q: q*100 - (50 if q>10 else 0),
                     lambda q: q*100 - (40 if q>=10 else 0)]
        equivalent = lambda q: q*100 - (50 if q>9 else 0)
        reserved = lambda q: q*100 - (50 if q==10 else 0)
        suite = [1, 10]
        self.assertFalse(killed(correct, expected))
        self.assertEqual(sum(killed(fn, suite) for fn in generated), 2)
        self.assertFalse(killed(equivalent, expected))
        self.assertFalse(killed(reserved, suite))
        self.assertTrue(killed(reserved, [11]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
