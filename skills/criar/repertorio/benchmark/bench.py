"""Protocol smoke test for blinded paired design evaluations. Stdlib only."""
import argparse
import collections
import hashlib
import html
import json
import random
import re
import struct
import zlib
from pathlib import Path

DIMS = {
    "criatividade": ("render", "Solução adequada ao contexto, não simples troca de cores"),
    "hierarquia": ("render", "Ordem de leitura, prioridade e clareza da ação"),
    "legibilidade": ("render", "Texto, contraste percebido, densidade e alinhamento"),
    "acabamento": ("render", "Consistência, estados visuais e execução da composição"),
    "usabilidade": ("interaction", "Facilidade da tarefa realmente exercitada; não inferir de pixels"),
}
CHOICES = {"A", "B", "TIE", "BOTH_INADEQUATE", "NAO_MEDIDO"}
STATES = {"PASSOU", "FALHOU", "NAO_MEDIDO"}
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
def require(ok, msg):
    if not ok:
        raise ValueError(msg)
def exact(o, fields):
    require(type(o) is dict and set(o)==set(fields), "campos inválidos: "+str(fields))
def ident(value):
    require(isinstance(value,str) and ID.fullmatch(value), "id inválido")
    return value
def nonempty(value):
    require(isinstance(value,str) and value.strip() and len(value)<=4000,"texto ausente ou inválido")
def integer(value,lo=0,hi=10_000_000):
    require(type(value) is int and lo<=value<=hi,"número inválido")
def uniques(values):
    require(len(values)==len(set(values)),"id duplicado")
def canonical(obj):
    return json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def sha(bytes_):return hashlib.sha256(bytes_).hexdigest()
def digest(obj):return sha(canonical(obj))
def no_duplicates(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,"chave JSON duplicada")
        out[k]=v
    return out
def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"),object_pairs_hook=no_duplicates,parse_constant=lambda _:require(False,"constante inválida"))
def write(path,obj):
    with Path(path).open("x",encoding="utf-8") as f:json.dump(obj,f,ensure_ascii=False,indent=2)
def asset(root,ref):
    exact(ref,["path","sha256"])
    name=ref["path"]; require(isinstance(name,str) and re.fullmatch(r"assets/[a-zA-Z0-9_.-]+",name),"asset fora do escopo")
    require(isinstance(ref["sha256"],str) and HASH.fullmatch(ref["sha256"]),"digest inválido")
    p=root/name;require(not p.is_symlink() and not p.parent.is_symlink() and p.is_file(),"asset ausente ou não regular")
    require(p.stat().st_size<=8*1024*1024,"asset excede limite")
    data=p.read_bytes();require(sha(data)==ref["sha256"],"asset divergiu")
    return p,data
def png_dimensions(data, expected=None):
    """Validate bounded browser-style PNG data, not image provenance or aesthetics.

    Narrow scope: non-interlaced 8-bit grayscale, RGB or RGBA; other PNG
    variants can be exported as these formats before preparing a study.
    """
    require(data.startswith(b"\x89PNG\r\n\x1a\n"), "captura PNG exigida")
    offset=8; header=None; idat=[]; end=False
    while offset+12<=len(data):
        length,kind=struct.unpack_from(">I4s",data,offset)
        finish=offset+12+length
        require(finish<=len(data),"captura PNG truncada")
        payload=data[offset+8:offset+8+length]
        crc=struct.unpack_from(">I",data,offset+8+length)[0]
        require(zlib.crc32(kind+payload)&0xffffffff==crc,"captura PNG CRC inválido")
        if offset==8:
            require(kind==b"IHDR" and length==13,"captura PNG sem cabeçalho")
        if kind==b"IHDR":
            require(header is None and length==13,"captura PNG cabeçalho inválido")
            width,height,depth,color,compression,filter_method,interlace=struct.unpack(">IIBBBBB",payload)
            require(200<=width<=4096 and 200<=height<=4096,"captura PNG dimensões inválidas")
            require(depth==8 and color in (0,2,6) and compression==filter_method==interlace==0,"captura PNG formato fora do escopo")
            header=(width,height,{0:1,2:3,6:4}[color])
            if expected is not None:require((width,height)==tuple(expected),"captura PNG não corresponde ao viewport")
        elif kind==b"IDAT":
            require(header is not None,"captura PNG sem cabeçalho")
            idat.append(payload)
        elif kind==b"IEND":
            require(length==0 and finish==len(data),"captura PNG fim inválido")
            end=True;break
        offset=finish
    require(header is not None and idat and end,"captura PNG incompleta")
    width,height,channels=header; row=width*channels+1; limit=row*height
    try:
        dec=zlib.decompressobj(); pixels=dec.decompress(b"".join(idat),limit+1)
        require(len(pixels)==limit and dec.eof and not dec.unconsumed_tail and not dec.unused_data,"captura PNG dados inválidos")
    except zlib.error as exc:
        raise ValueError("captura PNG dados inválidos") from exc
    require(all(pixels[i] in (0,1,2,3,4) for i in range(0,limit,row)),"captura PNG filtro inválido")
    return width,height

def interaction_receipt(path):
    """A receipt is declared evidence; this cannot establish observation truth."""
    r=read(path)
    exact(r,["schema","task","criterion","state","elapsed_ms","errors","observation","environment"])
    require(type(r["schema"]) is int and r["schema"]==1,"recibo schema inválido")
    ident(r["task"]);nonempty(r["criterion"]);nonempty(r["observation"]);nonempty(r["environment"])
    require(r["state"] in STATES,"estado de tarefa inválido")
    if r["state"]=="NAO_MEDIDO":
        require(r["elapsed_ms"] is None and r["errors"] is None,"métrica não medida inválida")
    else:
        integer(r["elapsed_ms"],0);integer(r["errors"],0)
    return r

def generation_receipt(path, variant, run, budget, contract):
    """Tie the declared generation receipt to its own arm and frozen brief."""
    require(path.suffix==".json","recibo da geração JSON exigido")
    r=read(path)
    exact(r,["schema","variant","contract","model","effort","tools","seconds","tokens","environment","observation"])
    require(type(r["schema"]) is int and r["schema"]==1,"schema do recibo de geração inválido")
    require(r["variant"]==variant and r["contract"]==contract,"recibo de geração não corresponde à variante/contrato")
    for field in ("model","effort","tools"):require(r[field]==budget[field],"recibo de geração não corresponde ao limite comum")
    for field in ("seconds","tokens"):
        integer(r[field],1,budget[field]);require(r[field]==run[field],"recibo de geração não corresponde à medição declarada")
    nonempty(r["environment"]);nonempty(r["observation"])

def validate_study(study,root):
    exact(study,["schema","scope","id","brief","budget","pairs","reviewers"])
    require(type(study["schema"]) is int and study["schema"]==1 and study["scope"] in ("MECHANISM_ONLY","PAIRED_PROTOCOL"),"schema/escopo inválido")
    ident(study["id"]);nonempty(study["brief"])
    budget=study["budget"];exact(budget,["model","effort","seconds","tokens","viewport","content","tools"])
    nonempty(budget["model"]);nonempty(budget["effort"]);integer(budget["seconds"],1);integer(budget["tokens"],1)
    require(type(budget["viewport"]) is list and len(budget["viewport"])==2,"viewport inválido")
    for size in budget["viewport"]:integer(size,200,4096)
    asset(root,budget["content"]);nonempty(budget["tools"])
    contract=digest({"brief":study["brief"],"budget":budget})
    require(type(study["pairs"]) is list and 0<len(study["pairs"])<=100,"pares inválidos")
    require(type(study["reviewers"]) is list and 0<len(study["reviewers"])<=100,"avaliadores inválidos")
    pair_ids=[];variant_ids=[];authors=[]
    for pair in study["pairs"]:
        exact(pair,["id","variants"]);pair_ids.append(ident(pair["id"]))
        require(type(pair["variants"]) is list and len(pair["variants"])==2,"par incompleto")
        arms=[]
        for v in pair["variants"]:
            exact(v,["id","arm","author","contract","run","evidence","effect"])
            variant_ids.append(ident(v["id"]));authors.append(ident(v["author"]));arms.append(v["arm"])
            require(v["contract"]==contract,"brief/limites não comparáveis")
            run=v["run"];exact(run,["seconds","tokens","receipt"])
            if study["scope"]=="MECHANISM_ONLY":
                require(run=={"seconds":None,"tokens":None,"receipt":None},"piloto não mede geração")
            else:
                integer(run["seconds"],1,budget["seconds"]);integer(run["tokens"],1,budget["tokens"])
                receipt_path,_=asset(root,run["receipt"]);generation_receipt(receipt_path,v["id"],run,budget,contract)
            ev=v["evidence"];require(type(ev) is list and 0<len(ev)<=10,"evidência ausente")
            evidence_ids=[];kinds=[];interaction={}
            for e in ev:
                exact(e,["id","kind","asset"]);evidence_ids.append(ident(e["id"]));kinds.append(e["kind"])
                require(e["kind"] in ("render","interaction"),"tipo de evidência inválido")
                p,data=asset(root,e["asset"])
                if e["kind"]=="render":
                    require(p.suffix==".png","captura PNG exigida")
                    png_dimensions(data,budget["viewport"])
                else:
                    require(p.suffix==".json","recibo de interação JSON exigido")
                    interaction[e["id"]]=interaction_receipt(p)
            uniques(evidence_ids);require("render" in kinds,"captura ausente")
            effect=v["effect"];exact(effect,["state","evidence"])
            require(effect["state"] in STATES and type(effect["evidence"]) is list,"efeito inválido")
            if study["scope"]=="MECHANISM_ONLY":
                require(effect["state"]=="NAO_MEDIDO" and effect["evidence"]==[] and not interaction,"piloto não atesta efeito")
            else:
                uniques(effect["evidence"])
                require(set(effect["evidence"])==set(interaction),"efeito deve contabilizar todas as tarefas declaradas")
                states=[r["state"] for r in interaction.values()]
                derived="FALHOU" if "FALHOU" in states else "PASSOU" if states and all(x=="PASSOU" for x in states) else "NAO_MEDIDO"
                require(effect["state"]==derived,"efeito contradiz tarefas")
        require(set(arms)=={"control","candidate"},"braços inválidos")
    uniques(pair_ids);uniques(variant_ids)
    ids=[]
    for reviewer in study["reviewers"]:
        exact(reviewer,["id","kind"]);ids.append(ident(reviewer["id"]))
        expected={"synthetic"} if study["scope"]=="MECHANISM_ONLY" else {"human","independent-ai"}
        require(reviewer["kind"] in expected,"tipo de avaliador inválido")
        require(reviewer["id"] not in authors,"autor não é avaliador independente")
    uniques(ids)
    require(len({r["kind"] for r in study["reviewers"]})==1,"não misture coortes de avaliadores")
    return contract

def allocation(study,seed):
    # Pure deterministic reconstruction; nothing in a mutable coordinator map
    # can silently change the interpretation of already-recorded A/B votes.
    integer(seed,0,2**63-1)
    packets={r["id"]:{"schema":1,"scope":study["scope"],"brief":study["brief"],"reviewer":r,"pairs":[]} for r in study["reviewers"]}
    mapping={};copies={}
    rng=random.Random(seed)
    for n,pair in enumerate(study["pairs"]):
        reviewers=list(study["reviewers"]);rng.shuffle(reviewers)
        sides=list(pair["variants"]);rng.shuffle(sides)
        for j,r in enumerate(reviewers):
            rid=r["id"];pid=f"pair-{n+1}";chosen=sides if j%2==0 else list(reversed(sides))
            mapping[rid+"/"+pid]={side:v["arm"] for side,v in zip("AB",chosen)}
            packet_pair={"id":pid,"sides":{}}
            for side,v in zip("AB",chosen):
                ev=[]
                for k,e in enumerate(v["evidence"]):
                    ref=e["asset"];alias=f"{pid}-{side}-{k+1}{Path(ref['path']).suffix}"
                    copies[rid,alias]=ref
                    ev.append({"id":f"{side}-{k+1}","kind":e["kind"],"file":alias,"sha256":ref["sha256"]})
                packet_pair["sides"][side]={"evidence":ev}
            packets[rid]["pairs"].append(packet_pair)
    key={"study_digest":digest(study),"seed":seed,"packet_digests":{rid:digest(p) for rid,p in packets.items()},"mapping":mapping}
    return packets,key,copies

def prepare(study,root,out,seed):
    validate_study(study,root)
    packets,key,copies=allocation(study,seed)
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    for rid in packets:(out/rid).mkdir()
    for (rid,alias),ref in copies.items():
        _,data=asset(root,ref);(out/rid/alias).write_bytes(data)
    for rid,packet in packets.items():
        dest=out/rid;write(dest/"packet.json",packet)
        (dest/"review.html").write_text(render_html(packet),encoding="utf-8")
    write(out/"coordinator-only.json",key)
    return packets

def validate_packet(packet):
    exact(packet,["schema","scope","brief","reviewer","pairs"])
    require(type(packet["schema"]) is int and packet["schema"]==1 and packet["scope"] in ("MECHANISM_ONLY","PAIRED_PROTOCOL"),"packet schema inválido")
    nonempty(packet["brief"]);reviewer=packet["reviewer"];exact(reviewer,["id","kind"]);ident(reviewer["id"])
    expected={"synthetic"} if packet["scope"]=="MECHANISM_ONLY" else {"human","independent-ai"}
    require(reviewer["kind"] in expected,"avaliador inválido")
    pairs=packet["pairs"];require(type(pairs) is list and 0<len(pairs)<=100,"pares inválidos")
    for n,p in enumerate(pairs,1):
        exact(p,["id","sides"]);require(p["id"]==f"pair-{n}","id de par inválido");exact(p["sides"],["A","B"])
        for side,info in p["sides"].items():
            exact(info,["evidence"]);ev=info["evidence"];require(type(ev) is list and 0<len(ev)<=10,"evidência inválida")
            for i,e in enumerate(ev,1):
                exact(e,["id","kind","file","sha256"])
                require(e["kind"] in ("render","interaction") and e["id"]==f"{side}-{i}","prova inválida")
                suffix="png" if e["kind"]=="render" else "json"
                require(e["file"]==f"{p['id']}-{side}-{i}.{suffix}","arquivo de prova inválido")
                require(isinstance(e["sha256"],str) and HASH.fullmatch(e["sha256"]),"digest inválido")
            require(any(e["kind"]=="render" for e in ev),"captura ausente")

def validate_review(packet,review,root):
    validate_packet(packet)
    exact(review,["schema","packet_sha256","reviewer","judgments"])
    require(type(review["schema"]) is int and review["schema"]==1 and review["packet_sha256"]==digest(packet),"packet mismatch")
    require(review["reviewer"]==packet["reviewer"],"avaliador divergente")
    require(type(review["judgments"]) is list,"julgamentos inválidos")
    assigned={p["id"]:p for p in packet["pairs"]}
    ids=[]
    for result in review["judgments"]:
        exact(result,["pair","dimensions"]);pid=result["pair"];ids.append(pid);require(pid in assigned,"par desconhecido")
        dims=result["dimensions"];exact(dims,DIMS)
        sides=assigned[pid]["sides"]
        evidence={};interactions={};render_sizes=set();render_digest={}
        for side,info in sides.items():
            for e in info["evidence"]:
                require(isinstance(e["file"],str) and re.fullmatch(r"pair-[0-9]+-[AB]-[0-9]+\.(png|json)",e["file"]),"arquivo de prova fora do pacote")
                p=root/e["file"];require(p.is_file() and not p.is_symlink() and p.stat().st_size<=8*1024*1024 and sha(p.read_bytes())==e["sha256"],"prova física ausente/alterada")
                evidence[e["id"]]=(side,e["kind"])
                if e["kind"]=="interaction":interactions[e["id"]]=interaction_receipt(p)
                else:
                    render_sizes.add(png_dimensions(p.read_bytes()));render_digest[e["id"]]=e["sha256"]
        require(len(render_sizes)==1,"capturas de dimensões incompatíveis")
        for d,entry in dims.items():
            exact(entry,["choice","reason","evidence"])
            require(entry["choice"] in CHOICES and type(entry["evidence"]) is list,"veredito inválido")
            nonempty(entry["reason"]);uniques(entry["evidence"])
            if entry["choice"]=="NAO_MEDIDO":require(entry["evidence"]==[],"não medido não recebe selo")
            else:
                require(all(e in evidence and evidence[e][1]==DIMS[d][0] for e in entry["evidence"]),"evidência ausente/errada")
                require({evidence[e][0] for e in entry["evidence"]}=={"A","B"},"comparação sem evidência dos dois lados")
                if DIMS[d][0]=="render":
                    # Examine only the bytes actually cited for this dimension.
                    # Multiplicity is not a new view; an uncited image cannot
                    # justify choosing a side whose cited pixels are identical.
                    cited={side:{render_digest[i] for i in entry["evidence"] if evidence[i][0]==side} for side in "AB"}
                    require(cited["A"]!=cited["B"] or entry["choice"] not in ("A","B"),"capturas idênticas não sustentam preferência por um lado")
                if DIMS[d][0]=="interaction":
                    require(set(entry["evidence"])==set(interactions),"comparação deve contabilizar todas as tarefas declaradas")
                    require(all(r["state"]!="NAO_MEDIDO" for r in interactions.values()),"tarefas não comparáveis ou não medidas")
                    same={side:collections.Counter((r["task"],r["criterion"],r["environment"]) for i,r in interactions.items() if evidence[i][0]==side) for side in "AB"}
                    require(same["A"] and same["A"]==same["B"],"tarefas não comparáveis ou não medidas")
    uniques(ids);require(set(ids)==set(assigned),"julgamento incompleto")
    return True

def summarize(study,packets,key,reviews,root,study_root):
    validate_study(study,study_root)
    exact(key,["study_digest","seed","packet_digests","mapping"])
    integer(key["seed"],0,2**63-1)
    expected_packets,expected_key,_=allocation(study,key["seed"])
    # Exact canonical equality catches omissions, additional fields, or an
    # accidentally inverted map. This is not authentication against fraud.
    require(canonical(key)==canonical(expected_key),"alocação/mapeamento divergente")
    require(type(packets) is dict and type(reviews) is dict and set(packets)==set(expected_packets)==set(reviews),"avaliações ou packets faltantes/duplicados")
    require(canonical(packets)==canonical(expected_packets),"packets não correspondem à alocação")
    counts={d:collections.Counter() for d in DIMS}
    for rid,packet in packets.items():
        require(digest(packet)==key["packet_digests"][rid],"packet trocado")
        review=reviews[rid];validate_review(packet,review,root/rid)
        for p in review["judgments"]:
            for d,result in p["dimensions"].items():
                choice=result["choice"];side=expected_key["mapping"][rid+"/"+p["pair"]]
                counts[d][side.get(choice,choice)]+=1
    return {"scope":"MECHANISM_ONLY" if study["scope"]=="MECHANISM_ONLY" else "DESCRIPTIVE_ONLY",
            "reviewers":len(reviews),"paired_trials":sum(len(p["pairs"]) for p in packets.values()),
            "dimensions":{d:dict(c) for d,c in counts.items()},
            "declared_effects":{v["arm"]:[w["effect"]["state"] for p in study["pairs"] for w in p["variants"] if w["arm"]==v["arm"]] for v in study["pairs"][0]["variants"]},
            "generation_declared":{arm:[{"seconds":v["run"]["seconds"],"tokens":v["run"]["tokens"]} for p in study["pairs"] for v in p["variants"] if v["arm"]==arm] for arm in ("control","candidate")},
            "efficacy":"NAO_MEDIDO","approval":"NOT_AUTOMATED"}

def render_html(packet):
    # Render capture artifacts only; never execute submitted HTML.
    data=json.dumps({"packet":packet,"hash":digest(packet),"dims":DIMS},ensure_ascii=True).replace("<","\\u003c")
    return """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Comparação cega</title>
<style>body{font:16px/1.55 system-ui;max-width:76rem;margin:auto;padding:1.5rem;background:#f8f7f3;color:#17212b}h1,h2{line-height:1.2}section{border-top:1px solid #adb6bb;padding:1rem 0}.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.25rem}img{width:100%;height:auto;border:1px solid #707d89}label{display:block;font-weight:600}fieldset{margin:1rem 0}textarea,select{font:inherit;width:100%;box-sizing:border-box}button{font:inherit;padding:.6em}textarea{min-height:3em}@media(max-width:650px){.pair{grid-template-columns:1fr}}</style>
<h1>Comparação cega · protocolo</h1><p id="brief"></p><p>Escolha por dimensão. Empate, ambas inadequadas e não medido são respostas legítimas. Capturas não provam usabilidade ou efeito. Nenhum selo automático.</p><form id="form"><div id="pairs"></div><button>Gerar JSON de avaliação</button></form><p id="msg" role="status"></p><pre id="out" style="white-space:pre-wrap"></pre>
<script type="application/json" id="data">"""+data+"""</script><script>
const {packet,hash,dims}=JSON.parse(document.querySelector('#data').textContent)
const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n}
document.querySelector('#brief').textContent=packet.scope+' · '+packet.brief
const fields=[]
for(const p of packet.pairs){
 const sec=el('section'),grid=el('div');grid.className='pair';sec.append(el('h2',p.id),grid)
 for(const [side,info] of Object.entries(p.sides)){
  const col=el('div');col.append(el('h3',side))
  for(const e of info.evidence){if(e.kind==='render'){const img=el('img');img.src=e.file;img.alt='Captura '+side;const link=el('a');link.href=e.file;link.target='_blank';link.rel='noopener';link.setAttribute('aria-label','Abrir captura '+side+' em tamanho original');link.append(img);col.append(link)}else{const a=el('a','Recibo '+e.id);a.href=e.file;col.append(a)}}
  grid.append(col)
 }
 const result={}
 for(const [name,[kind,help]] of Object.entries(dims)){
  const f=el('fieldset'),s=el('select'),t=el('textarea');f.append(el('legend',name),el('p',help))
  const available=Object.values(p.sides).every(info=>info.evidence.some(e=>e.kind===kind))
  for(const value of ['NAO_MEDIDO','A','B','TIE','BOTH_INADEQUATE']){if(!available&&value!=='NAO_MEDIDO')continue;const o=el('option',value);o.value=value;s.append(o)}
  s.setAttribute('aria-label',name+' escolha');t.setAttribute('aria-label',name+' evidência concreta ou limite');t.required=true
  f.append(s,t);sec.append(f);result[name]={s,t,kind}
 }
 document.querySelector('#pairs').append(sec);fields.push({p,result})
}
document.querySelector('#form').onsubmit=e=>{e.preventDefault();const judgments=fields.map(({p,result})=>({pair:p.id,dimensions:Object.fromEntries(Object.entries(result).map(([name,{s,t,kind}])=>[name,{choice:s.value,reason:t.value,evidence:s.value==='NAO_MEDIDO'?[]:Object.values(p.sides).flatMap(info=>info.evidence.filter(e=>e.kind===kind).map(e=>e.id))}]))}));const r={schema:1,packet_sha256:hash,reviewer:packet.reviewer,judgments};document.querySelector('#out').textContent=JSON.stringify(r,null,2);document.querySelector('#msg').textContent='JSON gerado; copie e valide com bench.py. Sem aprovação automática.'}
</script></html>"""

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="cmd",required=True)
    p=sub.add_parser("prepare");p.add_argument("study",type=Path);p.add_argument("out",type=Path);p.add_argument("--seed",type=int,required=True)
    p=sub.add_parser("validate-review");p.add_argument("packet",type=Path);p.add_argument("review",type=Path)
    a=parser.parse_args()
    if a.cmd=="prepare":prepare(read(a.study),a.study.parent,a.out,a.seed)
    else:validate_review(read(a.packet),read(a.review),a.packet.parent);print("PASSOU: estrutura/vínculo da avaliação; não atesta qualidade")
if __name__=="__main__":main()
