// Sonda opcional de navegador real; fixture neutra, sem CDN nem dados reais.
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import {mkdir,writeFile,readFile} from 'node:fs/promises'
import {createHash} from 'node:crypto'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {resolve,join} from 'node:path'

const root=fileURLToPath(new URL('../../',import.meta.url))
const out=process.argv[2]
const python=process.env.PYTHON||'python3'
if(!out){console.error('Uso: node docs/provas/estados-compostos.mjs DIRETORIO_NOVO');process.exit(1)}
// Python antes de qualquer render: alias da Store responde com código não zero, não erro de spawn.
const probe=spawnSync(python,['-I','-B','-c','import sys;sys.exit(0 if sys.version_info>=(3,11) else 1)'],{encoding:'utf8'})
if(probe.error||probe.status!==0){console.error('NAO_MEDIDO: Python 3.11+ indisponível; configure PYTHON com o caminho completo do interpretador.');process.exit(2)}
let browser
let chromium
try{({chromium}=await import(process.env.PLAYWRIGHT_PATH?pathToFileURL(resolve(process.env.PLAYWRIGHT_PATH)).href:'playwright-core'))}
catch(e){if(e?.code==='ERR_MODULE_NOT_FOUND'){console.error('NAO_MEDIDO: Playwright indisponível; configure PLAYWRIGHT_PATH.');process.exit(2)}throw e}
try{browser=await chromium.launch({executablePath:process.env.CHROMIUM||undefined,headless:true})}
catch(e){if(/Executable doesn't exist/.test(String(e?.message))){console.error('NAO_MEDIDO: Chromium indisponível; configure CHROMIUM.');process.exit(2)}throw e}

const html=variant=>`<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Painel sintético</title><style>
:root{--fg:#1c1c1c;--bg:#f0f0f0;--shade:#969696;color:var(--fg);background:var(--bg);font:16px system-ui}
:root[data-theme=noite]{--fg:#eeeeee;--bg:#141414;--shade:#878787}
body{margin:16px}h1{font-size:22px}#sample{position:relative;width:250px;max-width:100%;height:54px;background:var(--bg);color:var(--fg);font:20px/54px monospace;font-weight:400;text-align:center;overflow:hidden}
.layer{position:absolute;inset:0;background:var(--shade);opacity:.30;pointer-events:none}
#controls{display:flex;gap:10px;flex-wrap:wrap}#controls[data-layout=compacto]{flex-direction:column;align-items:flex-start}
#independent{margin-left:8px}button{font:inherit;padding:8px;color:var(--fg);background:var(--bg);border:1px solid currentColor}button:focus-visible{outline:3px solid currentColor;outline-offset:3px}
</style><h1>Painel de inspeção</h1><p id="sample">LOTE 8 / ESTÁVEL</p><div id="controls"></div><p><button data-action="independente" onclick="this.nextElementSibling.value=Number(this.nextElementSibling.value)+1">Ação independente</button> <output id="independent">0</output></p><p role="status">Sinais aplicados: <output id="count">0</output></p><script>
const variant=${JSON.stringify(variant)}, controls=document.querySelector('#controls'), sample=document.querySelector('#sample'), output=document.querySelector('#count'), bp=matchMedia('(max-width:500px)');let n=0;
function paint(){const wanted=variant==='sobreposto'?n:Math.min(1,n);for(const e of sample.querySelectorAll('.layer'))e.remove();for(let i=0;i<wanted;i++){const x=document.createElement('i');x.className='layer';x.setAttribute('aria-hidden','true');sample.append(x)}output.textContent=n}
function render(){const key=controls.contains(document.activeElement)?document.activeElement?.dataset.action:null,hadLayout=!!controls.dataset.layout;controls.replaceChildren();controls.dataset.layout=bp.matches?'compacto':'largo';for(const [id,label,act] of [['adicionar','Adicionar sinal',()=>{n++;paint()}],['tema','Alternar tema',()=>{document.documentElement.dataset.theme=document.documentElement.dataset.theme==='noite'?'dia':'noite'}],['limpar','Limpar sinais',()=>{n=0;paint()}]]){const b=document.createElement('button');b.dataset.action=id;b.textContent=label;b.onclick=act;controls.append(b)}if(key&&variant!=='foco-perdido')controls.querySelector('[data-action="'+key+'"]').focus();else if(hadLayout&&variant==='foco-roubado')controls.querySelector('[data-action=adicionar]').focus()}
bp.addEventListener('change',render); render();</script></html>`

const hash=b=>createHash('sha256').update(b).digest('hex')
const makeHex=(d,i)=>'#'+d.slice(i,i+3).map(x=>x.toString(16).padStart(2,'0')).join('')
class Unmeasured extends Error{}
async function imageData(page,bytes){
  return page.evaluate(async b64=>{
    const blob=new Blob([Uint8Array.from(atob(b64),c=>c.charCodeAt(0))],{type:'image/png'})
    const image=await createImageBitmap(blob),canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height
    const context=canvas.getContext('2d',{willReadFrequently:true});context.drawImage(image,0,0);const bytes=context.getImageData(0,0,image.width,image.height).data
    image.close();return {w:canvas.width,h:canvas.height,d:Array.from(bytes)}
  },bytes.toString('base64'))
}
async function focus(page){return page.evaluate(()=>document.activeElement?.dataset.action||'sem-acao')}
async function count(page){return Number(await page.locator('#count').textContent())}
async function key(page,k){await page.keyboard.press(k)}
const samplePairs=[], journeys=[], external=[], pageErrors=[]
async function fresh(variant,width=900){
  const page=await browser.newPage({viewport:{width,height:600},deviceScaleFactor:1})
  await page.route('**/*',r=>{external.push(new URL(r.request().url()).protocol);return r.abort()})
  page.on('pageerror',e=>pageErrors.push(e.name));await page.setContent(html(variant));await page.evaluate(()=>document.fonts.ready)
  return page
}
async function pixels(variant,theme){
  const page=await fresh(variant)
  try{
    await key(page,'Tab');assert.equal(await focus(page),'adicionar')
    if(theme==='noite'){await key(page,'Tab');assert.equal(await focus(page),'tema');await key(page,'Enter');await key(page,'Shift+Tab')}
    assert.equal(await focus(page),'adicionar');assert.equal(await page.locator('html').getAttribute('data-theme'),theme==='noite'?'noite':null)
    const expect=theme==='dia'?{fg:'#1c1c1c',bg:'#f0f0f0'}:{fg:'#eeeeee',bg:'#141414'}
    let ref, points
    const states=[0,1,2,3,12];let prev=0
    for(const n of states){
      for(let i=prev;i<n;i++)await key(page,'Enter');prev=n;assert.equal(await count(page),n)
      const shot=await page.locator('#sample').screenshot({animations:'disabled'})
      const data=await imageData(page,shot)
      if(n===0){
        ref=data;points={fg:[],bg:[]}
        // Interiores sólidos da tinta e fundo reconhecidos no render sem efeito,
        // não pixels de antialiasing; a mesma geometria é observada com efeitos.
        for(let i=0;i<data.d.length;i+=4)for(const k of ['fg','bg'])if(makeHex(data.d,i)===expect[k]&&data.d[i+3]===255)points[k].push(i)
        if(points.fg.length<24||points.bg.length<24)throw new Unmeasured('sem pixels interiores suficientes para testemunha')
      }
      assert.equal(data.w,ref.w);assert.equal(data.h,ref.h)
      const seen={}
      for(const k of ['fg','bg']){
        const colors=new Set(points[k].map(i=>makeHex(data.d,i)))
        if(colors.size!==1)throw new Unmeasured('fixture uniforme deixou de ter cor uniforme nos pontos registrados')
        seen[k]=[...colors][0]
      }
      const id=`${variant}-${theme}-${n}`;await writeFile(join(out,id+'.png'),shot,{flag:'wx'})
      samplePairs.push({id,variant,theme,n,declared:expect,...seen,anchors:{fg:points.fg.length,bg:points.bg.length},sha256:hash(shot)})
    }
    // Exercita remoção e garante que repetição não destruiu o estado inicial.
    await key(page,'Tab');await key(page,'Tab');assert.equal(await focus(page),'limpar');await key(page,'Enter');assert.equal(await count(page),0)
    assert.equal(hash(await page.locator('#sample').screenshot({animations:'disabled'})),samplePairs.find(x=>x.id===`${variant}-${theme}-0`).sha256,'limpar não recuperou pixels')
  }finally{await page.close()}
}
async function journey(variant){
  const isolated=await fresh(variant,320)
  try{await key(isolated,'Tab');assert.equal(await focus(isolated),'adicionar');await key(isolated,'Enter');assert.equal(await count(isolated),1)}finally{await isolated.close()}
  const page=await fresh(variant)
  try{
    await key(page,'Tab');assert.equal(await focus(page),'adicionar');await key(page,'Enter');assert.equal(await count(page),1)
    const steps=[];let expected=1
    for(const [w,h,layout] of [[320,600,'compacto'],[900,600,'largo']]){
      await page.setViewportSize({width:w,height:h});await page.waitForFunction(v=>document.querySelector('#controls').dataset.layout===v,layout)
      const before=await focus(page),visibleFocus=await page.evaluate(()=>{const e=document.activeElement,b=e.getBoundingClientRect(),css=getComputedStyle(e);return e.matches(':focus-visible')&&css.outlineStyle!=='none'&&parseFloat(css.outlineWidth)>0&&b.x>=0&&b.y>=0&&b.right<=innerWidth&&b.bottom<=innerHeight});await key(page,'Enter');expected++;const after=await count(page)
      const png=await page.screenshot({animations:'disabled'});await writeFile(join(out,`${variant}-${layout}.png`),png,{flag:'wx'})
      steps.push({layout,before,visibleFocus,expected,after,sha256:hash(png),overflow:await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)})
    }
    const passes=steps.every(s=>s.before==='adicionar'&&s.visibleFocus&&s.expected===s.after&&!s.overflow)
    journeys.push({variant,staticStarts:{largo:'PASSOU',compacto:'PASSOU'},steps,state:passes?'PASSOU':'FALHOU'})
  }finally{await page.close()}
}

async function independent(variant){
  const page=await fresh(variant)
  try{
    for(let i=0;i<4;i++)await key(page,'Tab');assert.equal(await focus(page),'independente');await key(page,'Enter');assert.equal(await page.locator('#independent').textContent(),'1')
    await page.setViewportSize({width:320,height:600});await page.waitForFunction(()=>document.querySelector('#controls').dataset.layout==='compacto')
    const before=await focus(page);await key(page,'Enter');const independent=Number(await page.locator('#independent').textContent()),added=await count(page)
    const shot=await page.screenshot({animations:'disabled'});await writeFile(join(out,`${variant}-independente.png`),shot,{flag:'wx'})
    const expectedGood=variant==='limite'
    assert.deepEqual({before,independent,added},expectedGood?{before:'independente',independent:2,added:0}:{before:'adicionar',independent:1,added:1},'contraprova de roubo de foco deve desviar exatamente a ação concorrente')
    journeys.push({variant:variant+'-independente',before,independent,added,sha256:hash(shot),state:expectedGood?'PASSOU':'FALHOU'})
  }finally{await page.close()}
}

try{
  await mkdir(resolve(out)) // recusa diretório existente; não mistura evidências
  for(const variant of ['limite','sobreposto'])for(const theme of ['dia','noite'])await pixels(variant,theme)
  for(const variant of ['limite','foco-perdido'])await journey(variant)
  for(const variant of ['limite','foco-roubado'])await independent(variant)
  assert.deepEqual(external,[]);assert.deepEqual(pageErrors,[]);assert.equal(samplePairs.length,20);assert.equal(journeys.length,4)
  // Reusa calculador existente, sem criar outro limiar nem arredondar antes de decidir.
  const calc=spawnSync(python,['-I','-B','-c',`import json,sys,platform;sys.path.insert(0,sys.argv[1]);from ferramentas.qualidade.ui_audit import auditar_ui,contraste_wcag;rows=json.load(sys.stdin);r={"viewports":[{"nome":"largo","controles_declarados":["adicionar","tema","limpar","independente"],"controles_acionados":["adicionar","tema","limpar","independente"],"estados":["dia","noite","sinal"]}],"pares_contraste":[{"id":"dia","fg":"#1c1c1c","bg":"#f0f0f0"},{"id":"noite","fg":"#eeeeee","bg":"#141414"}],"not_proven":["composição e reflow"]};print(json.dumps({"python":platform.python_version(),"declarado":auditar_ui(r),"ratios":[contraste_wcag(x["fg"],x["bg"]) for x in rows]}))`,root],{input:JSON.stringify(samplePairs),encoding:'utf8'})
  if(calc.error)throw new Unmeasured('Python 3.11+ indisponível: '+calc.error.code)
  assert.equal(calc.status,0,calc.stderr);const {declarado,ratios,python:pyVersion}=JSON.parse(calc.stdout);assert.equal(declarado.veredito,'APROVADO');assert.equal(declarado.escopo.pixels,'NAO_MEDIDO');assert.equal(ratios.length,20)
  for(let i=0;i<samplePairs.length;i++){const row=samplePairs[i];row.contrast=ratios[i];row.state=row.contrast>=4.5?'PASSOU':'FALHOU';const expected=row.variant==='sobreposto'&&row.n>=2?'FALHOU':'PASSOU';assert.equal(row.state,expected,row.id)}
  assert.equal(journeys[0].state,'PASSOU');assert.equal(journeys[1].state,'FALHOU');assert.ok(journeys[1].steps.every(s=>s.before==='sem-acao'&&!s.visibleFocus&&s.after===1&&!s.overflow),'mutante precisa falhar pelo efeito exato, não por overflow')
  const report={schema:1,estado:'PASSOU',engine:browser.version(),node:process.version,python:pyVersion,script_sha256:hash(await readFile(fileURLToPath(import.meta.url))),scope:'fixture sintética; Chromium headless; DPR1; sem dispositivo físico',declarado,samplePairs,journeys,external,pageErrors}
  await writeFile(join(out,'resultado.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});console.log('PASSOU: 20 renders (admissível vs composto), 4 jornadas de reflow (perda e roubo de foco), contraprovas pelo efeito previsto.')
}catch(e){console.error(e instanceof Unmeasured?'NAO_MEDIDO: '+e.message:e.message);process.exitCode=e instanceof Unmeasured?2:1}
finally{await browser.close()}
