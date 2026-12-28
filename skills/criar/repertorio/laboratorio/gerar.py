from pathlib import Path
from html import escape
import json
ROOT=Path(__file__).parent/'prototipos'
ROOT.mkdir(exist_ok=True)

BASE="""
*{box-sizing:border-box}html{color-scheme:light;scroll-behavior:auto}body{margin:0;min-width:0;font-family:Arial,Helvetica,sans-serif}button,input,select,textarea{font:inherit;color:inherit}button,select,input[type=radio]{cursor:pointer}button{min-height:44px}button:disabled{cursor:default}button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible,a:focus-visible,summary:focus-visible,[tabindex]:focus-visible{outline:3px solid #b34318;outline-offset:3px}[hidden]{display:none!important}a{color:inherit;text-underline-offset:.18em}p{line-height:1.55}img,svg{max-width:100%;height:auto}.sr{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}.skip{position:absolute;top:0;left:1rem;transform:translateY(-120%);z-index:9;background:#fff;color:#111;padding:12px}.skip:focus{transform:none}input,textarea,select{min-width:0;max-width:100%}h1,h2,h3,p,dl,figure{margin-top:0}main{min-width:0}
"""
def html(name,title,variant,css,body,script):
    (ROOT/name).write_text(f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{BASE}{css}</style></head>
<body data-variant="{variant}"><a class="skip" href="#main">Ir ao conteúdo</a>{body}<script>{script}</script></body></html>
""",encoding='utf-8')

# 1. Serviço comunitário: conteúdo e tarefa comuns; fluxo em etapas versus ficha integral.
SERVICE="""
:root{--ink:#192d29;--muted:#455b52;--line:#bdc9c0;--paper:#f9faf6;--accent:#245c45}
body{background:var(--paper);color:var(--ink);font-size:17px;border-top:7px solid var(--accent)}
.identity{max-width:1120px;margin:auto;padding:24px 32px;display:flex;align-items:baseline;gap:15px;border-bottom:1px solid var(--line)}
.identity strong{font-size:22px;letter-spacing:-.045em}.identity span{font-size:13px;color:var(--muted)}
.kicker{font-weight:700;letter-spacing:.075em;font-size:12px;text-transform:uppercase;color:var(--accent);margin-bottom:12px}
h1{font-size:clamp(32px,4.8vw,62px);line-height:1.04;letter-spacing:-.055em;margin-bottom:18px}
h2{font-size:clamp(23px,3vw,31px);line-height:1.16;letter-spacing:-.035em}
.context{color:var(--muted);max-width:58ch}
.progress{font-size:13px;letter-spacing:.06em;font-weight:bold;color:var(--muted);display:flex;align-items:center;gap:10px;margin:30px 0 13px}
.progress:before{content:"";width:32px;height:3px;background:var(--accent)}
fieldset{margin:0 0 26px;border:0;padding:0;min-width:0}legend{font-weight:700;font-size:21px;line-height:1.3;padding:0;margin-bottom:14px}
.slot{display:grid;grid-template-columns:22px 1fr;align-items:start;gap:12px;padding:15px 8px;border-bottom:1px solid var(--line);cursor:pointer}
.slot:first-of-type{border-top:1px solid var(--line)}.slot input{width:19px;height:19px;margin:3px 0;accent-color:var(--accent)}
.slot strong{font-size:17px;display:block}.slot small{font-size:14px;color:var(--muted);display:block;margin-top:4px}
label.name{display:block;font-size:16px;font-weight:bold;margin-bottom:9px}
input[type=text]{border:2px solid #61796a;background:white;padding:13px 12px;width:100%;min-height:48px;border-radius:0}
.hint{font-size:14px;color:var(--muted);margin:10px 0 24px}
.actions{display:flex;flex-wrap:wrap;gap:11px;align-items:center;margin-top:18px}
button{border:0;border-radius:0;padding:12px 19px;font-weight:700;color:white;background:var(--accent);line-height:1.22}
button.secondary{background:transparent;color:var(--ink);border:1px solid #718679}
button:hover{filter:brightness(.94)}.receipt{border-top:4px solid var(--accent);padding-top:22px;max-width:580px}
.receipt strong{display:block;font-size:18px}.receipt dl,.review dl,.ledger dl{margin-bottom:20px}
dt{font-size:12px;letter-spacing:.045em;color:var(--muted);font-weight:bold;text-transform:uppercase;margin:18px 0 4px}
dd{margin:0;font-size:19px;line-height:1.45;font-weight:600;overflow-wrap:anywhere}
.foot{color:var(--muted);font-size:13px;border-top:1px solid var(--line);margin-top:36px;padding:16px 0}
@media(max-width:600px){.identity{padding:17px 20px;gap:6px;align-items:flex-start;flex-direction:column}.identity strong{font-size:21px}.identity span{font-size:12px}h1{font-size:36px}.actions{align-items:stretch}.actions button{flex:1 1 140px}.slot{padding:13px 2px}.slot strong{font-size:16px}}
"""
slots="""
<fieldset id="schedule"><legend>Qual horário funciona para você?</legend>
<label class="slot"><input type="radio" name="slot" value="Sábado, 12 de setembro · 9h–11h" required><span><strong>Sábado, 12 de setembro</strong><small>9h–11h</small></span></label>
<label class="slot"><input type="radio" name="slot" value="Sábado, 12 de setembro · 14h–16h"><span><strong>Sábado, 12 de setembro</strong><small>14h–16h</small></span></label>
<label class="slot"><input type="radio" name="slot" value="Domingo, 13 de setembro · 10h–12h"><span><strong>Domingo, 13 de setembro</strong><small>10h–12h</small></span></label>
</fieldset>
"""
identity='<header class="identity"><strong>Casa do Bairro</strong><span>Oficinas abertas · inscrição demonstrativa</span></header>'
context='<p class="context">Aprenda a costurar um pequeno caderno. Material fornecido, sem custo. Casa do Bairro, sala 2. Seis vagas por turma.</p>'
name='<label class="name" for="alias">Nome para a inscrição</label><input id="alias" name="alias" type="text" required maxlength="60" placeholder="Ex.: Pessoa Teste" autocomplete="off"><p class="hint">Use apenas um nome fictício neste laboratório. Nada será enviado.</p>'
review='<dl><dt>Horário escolhido</dt><dd data-slot>—</dd><dt>Nome</dt><dd data-alias>—</dd></dl>'
receipt=f'<section id="receipt" class="receipt" hidden><h2 id="done" tabindex="-1">Inscrição confirmada nesta demonstração</h2><p>Recibo local F-001. Nenhuma vaga real foi reservada.</p>{review}<div class="actions"><button id="edit" class="secondary" type="button">Editar dados</button><button id="restart" type="button">Nova inscrição</button></div></section>'
serviceScript="""
const guided=document.body.dataset.variant==='etapas';
const form=document.querySelector('#enroll'),receipt=document.querySelector('#receipt'),alias=document.querySelector('#alias');
let step=1;
const chosen=()=>form.querySelector('input[name=slot]:checked')?.value||'—';
function sync(){document.querySelectorAll('[data-slot]').forEach(n=>n.textContent=chosen());document.querySelectorAll('[data-alias]').forEach(n=>n.textContent=alias.value.trim()||'—')}
function validAlias(){alias.setCustomValidity(alias.value.trim()?'':'Informe um nome fictício.');return alias.reportValidity()}
function showStep(n,focus=true){step=n;if(!guided)return;document.querySelectorAll('[data-step]').forEach(p=>p.hidden=+p.dataset.step!==n);document.querySelector('#step-label').textContent='Etapa '+n+' de 3';if(focus){if(n===1)(form.querySelector('input[name=slot]:checked')||form.querySelector('input[name=slot]')).focus();else document.querySelector('[data-step="'+n+'"] h2').focus()}sync()}
form.addEventListener('input',()=>{alias.setCustomValidity('');sync()});form.addEventListener('change',sync);
document.querySelectorAll('[data-next]').forEach(b=>b.addEventListener('click',()=>{if(step===1&&!form.querySelector('input[name=slot]:checked')){form.querySelector('input[name=slot]').reportValidity();return}if(step===2&&!validAlias())return;showStep(step+1)}));
document.querySelectorAll('[data-back]').forEach(b=>b.addEventListener('click',()=>showStep(step-1)));
form.addEventListener('submit',e=>{e.preventDefault();if(!validAlias())return;sync();form.hidden=true;receipt.hidden=false;document.querySelector('#done').focus()});
document.querySelector('#edit').addEventListener('click',()=>{receipt.hidden=true;form.hidden=false;if(guided)showStep(1);else (form.querySelector('input[name=slot]:checked')||form.querySelector('input[name=slot]')).focus()});
document.querySelector('#restart').addEventListener('click',()=>{form.reset();alias.setCustomValidity('');sync();receipt.hidden=true;form.hidden=false;if(guided)showStep(1);else form.querySelector('input[name=slot]').focus()});sync();
"""
cssA=SERVICE+"""
main{max-width:840px;margin:0 auto;padding:54px 32px 32px}.intro{max-width:680px}.steps{max-width:560px}.steps h2{margin-bottom:19px}.review{border-top:2px solid var(--line);padding-top:20px}.step-quiet{margin-bottom:8px}.review h2{margin-bottom:16px}
@media(max-width:600px){main{padding:30px 20px}.progress{margin-top:25px}.steps h2{font-size:25px}}
"""
bodyA=identity+f"""<main id="main"><div class="intro"><p class="kicker">Oficina gratuita</p><h1>Encadernação<br>à mão</h1>{context}</div>
<form id="enroll" class="steps"><p class="progress" id="step-label">Etapa 1 de 3</p>
<section data-step="1"><h2 tabindex="-1" class="sr">Escolha o horário</h2>{slots}<div class="actions"><button type="button" data-next>Continuar</button></div></section>
<section data-step="2" hidden><h2 tabindex="-1">Como devemos chamar você?</h2>{name}<div class="actions"><button type="button" data-back class="secondary">Voltar</button><button type="button" data-next>Continuar</button></div></section>
<section data-step="3" class="review" hidden><h2 tabindex="-1">Confira sua inscrição</h2>{review}<div class="actions"><button type="button" class="secondary" data-back>Voltar</button><button id="confirm" type="submit">Confirmar inscrição</button></div></section></form>{receipt}<footer class="foot">Laboratório de interface · Serviço e horários fictícios.</footer></main>"""
html("01-inscricao-etapas.html","Encadernação — inscrição por etapas","etapas",cssA,bodyA,serviceScript)

cssB=SERVICE+"""
body{background:#fff}main{max-width:1120px;margin:auto;padding:44px 32px 27px}.titleblock{display:grid;grid-template-columns:1fr 340px;gap:45px;border-bottom:2px solid var(--ink);padding-bottom:21px;margin-bottom:31px;align-items:end}
.titleblock h1{margin:0;font-size:clamp(34px,4.2vw,58px)}.titleblock .context{font-size:15px;margin:0}.sheet{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:54px}
.form-col h2{font-size:22px;margin-bottom:23px}.sheet fieldset{margin-bottom:30px}legend{font-size:18px}
.ledger{background:#f1f4ef;border-top:5px solid #2e5142;padding:26px 24px;align-self:start}.ledger h2{font-size:26px;margin-bottom:6px}.ledger p{font-size:14px;color:var(--muted)}.serial{font-size:12px;font-weight:bold;letter-spacing:.12em;color:#365f4c}.ledger dd{border-bottom:1px solid var(--line);padding-bottom:13px}.ledger .actions button{width:100%}.foot{margin-top:35px}
@media(max-width:780px){.titleblock,.sheet{grid-template-columns:1fr;gap:18px}.titleblock{padding-bottom:20px;margin-bottom:22px}main{padding:28px 20px}.titleblock .context{font-size:15px}.ledger{padding:22px 18px}.sheet fieldset{margin-bottom:20px}}
"""
bodyB=identity+f"""<main id="main"><div class="titleblock"><div><p class="kicker">Ficha de inscrição · 01</p><h1>Encadernação<br>à mão</h1></div>{context}</div>
<form id="enroll" class="sheet"><div class="form-col"><h2>Preencha sua ficha</h2>{slots}{name}</div><aside class="ledger"><p class="serial">RESUMO DA FICHA</p><h2>Seu encontro</h2><p>Confira os dois dados antes de confirmar.</p>{review}<div class="actions"><button id="confirm" type="submit">Confirmar inscrição</button></div></aside></form>{receipt}<footer class="foot">Laboratório de interface · Serviço e horários fictícios.</footer></main>"""
html("02-inscricao-ficha.html","Encadernação — ficha integral","ficha",cssB,bodyB,serviceScript)

# 2. Dados científicos: mesma série, duas estruturas analíticas.
times=['06h','09h','12h','15h','18h','21h']
series={'Norte':[21.8,22.4,23.7,24.6,25.3,24.2],'Sul':[22.2,22.8,23.5,23.8,None,24.1]}
def fmt(x):return '—' if x is None else f'{x:.1f}'.replace('.',',')
def svgchart(compact):
    w,h=(340,260) if compact else (720,365)
    left=34 if compact else 54;right=w-22 if compact else w-28;top=24;bottom=h-39
    xs=[left+(right-left)*i/5 for i in range(6)]
    def y(v):return bottom-(v-21)/(26-21)*(bottom-top)
    size=11 if compact else 14
    elements=[f'<text class="axis" x="{left}" y="15" font-size="{size}">°C</text>']
    for tick in range(21,27):
        yy=y(tick)
        elements.append(f'<path class="grid" d="M{left} {yy:.1f}H{right}"/><text class="axis" x="{left-8}" y="{yy+4:.1f}" text-anchor="end" font-size="{size}">{tick}</text>')
    elements.append(f'<path class="threshold" d="M{left} {y(24):.1f}H{right}"/><text class="ref" x="{left+8}" y="{y(24)-8:.1f}" text-anchor="start" font-size="{size}">24° ref.</text>')
    for i,t in enumerate(times):
        elements.append(f'<text class="axis" x="{xs[i]:.1f}" y="{bottom+19}" text-anchor="middle" font-size="{size}">{t}</text>')
    for name,values in series.items():
        color='#1b6275' if name=='Norte' else '#a35825'
        cls=name.lower()
        parts=[];current=[]
        for i,v in enumerate(values):
            if v is None:
                if current:parts.append(current);current=[]
            else:current.append((xs[i],y(v)))
        if current:parts.append(current)
        for path in parts:
            if len(path)>1:
                d=' '.join(f'{"M" if i==0 else "L"}{x:.1f} {yy:.1f}' for i,(x,yy) in enumerate(path))
                dash = "stroke-dasharray='6 4'" if name == "Sul" else ""
                elements.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{2.3 if compact else 3}" {dash}/>')
        for i,v in enumerate(values):
            if v is None:continue
            x=xs[i];yy=y(v);tag=f'data-point="{name}-{i}" class="point {cls}" fill="{color}" stroke="#fff" stroke-width="1.4"'
            if name=='Norte':elements.append(f'<circle cx="{x:.1f}" cy="{yy:.1f}" r="{4 if compact else 5}" {tag}/>')
            else:elements.append(f'<rect x="{x-4:.1f}" y="{yy-4:.1f}" width="8" height="8" {tag}/>')
    return f'<svg class="{"short" if compact else "wide"}" viewBox="0 0 {w} {h}" role="img" aria-label="Temperatura das estações Norte e Sul ao longo de seis horários; referência em 24 graus. Dados exatos na tabela.">{"".join(elements)}</svg>'

def table():
    rows=[]
    for i,t in enumerate(times):
        cells=[]
        for name,values in series.items():
            v=values[i];high=v is not None and v>=24
            text='<span class="missing" aria-label="Sem leitura">—</span>' if v is None else fmt(v)+(' <span aria-label="Na referência ou acima">+</span>' if high else '')
            cells.append(f'<td data-cell="{name}-{i}" class="{"above" if high else ("void" if v is None else "")}">{text}</td>')
        rows.append(f'<tr><th scope="row">{t}</th>{"".join(cells)}</tr>')
    return '<table><caption>Leituras em °C</caption><thead><tr><th scope="col">Hora</th><th scope="col">Norte</th><th scope="col">Sul</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table>'
DATACSS="""
:root{--ink:#172b33;--muted:#405961;--rule:#c9d5d5;--accent:#1b6275;--paper:#f7f9f7}body{background:var(--paper);color:var(--ink);font-size:16px}header{max-width:1200px;margin:auto;padding:22px 32px 17px;border-bottom:1px solid var(--rule);display:flex;gap:18px;align-items:baseline}header strong{font-size:19px;letter-spacing:-.045em}header small{font-size:12px;color:var(--muted);font-weight:bold;letter-spacing:.07em;text-transform:uppercase}
main{max-width:1200px;margin:auto;padding:30px 32px 30px}.eyebrow{font-size:12px;text-transform:uppercase;letter-spacing:.105em;color:var(--accent);font-weight:bold;margin:0 0 10px}h1{font-size:clamp(30px,4vw,54px);line-height:1.08;letter-spacing:-.05em;margin-bottom:12px}.subtitle{max-width:74ch;color:var(--muted);font-size:16px;margin:0 0 30px}.chart-area{min-width:0}.legend{display:flex;flex-wrap:wrap;gap:14px 22px;margin:2px 0 13px;font-size:14px;font-weight:bold}.legend span{display:inline-flex;align-items:center;gap:8px}.key{width:35px;height:3px;background:#1b6275;position:relative}.key:after{content:"";width:8px;height:8px;position:absolute;left:13px;top:-2.5px;background:#1b6275;border-radius:100%}.key.south{height:0;border-top:3px dashed #a35825;background:none}.key.south:after{background:#a35825;border-radius:0;top:-5px}
figure{margin:0}.graph svg{display:block;width:100%}.graph svg.short{display:none}.grid{stroke:#d9e2e1;stroke-width:1;fill:none}.axis{fill:#29434a}.threshold{stroke:#42595a;stroke-dasharray:4 4;stroke-width:1.3}.ref{fill:#31484c;font-weight:700}.point.selected{stroke:#111;stroke-width:3}
figcaption{font-size:14px;line-height:1.5;color:var(--muted);border-top:1px solid var(--rule);padding-top:11px}
details{margin-top:18px;border-bottom:1px solid var(--rule);padding-bottom:12px}summary{cursor:pointer;font-weight:bold;padding:10px 0;min-height:44px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:16px}caption{text-align:left;color:var(--muted);font-size:13px;margin:0 0 7px}
th,td{padding:11px 9px;text-align:right;border-bottom:1px solid var(--rule)}th:first-child{text-align:left}thead th{color:var(--muted);font-size:13px;text-transform:uppercase;letter-spacing:.05em;border-bottom:2px solid #577177}td.above{background:#dce8de}td.void{background:#eee9df;color:#715d37}.missing{font-weight:bold}td.selected{box-shadow:inset 0 0 0 2px #1f4b50;font-weight:bold}
.consult{border-top:4px solid #1b6275;padding:23px 0 0;min-width:0;align-self:start}.consult h2{font-size:24px;letter-spacing:-.035em;margin-bottom:15px}.consult label{font-size:14px;font-weight:bold;display:block;margin:12px 0 5px}.consult select{width:100%;min-height:46px;border:1px solid #779298;border-radius:0;background:#fff;padding:9px}.consult button{border:0;border-radius:0;min-height:44px;background:#1b6275;color:#fff;font-weight:bold;padding:10px 13px}.consult button.secondary{background:transparent;border:1px solid #809a9b;color:var(--ink)}.row-actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:15px}.reading{margin-top:23px;border-top:1px solid var(--rule);padding-top:18px;overflow-wrap:break-word}.reading strong{font-size:36px;line-height:1.1;letter-spacing:-.04em;display:block}.reading small{display:block;color:var(--muted);line-height:1.5;margin-top:7px}.source{font-size:12px;color:var(--muted);padding:17px 0;margin-top:26px;border-top:1px solid var(--rule)}
@media(max-width:680px){header{padding:17px 20px;display:block}header small{display:block;margin-top:4px}main{padding:25px 20px}.subtitle{margin-bottom:20px}.graph svg.wide{display:none}.graph svg.short{display:block}.consult h2{font-size:22px}.row-actions button{flex:1 1 100px}th,td{padding:9px 5px;font-size:14px}.legend{gap:10px}.source{margin-top:20px}}
"""
headerD='<header><strong>Caderno de campo</strong><small>Ensaio 04 · dados sintéticos</small></header>'
introD='<p class="eyebrow">Observação de temperatura superficial</p><h1>Um dia, duas estações</h1><p class="subtitle">Seis horários por estação, de 6h a 21h. Compare a variação da água e consulte o valor exato. Referência didática: 24 °C.</p>'
consult="""<aside class="consult" aria-label="Consulta pontual"><h2>Consultar leitura</h2><form id="query"><label for="station">Estação</label><select id="station"><option>Norte</option><option>Sul</option></select><label for="time">Hora</label><select id="time"><option value="0">06h</option><option value="1">09h</option><option value="2">12h</option><option value="3" selected>15h</option><option value="4">18h</option><option value="5">21h</option></select><div class="row-actions"><button id="consult" type="submit">Consultar</button><button id="reset-query" type="button" class="secondary">Reiniciar</button></div></form><div class="reading" id="output" role="status"><span id="which"></span><strong id="value"></strong><small id="meaning"></small></div></aside>"""
datascript=f"""
const values={json.dumps(series)},hours={json.dumps(times)};
const station=document.querySelector('#station'),time=document.querySelector('#time');
const query=document.querySelector('#query');
function show(){{
  const s=station.value,i=+time.value,v=values[s][i];
  document.querySelector('#which').textContent=s+' · '+hours[i];
  document.querySelector('#value').textContent=v===null?'Sem leitura':v.toFixed(1).replace('.',',')+' °C';
  document.querySelector('#meaning').textContent=v===null?'Valor ausente; não equivale a zero.':v>=24?'Na referência de 24 °C ou acima.':'Abaixo da referência de 24 °C.';
  document.querySelectorAll('[data-point],[data-cell]').forEach(el=>el.classList.toggle('selected',(el.dataset.point||el.dataset.cell)===s+'-'+i))
}}
query.addEventListener('submit',e=>{{e.preventDefault();show()}});
document.querySelector('#reset-query').addEventListener('click',()=>{{query.reset();show()}});show();
"""
cssDA=DATACSS+"""
.layout{display:grid;grid-template-columns:minmax(0,1fr) 288px;gap:55px}.graph{padding-top:4px}.chart-area{border-top:1px solid #8ea9aa;padding-top:18px}.source{display:flex;justify-content:space-between;gap:16px}.source span:last-child{text-align:right}
@media(max-width:850px){.layout{grid-template-columns:1fr;gap:30px}.source{display:block}.source span{display:block;text-align:left!important}}
"""
bodyDA=headerD+f"""<main id="main">{introD}<div class="layout"><section class="chart-area"><figure><div class="legend"><span><i class="key"></i>Norte</span><span><i class="key south"></i>Sul</span></div><div class="graph">{svgchart(False)}{svgchart(True)}</div><figcaption>O trecho da série Sul às 18h está ausente, por isso não há linha ligando 15h a 21h. A referência de 24 °C não representa um limite ambiental real.</figcaption></figure><details><summary>Ver tabela de valores</summary>{table()}<p class="hint">+ indica 24 °C ou mais. — indica ausência.</p></details></section>{consult}</div><footer class="source"><span>Dados originais fictícios para inspeção de visualização, não medições ambientais.</span><span>Unidade: graus Celsius.</span></footer></main>"""
html("03-campo-curvas.html","Temperatura da água — curvas","curvas",cssDA,bodyDA,datascript)
cssDB=DATACSS+"""
main{max-width:1120px}.ledger-layout{display:grid;grid-template-columns:minmax(0,1fr) 295px;gap:60px}.matrix{border-top:4px solid #172b33;padding-top:20px}.matrix h2{font-size:22px;letter-spacing:-.03em;margin-bottom:15px}.matrix table th,.matrix table td{padding:15px 12px}.matrix td{font-size:23px;letter-spacing:-.035em}.matrix td span{font-size:14px;vertical-align:super}.matrix th{font-size:15px}.matrix thead th{font-size:13px}.matrix .missing{font-size:24px;vertical-align:baseline}.legendbox{display:flex;flex-wrap:wrap;gap:8px 18px;color:var(--muted);font-size:13px;margin:18px 0}.legendbox span{padding:6px 9px;border-left:3px solid #7f9986;background:#edf2eb}.legendbox span:last-child{background:#eee9df;border-color:#9b8967}.matrix-note{font-size:14px;color:var(--muted);max-width:65ch}
@media(max-width:780px){.ledger-layout{grid-template-columns:1fr;gap:25px}.matrix table th,.matrix table td{padding:11px 7px}.matrix td{font-size:19px}.matrix thead th{font-size:12px}}
"""
bodyDB=headerD+f"""<main id="main">{introD}<div class="ledger-layout"><section class="matrix"><h2>Quadro de leituras</h2>{table()}<div class="legendbox"><span>+ 24 °C ou mais</span><span>— Sem leitura</span></div><p class="matrix-note">O quadro mostra cada valor sem interpolação. Às 18h não há observação da estação Sul. Referência apenas didática.</p></section>{consult}</div><footer class="source">Dados originais fictícios para inspeção de visualização, não medições ambientais. Unidade: graus Celsius.</footer></main>"""
html("04-campo-matriz.html","Temperatura da água — matriz","matriz",cssDB,bodyDB,datascript)

# 3. Editorial: a mesma prosa original, leitura contínua e mesa de estudo.
READCSS="""
:root{--ink:#26332c;--muted:#546259;--paper:#faf8f0;--rule:#d4cbb7;--accent:#476b5c}body{background:var(--paper);color:var(--ink)}header{max-width:1200px;margin:auto;padding:20px 30px;border-bottom:1px solid var(--rule);display:flex;align-items:center;justify-content:space-between;gap:12px}header strong{font-family:Georgia,serif;font-size:23px;font-weight:normal;letter-spacing:-.03em}header span{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.1em;font-weight:bold}main{min-width:0}.reading-nav{font-size:14px;color:var(--muted);line-height:1.6}.reading-nav a{display:inline-block;padding:8px 0;min-height:40px}.reading-nav a:focus-visible{outline-offset:1px}
article{font-family:Georgia,'Times New Roman',serif;line-height:1.7;font-size:21px;max-width:63ch;min-width:0}article p{line-height:1.72;margin-bottom:1.1em}article h1{font-family:Georgia,serif;font-weight:normal;letter-spacing:-.055em;font-size:clamp(42px,5.2vw,68px);line-height:1.04;margin:17px 0 19px}article h2{font-family:Georgia,serif;font-weight:normal;letter-spacing:-.03em;font-size:29px;line-height:1.15;margin:30px 0 12px}.kicker{font-family:Arial,sans-serif;letter-spacing:.115em;text-transform:uppercase;font-size:12px;font-weight:bold;color:var(--muted);margin:0}.byline{font:14px Arial,sans-serif;color:var(--muted);line-height:1.5;margin:0 0 24px}.lead:first-letter{font-size:1.8em;line-height:1;float:left;margin:6px 5px 0 0;color:var(--accent)}.target{border-left:3px solid #948266;padding-left:15px;margin-left:0;font-style:italic}.target.saved{background:#f0e1b5;border-color:#876d2d;padding-top:7px;padding-bottom:7px}.mark-line{font-family:Arial,sans-serif;display:flex;align-items:center;gap:10px;margin:0 0 22px}.mark-line span{font-size:12px;color:var(--muted)}button{padding:10px 14px;border:1px solid #648478;border-radius:1px;background:transparent;color:#264e43;font-family:Arial,sans-serif;font-size:14px;font-weight:bold;min-height:44px;line-height:1.25}button.primary{background:#3c6252;color:white;border-color:#3c6252}button:hover{background:#e9eee6}button.primary:hover{background:#304f43}
.notebook{font-family:Arial,sans-serif;min-width:0;border-top:3px solid #476b5c;padding-top:19px}.notebook h2{font:normal 28px Georgia,serif;letter-spacing:-.035em;margin-bottom:13px}.notebook p{font-size:14px;color:var(--muted);line-height:1.55}.notebook label{font-size:14px;font-weight:bold;display:block;margin:0 0 8px}.notebook textarea{width:100%;background:#fffdf6;border:1px solid #a69b80;border-radius:0;padding:13px;min-height:112px;resize:vertical;line-height:1.5;font-size:16px}.notebook .actions{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0 15px}.notebook blockquote{margin:0 0 16px;padding-left:13px;border-left:2px solid #9c8e71;font:italic 18px/1.45 Georgia,serif}.note-result{white-space:pre-wrap;overflow-wrap:anywhere;color:var(--ink)!important;line-height:1.6!important}.notebook .note-help{font-size:12px}.footer{max-width:1200px;margin:25px auto 0;padding:18px 30px;border-top:1px solid var(--rule);font:12px Arial,sans-serif;color:var(--muted)}
@media(max-width:650px){header{padding:16px 20px;align-items:flex-start;flex-direction:column;gap:5px}article{font-size:19px;line-height:1.7}article h1{font-size:44px}article h2{font-size:26px}.footer{padding:16px 20px}.notebook .actions button{flex:1 1 120px}}
"""
headerR='<header><strong>Margem</strong><span>Leitura de ensaio · 01</span></header>'
articleR="""<article id="article"><p class="kicker">Ensaio breve · texto original</p><h1>O caderno<br>das marés</h1><p class="byline">Um exercício de observação · Caderno 1</p><h2 id="parte1" tabindex="-1">1. A linha de sal</h2><p class="lead">Na primeira manhã, Irene levou um caderno vazio até o cais. Não escreveu a hora da chegada, mas o desenho que a água havia deixado na madeira: três linhas curvas, uma concha e um risco de sal. O vento apagaria tudo antes do almoço.</p><p id="trecho" class="target" tabindex="-1">Quando a água recua, a pedra não mostra o tempo: mostra a demora.</p><div class="mark-line"><button id="mark" type="button">Marcar frase</button><span>Trecho de referência</span></div><p>Ela anotou a frase para poder voltar a ela sem reconstruir a manhã inteira. O papel guardava menos do que o cais, mas o suficiente para encontrar de novo a pergunta.</p><h2 id="parte2" tabindex="-1">2. A segunda visita</h2><p>À tarde, a linha de sal havia desaparecido. Em seu lugar, havia uma pequena poça refletindo as janelas do armazém. Irene abriu o caderno na página marcada e escreveu uma única observação: a paisagem mudara; a pergunta, não.</p></article>"""
navR='<nav class="reading-nav" aria-label="Seções"><a href="#parte1">1. A linha de sal</a><a href="#parte2">2. A segunda visita</a></nav>'
notebook="""<aside id="notebook" class="notebook"><p class="kicker">Caderno</p><h2 tabindex="-1" id="note-title">Nota de leitura</h2><p id="note-empty">Marque a frase no texto para guardar uma observação e retornar ao trecho.</p><form id="note-form" hidden><blockquote>Quando a água recua, a pedra não mostra o tempo: mostra a demora.</blockquote><label for="note">Sua observação</label><textarea id="note" required maxlength="400" placeholder="Uma ideia sobre a frase…"></textarea><div class="actions"><button id="save" type="submit" class="primary">Guardar nota</button><button id="cancel" type="button">Cancelar</button></div></form><div id="note-saved" hidden><blockquote>Quando a água recua, a pedra não mostra o tempo: mostra a demora.</blockquote><p class="note-result" id="note-result"></p><div class="actions"><button id="source" type="button" class="primary">Voltar ao trecho</button><button id="remove" type="button">Remover nota</button></div></div><p class="note-help" id="note-status">Demonstração local. Não inclua dados pessoais.</p></aside><div class="sr" id="announce" role="status"></div>"""
readScript="""
const form=document.querySelector('#note-form'),field=document.querySelector('#note'),saved=document.querySelector('#note-saved'),empty=document.querySelector('#note-empty'),target=document.querySelector('#trecho'),mark=document.querySelector('#mark'),status=document.querySelector('#note-status'),notebook=document.querySelector('#notebook');
const key='margem-fixture-'+document.body.dataset.variant;
let value='';try{value=sessionStorage.getItem(key)||''}catch{}
function message(text){status.textContent=text;document.querySelector('#announce').textContent=text}
function render(){form.hidden=true;saved.hidden=!value;empty.hidden=!!value;notebook.hidden=document.body.dataset.variant==='leitura'&&!value;target.classList.toggle('saved',!!value);document.querySelector('#note-result').textContent=value;mark.textContent=value?'Editar nota':'Marcar frase'}
mark.addEventListener('click',()=>{notebook.hidden=false;form.hidden=false;saved.hidden=true;empty.hidden=true;field.value=value;field.focus()});
form.addEventListener('submit',e=>{e.preventDefault();if(!field.value.trim()){field.focus();return}value=field.value;try{sessionStorage.setItem(key,value)}catch{};render();message('Nota guardada nesta sessão.');document.querySelector('#source').focus()});
document.querySelector('#cancel').addEventListener('click',()=>{render();mark.focus()});
document.querySelector('#source').addEventListener('click',()=>{target.focus();target.scrollIntoView({block:'center'});message('Trecho de origem localizado.')});
document.querySelector('#remove').addEventListener('click',()=>{value='';try{sessionStorage.removeItem(key)}catch{};render();message('Nota removida.');mark.focus()});
render();
"""
cssRA=READCSS+"""
main{max-width:850px;margin:auto;padding:25px 35px 38px}.reading-nav{display:flex;gap:22px;border-bottom:1px solid var(--rule);padding-bottom:9px;margin-bottom:31px}article{margin:0 auto}.notebook{max-width:580px;margin:32px auto 0;padding:20px 0 6px}
@media(max-width:650px){main{padding:20px 22px}.reading-nav{margin-bottom:24px;gap:12px;flex-wrap:wrap}article h1{font-size:42px}}
"""
bodyRA=headerR+f'<main id="main">{navR}{articleR}{notebook}</main><footer class="footer">Margem · texto original e interface de laboratório. Não é um produto instalado.</footer>'
html("05-margem-leitura.html","Margem — leitura contínua","leitura",cssRA,bodyRA,readScript)
cssRB=READCSS+"""
main{max-width:1320px;margin:auto;padding:33px 30px 30px;display:grid;grid-template-columns:180px minmax(0,1fr) 280px;gap:38px;align-items:start}.reading-nav{border-top:2px solid #83937c;padding:17px 0 0}.reading-nav:before{content:"ÍNDICE";display:block;font-size:11px;font-weight:bold;letter-spacing:.13em;margin:0 0 12px}.reading-nav a{display:block;border-bottom:1px solid var(--rule);padding:10px 0}.notebook{background:#f1efe3;padding:19px 17px 8px;border-top:4px solid #476b5c}article{max-width:56ch;font-size:20px}.notebook .actions{gap:6px}.notebook .actions button{width:100%}
@media(max-width:1000px){main{grid-template-columns:minmax(0,1fr) 255px;gap:25px}.reading-nav{grid-column:1/-1;display:flex;gap:18px;border-bottom:1px solid var(--rule);align-items:center;padding:10px 0}.reading-nav:before{margin:0}.reading-nav a{border:0}}
@media(max-width:700px){main{display:block;padding:20px 22px}.reading-nav{display:flex;flex-wrap:wrap;margin-bottom:22px;gap:9px 17px}.reading-nav:before{width:100%}.reading-nav a{padding:3px 0;min-height:36px}article{font-size:19px}.notebook{margin-top:29px;padding:20px 16px}.notebook .actions button{width:auto}}
"""
bodyRB=headerR+f'<main id="main">{navR}{articleR}{notebook}</main><footer class="footer">Margem · texto original e interface de laboratório. Não é um produto instalado.</footer>'
html("06-margem-estudo.html","Margem — mesa de estudo","estudo",cssRB,bodyRB,readScript)
print('Prototipos:',len(list(ROOT.glob('*.html'))))
