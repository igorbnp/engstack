import {createServer} from 'node:http'
import {once} from 'node:events'
import {readFile,readdir,writeFile} from 'node:fs/promises'
import {dirname,join} from 'node:path'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'
const {chromium}=await import(process.env.PLAYWRIGHT_PATH||'playwright-core')
const root=dirname(dirname(fileURLToPath(import.meta.url)))
const names=(await readdir(join(root,'prototipos'))).filter(x=>x.endsWith('.html')).sort()
const expected=['01-inscricao-etapas.html','02-inscricao-ficha.html','03-campo-curvas.html','04-campo-matriz.html','05-margem-leitura.html','06-margem-estudo.html']
assert.deepEqual(names,expected,'Inventário dos seis protótipos divergiu; não iniciar uma prova vazia')
const sources=new Map(await Promise.all(names.map(async n=>[n,await readFile(join(root,'prototipos',n),'utf8')])))
const mutation='<script>window.addEventListener("click",e=>{if(e.target.closest("#confirm,#consult,#save")){e.preventDefault();e.stopImmediatePropagation()}},true)</script>'
const server=createServer((req,res)=>{
 const url=new URL(req.url,'http://127.0.0.1'),file=url.pathname.slice(1),source=sources.get(file)
 if(!source){res.writeHead(404).end();return}
 res.writeHead(200,{'content-type':'text/html; charset=utf-8','cache-control':'no-store'})
 res.end(url.searchParams.has('mutant')?source.replace('<script>',mutation+'<script>'):source)
})
server.listen(0,'127.0.0.1');await once(server,'listening')
const origin='http://127.0.0.1:'+server.address().port
let browser
const report={engine:null,visual:[],journeys:[],mutants:[],notes:['HTML/CSS/SVG/JS originais e embutidos; sem requisição externa.','Zoom equivalente: viewport CSS 250×541 com deviceScaleFactor 1.5 (reflow equivalente a 150% no quadro 375×812; não controle de chrome físico).','Mouse: selectOption em controles nativos, cliques reais; teclado: Tab/Enter/Arrow/Space e texto real.' ]}
const visible=(p,id)=>p.locator(id).isVisible()
const focusIs=async(p,id)=>assert.equal(await p.evaluate(id=>document.activeElement?.matches(id),id),true,'Foco não chegou a '+id)
const effect=(ok,id)=>assert.ok(ok,'EFEITO:'+id)
async function press(p,key){await p.keyboard.press(key)}
async function activate(p,selector){await focusIs(p,selector);await press(p,'Enter')}
async function noOverflow(p){
 const d=await p.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,body:document.body.scrollWidth}))
 assert.ok(d.scroll<=d.width+1&&d.body<=d.width+1,'overflow horizontal '+JSON.stringify(d))
 return d
}
async function service(p,keyboard,guided,capture){
 if(keyboard){
   await press(p,'Tab');await focusIs(p,'.skip')
   await press(p,'Tab');await focusIs(p,'input[name=slot]')
   await press(p,'ArrowDown')
   await press(p,'Tab')
   if(guided){await activate(p,'[data-next]');await press(p,'Tab');}
   await focusIs(p,'#alias');await p.keyboard.type('Pessoa Teste')
   await press(p,'Tab')
   if(guided){await focusIs(p,'[data-back]');await press(p,'Tab');await activate(p,'[data-next]');await press(p,'Tab');await focusIs(p,'[data-back]');await press(p,'Tab')}
   await activate(p,'#confirm')
 }else{
   if(guided){
     await p.locator('[data-step="1"] [data-next]').click()
     assert.ok(await visible(p,'[data-step="1"]'),'etapa inválida avançou')
   }
   await p.locator('input[name=slot]').nth(1).check()
   if(guided)await p.locator('[data-step="1"] [data-next]').click()
   await p.fill('#alias','   ')
   if(guided){
     await p.locator('[data-step="2"] [data-next]').click()
     assert.ok(await visible(p,'[data-step="2"]'),'nome vazio avançou')
     assert.match(await p.locator('#alias').evaluate(e=>e.validationMessage),/nome fictício/)
   }else{
     await p.locator('#confirm').click()
     // O mutante bloqueia confirmar antes da validação; detectado pelo efeito final.
     if(await p.locator('#alias').evaluate(e=>e.validationMessage))assert.match(await p.locator('#alias').evaluate(e=>e.validationMessage),/nome fictício/)
   }
   await p.fill('#alias','Pessoa Teste')
   if(guided){
     await p.locator('[data-step="2"] [data-back]').click()
     assert.ok(await p.locator('input[name=slot]').nth(1).isChecked())
     await p.locator('[data-step="1"] [data-next]').click()
     assert.equal(await p.locator('#alias').inputValue(),'Pessoa Teste')
     await p.locator('[data-step="2"] [data-next]').click()
     await p.locator('[data-step="3"] [data-back]').click()
     assert.equal(await p.locator('#alias').inputValue(),'Pessoa Teste')
     await p.locator('[data-step="2"] [data-next]').click()
   }
   await p.locator('#confirm').click()
 }
 effect(await visible(p,'#receipt'),'confirmar inscrição')
 assert.match(await p.textContent('#receipt'),/Pessoa Teste/)
 assert.match(await p.textContent('#receipt'),/14h–16h/)
 await focusIs(p,'#done')
 if(capture)await capture('#receipt')
 if(keyboard){await press(p,'Tab');await activate(p,'#edit')}else await p.locator('#edit').click()
 assert.ok(await p.locator('input[name=slot]').nth(1).isChecked())
 assert.equal(await p.locator('#alias').inputValue(),'Pessoa Teste')
 if(keyboard){
   await focusIs(p,'input[name=slot]');await press(p,'Tab')
   if(guided){await activate(p,'[data-step="1"] [data-next]');await press(p,'Tab')}
   await focusIs(p,'#alias');await press(p,'Tab')
   if(guided){await focusIs(p,'[data-step="2"] [data-back]');await press(p,'Tab');await activate(p,'[data-step="2"] [data-next]');await press(p,'Tab');await focusIs(p,'[data-step="3"] [data-back]');await press(p,'Tab')}
   await activate(p,'#confirm')
 }else{
   if(guided){await p.locator('[data-step="1"] [data-next]').click();await p.locator('[data-step="2"] [data-next]').click()}
   await p.locator('#confirm').click()
 }
 effect(await visible(p,'#receipt'),'confirmar após retorno')
 if(keyboard){await focusIs(p,'#done');await press(p,'Tab');await focusIs(p,'#edit');await press(p,'Tab');await activate(p,'#restart')}else await p.locator('#restart').click()
 assert.equal(await p.locator('input[name=slot]:checked').count(),0)
 assert.equal(await p.locator('#alias').inputValue(),'')
}
async function data(p,keyboard,curves,capture){
 if(keyboard){
  await press(p,'Tab');await focusIs(p,'.skip')
  await press(p,'Tab')
  if(curves){await focusIs(p,'summary');await press(p,'Enter');assert.equal(await p.locator('details').getAttribute('open'),'');await press(p,'Tab')}
  await focusIs(p,'#station');await press(p,'End')
  await press(p,'Tab');await focusIs(p,'#time');await press(p,'End');await press(p,'ArrowUp')
  await press(p,'Tab');await activate(p,'#consult')
 }else{
  if(curves){await p.locator('summary').click();assert.ok(await visible(p,'details table'));await p.locator('summary').click();assert.ok(!(await visible(p,'details table')))}
  await p.selectOption('#station','Sul')
  await p.selectOption('#time','4')
  await p.locator('#consult').click()
 }
 effect((await p.textContent('#value'))==='Sem leitura','consultar dado ausente')
 assert.match(await p.textContent('#meaning'),/não equivale a zero/)
 if(capture)await capture('#output')
 if(keyboard){await press(p,'Tab');await activate(p,'#reset-query')}else await p.locator('#reset-query').click()
 assert.equal(await p.textContent('#value'),'24,6 °C')
 assert.match(await p.textContent('#meaning'),/acima/)
 assert.equal(await p.locator('#station').inputValue(),'Norte')
 assert.equal(await p.locator('#time').inputValue(),'3')
}
async function editorial(p,keyboard,capture){
 if(keyboard){
  await press(p,'Tab');await focusIs(p,'.skip')
  await press(p,'Tab');await focusIs(p,'a[href="#parte1"]')
  await press(p,'Tab');await focusIs(p,'a[href="#parte2"]')
  await press(p,'Tab');await activate(p,'#mark')
  await focusIs(p,'#note');await p.keyboard.type('Observação fictícia.')
  await press(p,'Tab');await activate(p,'#save')
 }else{
  await p.locator('#mark').click();await p.fill('#note','Rascunho cancelado');await p.locator('#cancel').click()
  assert.ok(!(await visible(p,'#note-form'))&&!(await visible(p,'#note-saved')))
  await focusIs(p,'#mark')
  await p.locator('#mark').click();await p.fill('#note','Observação fictícia.');await p.locator('#save').click()
 }
 effect(await visible(p,'#note-saved'),'guardar nota')
 assert.match(await p.textContent('#note-result'),/Observação fictícia/)
 assert.ok(await p.locator('#trecho').evaluate(e=>e.classList.contains('saved')))
 if(capture)await capture('#notebook')
 if(keyboard)await activate(p,'#source')
 else await p.locator('#source').click()
 await focusIs(p,'#trecho')
 assert.ok(await p.locator('#trecho').evaluate(e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight}))
 if(keyboard){await press(p,'Tab');await focusIs(p,'#mark');await press(p,'Tab');await focusIs(p,'#source');await press(p,'Tab');await activate(p,'#remove')}
 else await p.locator('#remove').click()
 assert.ok(!(await visible(p,'#note-saved')))
 assert.ok(!(await p.locator('#trecho').evaluate(e=>e.classList.contains('saved'))))
 await focusIs(p,'#mark')
 if(!keyboard){
  await p.locator('a[href="#parte2"]').click()
  assert.equal(await p.evaluate(()=>location.hash),'#parte2')
  await p.locator('a[href="#parte1"]').click()
  assert.equal(await p.evaluate(()=>location.hash),'#parte1')
 }
}
async function task(p,name,keyboard,capture){if(name.startsWith('01')||name.startsWith('02'))return service(p,keyboard,name.startsWith('01'),capture);if(name.startsWith('03')||name.startsWith('04'))return data(p,keyboard,name.startsWith('03'),capture);return editorial(p,keyboard,capture)}
async function runPage(name,viewport,dpr,keyboard,kind,mutant=false){
 const context=await browser.newContext({viewport,deviceScaleFactor:dpr,colorScheme:'light'})
 const p=await context.newPage();p.setDefaultTimeout(3500);const outside=[],errors=[]
 p.on('pageerror',e=>errors.push(e.message));await p.route('**/*',r=>{
  const url=r.request().url();if(url.startsWith(origin+'/'))return r.continue();
  outside.push(url);return r.abort()
 })
 try{
  await p.goto(origin+'/'+name+(mutant?'?mutant=1':''));await p.waitForFunction(()=>document.readyState==='complete')
  const dimensions=await noOverflow(p)
  if(kind==='desktop'||kind==='mobile'){
    const capture=name.replace('.html','')+'-'+kind+'.png'
    await p.screenshot({path:join(root,'capturas',capture),animations:'disabled'})
    report.visual.push({file:capture,width:viewport.width,height:viewport.height,dimensions})
  }
  await context.setOffline(true)
  if(mutant){
    let caught=''
    try{await task(p,name,false)}catch(e){caught=String(e)}
    assert.match(caught,/EFEITO:/,'Mutante não provocou falha semântica no controle esperado')
    report.mutants.push({name,failedAsExpected:true,reason:caught})
  }else{
    const capture=kind==='mobile'?async selector=>{
      await p.locator(selector).scrollIntoViewIfNeeded()
      const file=name.replace('.html','')+'-resultado-mobile.png'
      await p.screenshot({path:join(root,'capturas',file),animations:'disabled'})
      report.visual.push({file,width:viewport.width,height:viewport.height,stage:'resultado observável',dimensions:await noOverflow(p)})
    }:undefined
    await task(p,name,keyboard,capture)
    await noOverflow(p)
    report.journeys.push({name,kind,keyboard,offline:true,result:'PASSOU'})
  }
  assert.deepEqual(outside,[]);assert.deepEqual(errors,[])
 }finally{await context.close()}
}
try{
 browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true})
 report.engine=browser.version()
 for(const name of names){
  console.log('Testando',name)
  await runPage(name,{width:1440,height:900},1,true,'desktop')
  await runPage(name,{width:375,height:812},1,false,'mobile')
  await runPage(name,{width:250,height:541},1.5,false,'zoom150')
  await runPage(name,{width:375,height:812},1,false,'mutant',true)
 }
 assert.deepEqual(report.journeys.map(x=>x.name+'/'+x.kind).sort(),expected.flatMap(n=>['desktop','mobile','zoom150'].map(k=>n+'/'+k)).sort(),'Matriz de jornadas incompleta ou duplicada')
 assert.ok(report.journeys.every(x=>x.result==='PASSOU'&&x.offline===true),'Jornada sem efeito comprovado')
 assert.deepEqual(report.mutants.map(x=>x.name).sort(),expected,'Matriz de mutantes incompleta')
 assert.ok(report.mutants.every(x=>x.failedAsExpected),'Mutante não detectado')
 assert.deepEqual(report.visual.map(x=>x.file).sort(),expected.flatMap(n=>['desktop','mobile','resultado-mobile'].map(k=>n.replace('.html','')+'-'+k+'.png')).sort(),'Matriz de capturas incompleta ou duplicada')
 console.log(JSON.stringify({engine:report.engine,captures:report.visual.length,journeys:report.journeys.length,mutants:report.mutants.length},null,2))
} catch(e){report.error=String(e?.stack||e);console.error(e);process.exitCode=1}
finally{await writeFile(join(root,'provas','resultado.json'),JSON.stringify(report,null,2)+'\n');await browser?.close();server.close()}
