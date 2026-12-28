"""Produce example blinded packets and deliberately synthetic reviews."""
from pathlib import Path
import argparse
import bench
root=Path(__file__).parent
def ref(name):
    p=root/"assets"/name
    return {"path":"assets/"+name,"sha256":bench.sha(p.read_bytes())}
def study():
    brief="Mockup fictício: apresentar próximas reservas, estado de cada uma e ações Nova reserva/Ver todas. Mesmos textos e dados. Nenhum fluxo funcional prometido."
    budget={"model":"fixture não gerada por modelo","effort":"NAO_MEDIDO","seconds":60,"tokens":1000,"viewport":[1024,768],"content":ref("content.json"),"tools":"HTML/CSS local; limite comum declarado apenas para o mecanismo."}
    contract=bench.digest({"brief":brief,"budget":budget})
    def variant(name,arm,author):
        return {"id":name,"arm":arm,"author":author,"contract":contract,"run":{"seconds":None,"tokens":None,"receipt":None},"evidence":[{"id":"screen","kind":"render","asset":ref(name+".png")}],"effect":{"state":"NAO_MEDIDO","evidence":[]}}
    return {"schema":1,"scope":"MECHANISM_ONLY","id":"fixture-agenda","brief":brief,"budget":budget,
            "pairs":[{"id":"fixture-1","variants":[variant("split","control","author-1"),variant("bands","candidate","author-2")]}],
            "reviewers":[{"id":"r1","kind":"synthetic"},{"id":"r2","kind":"synthetic"}]}
def sample_review(packet):
    judgments=[]
    for p in packet["pairs"]:
        ds={}
        for name,(kind,_) in bench.DIMS.items():
            if kind=="interaction":ds[name]={"choice":"NAO_MEDIDO","reason":"Nenhuma tarefa foi exercitada; captura não mede usabilidade.","evidence":[]}
            else:ds[name]={"choice":"TIE" if name!="criatividade" else "BOTH_INADEQUATE","reason":"Resposta sintética de mecanismo; não representa preferência humana nem avaliação real.","evidence":[e["id"] for v in p["sides"].values() for e in v["evidence"] if e["kind"]==kind]}
        judgments.append({"pair":p["id"],"dimensions":ds})
    return {"schema":1,"packet_sha256":bench.digest(packet),"reviewer":packet["reviewer"],"judgments":judgments}
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("out",type=Path);args=parser.parse_args()
    s=study();packets=bench.prepare(s,root,args.out,seed=42)
    bench.write(args.out/"study-private.json",s)
    key=bench.read(args.out/"coordinator-only.json")
    reviews={rid:sample_review(p) for rid,p in packets.items()}
    for rid,review in reviews.items():bench.write(args.out/rid/"synthetic-review.json",review)
    summary=bench.summarize(s,packets,key,reviews,args.out,root)
    bench.write(args.out/"summary.json",summary)
    print(summary)
