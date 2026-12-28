"""Generate identical topology with one intentionally authored layout and Graphviz auto-layout.
Only standard library + optional dot process; input entirely synthetic."""
import json, subprocess, html, pathlib
D=pathlib.Path(__file__).parent
nodes={'draft':('Rascunho',88,55),'review':('Revisão',288,55),'fix':('Correção',288,164),'approve':('Aprovação',488,55),'publish':('Publicação',488,164),'reject':('Rejeitado',88,164)}
edges=[('draft','review','enviar'),('review','approve','aceitar'),('review','fix','revisar'),('fix','review','reavaliar'),('approve','publish','publicar'),('review','reject','encerrar')]
dot='digraph fluxo { graph [rankdir=LR,bgcolor=transparent,pad=.08,nodesep=.32,ranksep=.40]; node [shape=box, style="rounded,filled",fillcolor="#f7f3e9",color="#747d73",fontname="Liberation Sans",fontsize=13,margin=".11,.09"]; edge [color="#697569",fontname="Liberation Sans",fontsize=9,arrowsize=.58];\n'
for k,(label,_,_) in nodes.items(): dot+=f'{k} [label="{label}"];\n'
for a,b,n in edges:dot+=f'{a} -> {b} [label="{n}"];\n'
(D/'flow.dot').write_text(dot+'}\n')
for out in ('svg','plain'):
 subprocess.run(['dot',f'-T{out}',str(D/'flow.dot'),'-o',str(D/f'flow.{out}')],check=True)
manual='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 220" aria-label="Fluxo de revisão"><defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0 10 5 0 10Z" fill="#697569"/></marker></defs>'
# A hand-directed diagram deliberately puts review, approval and rejection in consistent visual positions.
routes=[('M145 55H230',186,46),('M345 55H430',388,46),('M277 76V141',249,113),('M299 142V77',324,113),('M488 76V142',513,112),('M231 75 145 143',169,114)]
for (a,b,label),(p,x,y) in zip(edges,routes): manual+=f'<path data-edge="{a}:{b}" d="{p}" fill="none" stroke="#697569" stroke-width="1.5" marker-end="url(#a)"/><text x="{x}" y="{y}" font-size="10" text-anchor="middle" fill="#454f45">{html.escape(label)}</text>'
for k,(label,x,y) in nodes.items():
 manual+=f'<g data-node="{k}"><rect x="{x-57}" y="{y-21}" width="114" height="42" rx="4" fill="#f7f3e9" stroke="#747d73"/><text x="{x}" y="{y+4}" text-anchor="middle" font-size="13" fill="#26332b">{html.escape(label)}</text></g>'
(D/'flow-manual.svg').write_text(manual+'</svg>')
(D/'flow-model.json').write_text(json.dumps({'nodes':nodes,'edges':edges},ensure_ascii=False,indent=2))
# independently parse output topology for exact sets; compare no layout-specific assumption.
import xml.etree.ElementTree as ET
N={'s':'http://www.w3.org/2000/svg'}
r=ET.parse(D/'flow.svg').getroot()
got_nodes={x.find('s:title',N).text for x in r.findall('.//s:g[@class="node"]',N)}
got_edges={tuple(x.find('s:title',N).text.split('->')) for x in r.findall('.//s:g[@class="edge"]',N)}
assert got_nodes==set(nodes)
assert got_edges=={(a,b) for a,b,_ in edges}
lines=(D/'flow.plain').read_text().splitlines()
p=[l.split() for l in lines if l.startswith('node ')]
boxes=[(v[1],*map(float,v[2:6])) for v in p]
for i,(a,x,y,w,h) in enumerate(boxes):
 for b,x2,y2,w2,h2 in boxes[i+1:]:
  assert abs(x-x2)+1e-5 >= (w+w2)/2 or abs(y-y2)+1e-5 >= (h+h2)/2,(a,b)
m=ET.parse(D/'flow-manual.svg').getroot()
assert {x.attrib['data-node'] for x in m.findall('.//s:g[@data-node]',N)}==set(nodes)
assert {tuple(x.attrib['data-edge'].split(':')) for x in m.findall('.//s:path[@data-edge]',N)}==got_edges
print(json.dumps({'machine_nodes':len(got_nodes),'machine_edges':len(got_edges),'node_boxes_non_overlapping':True,'manual_ids_equal_model':True},indent=2))
