const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const {pathToFileURL}=require('node:url'),path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const root=__dirname;
const cases=[['cobre','T1'],['ardosia','T1'],['ambar','T2'],['azeviche','T2'],['jade','T3'],['onix','T3']];
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM||'/usr/bin/chromium',args:['--disable-background-networking','--disable-dev-shm-usage']});const results=[];
try{for (const [name,task] of cases){for(const [w,h] of [[1280,800],[390,844]]){const ctx=await b.newContext({viewport:{width:w,height:h},offline:true,deviceScaleFactor:1,reducedMotion:'reduce'});const p=await ctx.newPage();p.setDefaultTimeout(3500);let errors=[],requests=[];p.on('pageerror',e=>errors.push(String(e)));await ctx.route(/^https?:/,r=>{requests.push(r.request().url());r.abort()});
let observations=[];try{await p.goto(pathToFileURL(path.join(root,name,'index.html')).href);let body=p.locator('body');
if(task==='T1'){
  const title=p.getByRole('heading',{name:'Fragmento de cerâmica azul',exact:true});const a=p.getByRole('button',{name:/Detalhes da peça/});
  assert(await title.isVisible());assert.match(await body.innerText(),/1880.{1,3}1900/);assert.match(await body.innerText(),/12\s*[×x]\s*8\s*cm/);
  await a.click();assert(await title.isVisible());for(const item of [/Fragmentado/i,/Doação fictícia de 1984/i,/Sala 2/i])assert.match(await body.innerText(),item);assert.equal(await p.getByRole('button',{name:/Fechar detalhes/}).getAttribute('aria-expanded'),'true');
  await p.getByRole('button',{name:/Fechar detalhes/}).click();assert(await title.isVisible());assert.equal(await a.getAttribute('aria-expanded'),'false');assert(await a.evaluate(e=>e===document.activeElement));
  observations=['Título, data e dimensão presentes','Abrir mostra estado/aquisição/exposição sem remover título','Fechar recolhe detalhes e restaura foco'];
}else if(task==='T2'){
  const badges=p.locator(name==='ambar'?'.row .badge':'tbody tr .badge');const clean=async()=> (await badges.allInnerTexts()).map(x=>x.replace(/\s+/g,' ').trim());const before=await clean();assert.equal(before.length,4);assert.match(before[1],/bloqueado/i);assert.match(before[3],/aguardando/i);
  const job=p.getByRole('button',{name:name==='ambar'?/#103 /:/Selecionar 103,/});const open=async()=>{await job.click();if(name==='ambar')await p.getByRole('button',{name:'Resolver bloqueio'}).click()};
  await open();let check=p.getByRole('checkbox',{name:'Papel reposto'}),go=p.getByRole('button',{name:'Reenfileirar'});assert(await go.isDisabled());await check.check();await p.getByRole('button',{name:'Cancelar'}).click();assert.deepEqual(await clean(),before);
  await open();await check.check();await go.click();await p.waitForFunction((sel)=>Array.from(document.querySelectorAll(sel))[1]?.textContent?.toLowerCase().includes('aguardando'),name==='ambar'?'.row .badge':'tbody tr .badge');let after=await clean();assert.match(after[1],/aguardando/i);for(const i of [0,2,3])assert.equal(after[i],before[i]);
  observations=['103 bloqueado; 105 aguardando','Ação desabilitada sem papel reposto','Cancelar mantém quatro estados','Reenfileirar muda 103 e preserva os três demais'];
}else{
  let status=p.locator(name==='jade'?'#loc':'#description'),s=async()=>await status.innerText();const check=async(r,c,n)=>{let st=await s();assert.match(st,new RegExp(`linha ${r}, coluna ${c}\\.`, 'i'));assert.match(st,new RegExp(`${n} de 2`, 'i'))};
  await check(3,2,0);let board=p.locator(name==='jade'?'#board':'.board');await board.click();await p.keyboard.press('ArrowUp');await check(3,2,0);await p.keyboard.press('ArrowRight');await check(3,3,1);assert.equal(await p.locator('use[href="#rock"]').count(),2);assert.equal(await p.locator('use[href="#battery"]').count(),1);
  if(w===390){await p.reload();await p.getByRole('button',{name:name==='jade'?'Leste':'Para a direita',exact:true}).click();await check(3,3,1)}
  observations=['Jogador (3,2), 0/2','Norte bloqueado pela pedra','Direita → (3,3), 1/2, duas pedras e uma bateria restante','Entrada móvel por botão exercitada quando estreito'];
}
assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);results.push({name,task,viewport:[w,h],state:'PASSOU',observations,errors,requests});
}catch(e){results.push({name,task,viewport:[w,h],state:'FALHOU',observations,error:String(e)});console.error(name,w,e.message)}finally{await ctx.close()}}}
}finally{await b.close()}fs.writeFileSync(path.join(root,'prova-comum.json'),JSON.stringify({scope:'EXPLORATORY_BROWSER_EFFECT',browser:b.version(),results},null,2));console.log(results.map(x=>[x.name,x.viewport[0],x.state]));if(results.some(x=>x.state!=='PASSOU'))process.exitCode=1;
})().catch(e=>{console.error(e);process.exit(1)});
