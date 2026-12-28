from copy import deepcopy
import tempfile
from pathlib import Path
import unittest
import bench
import pilot

class Protocol(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="visual-protocol-")
        self.addCleanup(self.temp.cleanup)
        self.root=Path(__file__).parent
        self.study=pilot.study()
        self.out=Path(self.temp.name)/"review"
        self.packets=bench.prepare(self.study,self.root,self.out,42)
        self.packet=self.packets["r1"]
        self.review=pilot.sample_review(self.packet)
    def validate(self,r):
        return bench.validate_review(self.packet,r,self.out/"r1")
    def test_balance_anonymity_and_accept_both_inadequate(self):
        key=bench.read(self.out/"coordinator-only.json")
        a=key["mapping"]["r1/pair-1"]
        b=key["mapping"]["r2/pair-1"]
        self.assertNotEqual(a,b)
        for rid,p in self.packets.items():
            actual=bench.canonical(p)
            for value in (b'"control"',b'"candidate"',b'author-1',b'author-2',b'split.png',b'bands.png'):
                self.assertNotIn(value,actual)
            self.assertTrue(bench.validate_review(p,pilot.sample_review(p),self.out/rid))
        summary=bench.summarize(self.study,self.packets,key,{r:pilot.sample_review(p) for r,p in self.packets.items()},self.out,self.root)
        self.assertEqual(summary["scope"],"MECHANISM_ONLY");self.assertEqual(summary["efficacy"],"NAO_MEDIDO");self.assertEqual(summary["approval"],"NOT_AUTOMATED")
        self.assertEqual(summary["dimensions"]["criatividade"],{"BOTH_INADEQUATE":2})
        self.assertEqual(summary["dimensions"]["usabilidade"],{"NAO_MEDIDO":2})
    def test_duplicate_pairs_variants_reviewers_refused(self):
        for kind in ("pair","variant","reviewer"):
            with self.subTest(kind=kind):
                study=deepcopy(self.study)
                if kind=="pair":study["pairs"].append(deepcopy(study["pairs"][0]))
                elif kind=="variant":study["pairs"][0]["variants"][1]["id"]=study["pairs"][0]["variants"][0]["id"]
                else:study["reviewers"].append(deepcopy(study["reviewers"][0]))
                with self.assertRaisesRegex(ValueError,"duplicado"):bench.validate_study(study,self.root)
    def test_conflict_of_interest_and_unmatched_brief(self):
        s=deepcopy(self.study);s["reviewers"][0]["id"]="author-1"
        with self.assertRaisesRegex(ValueError,"independente"):bench.validate_study(s,self.root)
        s=deepcopy(self.study);s["pairs"][0]["variants"][0]["contract"]="0"*64
        with self.assertRaisesRegex(ValueError,"comparáveis"):bench.validate_study(s,self.root)
    def test_missing_evidence_and_forged_effect(self):
        s=deepcopy(self.study);s["pairs"][0]["variants"][0]["evidence"]=[]
        with self.assertRaisesRegex(ValueError,"evidência ausente"):bench.validate_study(s,self.root)
        s=deepcopy(self.study);s["pairs"][0]["variants"][0]["effect"]={"state":"PASSOU","evidence":["screen"]}
        with self.assertRaisesRegex(ValueError,"não atesta efeito"):bench.validate_study(s,self.root)
        r=deepcopy(self.review);r["judgments"][0]["dimensions"]["hierarquia"]["evidence"]=["A-1"]
        with self.assertRaisesRegex(ValueError,"dois lados"):self.validate(r)
        r=deepcopy(self.review);r["judgments"][0]["dimensions"]["usabilidade"]={"choice":"A","reason":"Somente pixels","evidence":["A-1","B-1"]}
        with self.assertRaisesRegex(ValueError,"evidência"):self.validate(r)
    def test_paired_receipt_cannot_claim_pass_over_failed_task(self):
        # Schema-only fixture, not real generation or real effect evidence.
        import shutil
        base=Path(self.temp.name)/"paired";shutil.copytree(self.root/"assets",base/"assets")
        def asset(name,value):
            p=base/"assets"/name;bench.write(p,value)
            return {"path":"assets/"+name,"sha256":bench.sha(p.read_bytes())}
        def gen(v,study):
            budget=study["budget"]
            return asset("run-"+v["id"]+".json",{"schema":1,"variant":v["id"],"contract":v["contract"],"model":budget["model"],"effort":budget["effort"],"tools":budget["tools"],"seconds":10,"tokens":20,"environment":"fixture sintética","observation":"apenas schema"})
        task=asset("task.json",{"schema":1,"task":"nova-reserva","criterion":"ação altera estado","state":"FALHOU","elapsed_ms":1000,"errors":1,"observation":"fixture falha","environment":"fixture sintética"})
        study=deepcopy(self.study);study["scope"]="PAIRED_PROTOCOL"
        for r in study["reviewers"]:r["kind"]="human" # only schema exercise
        for v in study["pairs"][0]["variants"]:
            v["run"]={"seconds":10,"tokens":20,"receipt":gen(v,study)}
            v["evidence"].append({"id":"task","kind":"interaction","asset":task})
            v["effect"]={"state":"PASSOU","evidence":["task"]}
        with self.assertRaisesRegex(ValueError,"contradiz"):bench.validate_study(study,base)
        for v in study["pairs"][0]["variants"]:v["effect"]["state"]="FALHOU"
        bench.validate_study(study,base)
    def test_png_signature_truncation_dimensions_and_crc(self):
        import shutil, struct, zlib
        base=Path(self.temp.name)/"images";shutil.copytree(self.root/"assets",base/"assets")
        good=(base/"assets/split.png").read_bytes()
        self.assertEqual(bench.png_dimensions(good),(1024,768))
        def chunk(kind,data):return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
        wrong=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",200,200,8,0,0,0,0))+chunk(b"IDAT",zlib.compress(b"\0"*201*200))+chunk(b"IEND",b"")
        self.assertEqual(bench.png_dimensions(wrong),(200,200))
        for data in [good[:8],good[:-3],good[:29]+b"\0\0\0\0"+good[33:],wrong]:
            with self.subTest(size=len(data)):
                p=base/"assets/bad.png";p.write_bytes(data)
                study=deepcopy(self.study);study["pairs"][0]["variants"][0]["evidence"][0]["asset"]={"path":"assets/bad.png","sha256":bench.sha(data)}
                with self.assertRaisesRegex(ValueError,"captura PNG"):bench.validate_study(study,base)
        # Mesmo com manifesto e recibo consistentes entre si, o pacote não
        # pode apresentar apenas uma assinatura sem pixels como prova de render.
        packet=deepcopy(self.packet);e=packet["pairs"][0]["sides"]["A"]["evidence"][0]
        target=self.out/"r1"/e["file"];target.write_bytes(good[:8]);e["sha256"]=bench.sha(good[:8]);review=pilot.sample_review(packet)
        with self.assertRaisesRegex(ValueError,"captura PNG"):bench.validate_review(packet,review,self.out/"r1")

    def test_receipt_cannot_hide_failed_attempt_and_cohorts_separate(self):
        import shutil
        base=Path(self.temp.name)/"cohorts";shutil.copytree(self.root/"assets",base/"assets")
        def asset(name,value):
            p=base/"assets"/name;bench.write(p,value);return {"path":"assets/"+name,"sha256":bench.sha(p.read_bytes())}
        def gen(v,study):
            budget=study["budget"]
            return asset("run-"+v["id"]+".json",{"schema":1,"variant":v["id"],"contract":v["contract"],"model":budget["model"],"effort":budget["effort"],"tools":budget["tools"],"seconds":1,"tokens":2,"environment":"fixture sintética","observation":"apenas schema"})
        def attempt(state):return {"schema":1,"task":"confirmar","criterion":"recibo correto","state":state,"elapsed_ms":1,"errors":0 if state=="PASSOU" else 1,"observation":"fixture","environment":"synthetic"}
        ok=asset("ok.json",attempt("PASSOU"));bad=asset("bad.json",attempt("FALHOU"))
        study=deepcopy(self.study);study["scope"]="PAIRED_PROTOCOL"
        for r in study["reviewers"]:r["kind"]="human"
        for v in study["pairs"][0]["variants"]:
            v["run"]={"seconds":1,"tokens":2,"receipt":gen(v,study)}
            v["evidence"].extend([{"id":"ok","kind":"interaction","asset":ok},{"id":"bad","kind":"interaction","asset":bad}])
            v["effect"]={"state":"PASSOU","evidence":["ok"]}
        with self.assertRaisesRegex(ValueError,"todas as tarefas"):bench.validate_study(study,base)
        for v in study["pairs"][0]["variants"]:v["effect"]={"state":"FALHOU","evidence":["ok","bad"]}
        bench.validate_study(study,base)
        output=base/"panel";packets=bench.prepare(study,base,output,42);packet=packets["r1"]
        review=pilot.sample_review(packet);entry=review["judgments"][0]["dimensions"]["usabilidade"]
        entry.update(choice="A",reason="só uma tentativa de cada lado",evidence=["A-2","B-2"])
        with self.assertRaisesRegex(ValueError,"todas as tarefas"):bench.validate_review(packet,review,output/"r1")
        entry["evidence"]=["A-2","A-3","B-2","B-3"]
        self.assertTrue(bench.validate_review(packet,review,output/"r1"))
        study["reviewers"][1]["kind"]="independent-ai"
        with self.assertRaisesRegex(ValueError,"coortes"):bench.validate_study(study,base)

    def test_generation_receipt_not_content_or_wrong_arm(self):
        import shutil
        base=Path(self.temp.name)/"generation";shutil.copytree(self.root/"assets",base/"assets")
        study=deepcopy(self.study);study["scope"]="PAIRED_PROTOCOL"
        for r in study["reviewers"]:r["kind"]="human"
        for v in study["pairs"][0]["variants"]:
            v["run"]={"seconds":1,"tokens":2,"receipt":study["budget"]["content"]}
        with self.assertRaises(ValueError):bench.validate_study(study,base)
        for v in study["pairs"][0]["variants"]:
            b=study["budget"];p=base/"assets"/("run-"+v["id"]+".json")
            bench.write(p,{"schema":1,"variant":v["id"],"contract":v["contract"],"model":b["model"],"effort":b["effort"],"tools":b["tools"],"seconds":1,"tokens":2,"environment":"fixture","observation":"schema, não medição"})
            v["run"]["receipt"]={"path":"assets/"+p.name,"sha256":bench.sha(p.read_bytes())}
        bench.validate_study(study,base)
        v,w=study["pairs"][0]["variants"];w["run"]["receipt"]=v["run"]["receipt"]
        with self.assertRaisesRegex(ValueError,"variante/contrato"):bench.validate_study(study,base)

    def test_identical_render_not_visual_winner(self):
        study=deepcopy(self.study);v,w=study["pairs"][0]["variants"];w["evidence"]=deepcopy(v["evidence"])
        output=Path(self.temp.name)/"equal";packets=bench.prepare(study,self.root,output,42)
        packet=packets["r1"];review=pilot.sample_review(packet);self.assertTrue(bench.validate_review(packet,review,output/"r1"))
        review["judgments"][0]["dimensions"]["hierarquia"]["choice"]="A"
        with self.assertRaisesRegex(ValueError,"idênticas"):bench.validate_review(packet,review,output/"r1")

    def test_visual_preference_cannot_use_uncited_or_duplicate_render(self):
        for kind in ("duplicate", "uncited"):
            with self.subTest(kind=kind):
                study=deepcopy(self.study);v,w=study["pairs"][0]["variants"]
                alternate=deepcopy(w["evidence"][0]);w["evidence"]=deepcopy(v["evidence"])
                extra=deepcopy(v["evidence"][0]) if kind=="duplicate" else alternate
                extra["id"]="extra";w["evidence"].append(extra)
                output=Path(self.temp.name)/kind;packets=bench.prepare(study,self.root,output,42)
                packet=packets["r1"];review=pilot.sample_review(packet)
                dim=review["judgments"][0]["dimensions"]["hierarquia"]
                dim.update(choice="A",evidence=["A-1","B-1"],reason="só cita os mesmos pixels")
                with self.assertRaisesRegex(ValueError,"idênticas"):bench.validate_review(packet,review,output/"r1")
                if kind=="uncited":
                    dim["evidence"]=[e["id"] for info in packet["pairs"][0]["sides"].values() for e in info["evidence"]]
                    self.assertTrue(bench.validate_review(packet,review,output/"r1"))

    def test_forced_winner_and_quality_seal_are_not_fields(self):
        for field,val in (("winner","A"),("overall_score",10),("quality_seal","PASSOU")):
            r=deepcopy(self.review);r[field]=val
            with self.assertRaisesRegex(ValueError,"campos"):self.validate(r)
        r=deepcopy(self.review);r["judgments"][0]["dimensions"]["hierarquia"]["choice"]="A_OR_B_REQUIRED"
        with self.assertRaisesRegex(ValueError,"veredito"):self.validate(r)
        r=deepcopy(self.review);r["judgments"][0]["dimensions"]["hierarquia"]["choice"]="TIE"
        self.assertTrue(self.validate(r))
    def test_tampered_physical_capture_detected(self):
        p=self.out/"r1"/self.packet["pairs"][0]["sides"]["A"]["evidence"][0]["file"]
        p.write_bytes(b"tampered fixture")
        with self.assertRaisesRegex(ValueError,"alterada"):self.validate(self.review)
    def test_missing_review_and_duplicate_judgment(self):
        r=deepcopy(self.review);r["judgments"].append(deepcopy(r["judgments"][0]))
        with self.assertRaisesRegex(ValueError,"duplicado"):self.validate(r)
        key=bench.read(self.out/"coordinator-only.json")
        with self.assertRaisesRegex(ValueError,"faltantes"):bench.summarize(self.study,self.packets,key,{"r1":self.review},self.out,self.root)
    def test_inverted_mapping_and_removed_reviewer_are_refused(self):
        key=bench.read(self.out/"coordinator-only.json")
        reviews={r:pilot.sample_review(p) for r,p in self.packets.items()}
        # Synthetic choice of control by both reviewers. The old unblinding
        # would count the same unchanged A/B ballots for the opposite arm.
        for rid,review in reviews.items():
            sides=key["mapping"][rid+"/pair-1"]
            review["judgments"][0]["dimensions"]["hierarquia"]["choice"]=next(side for side,arm in sides.items() if arm=="control")
        valid=bench.summarize(self.study,self.packets,key,reviews,self.out,self.root)
        self.assertEqual(valid["dimensions"]["hierarquia"],{"control":2})
        inverted=deepcopy(key)
        for item in inverted["mapping"].values():item["A"],item["B"]=item["B"],item["A"]
        self.assertEqual(inverted["packet_digests"],key["packet_digests"])
        wrong=[inverted["mapping"][rid+"/pair-1"][r["judgments"][0]["dimensions"]["hierarquia"]["choice"]] for rid,r in reviews.items()]
        self.assertEqual(wrong,["candidate","candidate"])
        with self.assertRaisesRegex(ValueError,"mapeamento"):bench.summarize(self.study,self.packets,inverted,reviews,self.out,self.root)
        reduced=deepcopy(key);reduced["mapping"].pop("r2/pair-1");reduced["packet_digests"].pop("r2")
        with self.assertRaisesRegex(ValueError,"mapeamento"):bench.summarize(self.study,{"r1":self.packet},reduced,{"r1":self.review},self.out,self.root)
        with self.assertRaisesRegex(ValueError,"faltantes"):bench.summarize(self.study,{"r1":self.packet},key,{"r1":self.review},self.out,self.root)
        invalid=deepcopy(key);invalid["seed"]=True
        with self.assertRaisesRegex(ValueError,"número"):bench.summarize(self.study,self.packets,invalid,reviews,self.out,self.root)
    def test_packet_schema_cannot_add_or_forge_side_identity(self):
        packet=deepcopy(self.packet);packet["scope"]="x"
        with self.assertRaisesRegex(ValueError,"schema"):bench.validate_review(packet,self.review,self.out/"r1")
        packet=deepcopy(self.packet);packet["pairs"][0]["sides"]["A"]["evidence"][0]["file"]="pair-1-B-1.png"
        with self.assertRaisesRegex(ValueError,"arquivo de prova"):bench.validate_review(packet,self.review,self.out/"r1")
        key=bench.read(self.out/"coordinator-only.json");packets=deepcopy(self.packets);packets["r1"]["pairs"][0]["sides"]["A"]["evidence"][0]["sha256"]="0"*64
        reviews={r:pilot.sample_review(p) for r,p in packets.items()}
        with self.assertRaisesRegex(ValueError,"packets"):bench.summarize(self.study,packets,key,reviews,self.out,self.root)
    def test_packet_tampering(self):
        r=deepcopy(self.review);r["packet_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"packet mismatch"):self.validate(r)
    def test_duplicate_json_key(self):
        p=Path(self.temp.name)/"duplicate.json";p.write_text('{"id":"a","id":"b"}')
        with self.assertRaisesRegex(ValueError,"duplicada"):bench.read(p)
if __name__=="__main__":unittest.main()
