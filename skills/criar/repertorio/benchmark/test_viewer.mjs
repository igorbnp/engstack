import assert from 'node:assert/strict'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
import {writeFile} from 'node:fs/promises'
const {chromium}=await import(pathToFileURL(resolve(process.env.PLAYWRIGHT_DIR,'index.mjs')).href)
const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true})
try{
 const page=await browser.newPage({viewport:{width:1280,height:1000}})
 const outside=[],errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 await page.route('**/*',r=>r.request().url().startsWith('file://')?r.continue():(outside.push(r.request().url()),r.abort()))
 await page.goto(pathToFileURL(resolve(process.argv[2]||'pilot/r1','review.html')).href)
 await page.waitForFunction(()=>[...document.images].every(i=>i.complete&&i.naturalWidth===1024))
 assert.equal(await page.locator('img').count(),2)
 assert.equal(await page.getByRole('link',{name:'Abrir captura A em tamanho original'}).count(),1)
 assert.equal(await page.getByRole('link',{name:'Abrir captura B em tamanho original'}).count(),1)
 assert.equal(await page.getByLabel('usabilidade escolha').locator('option').count(),1)
 for(const name of ['criatividade','hierarquia','legibilidade','acabamento','usabilidade']){
   if(name!=='usabilidade')await page.getByLabel(name+' escolha').selectOption(name==='criatividade'?'BOTH_INADEQUATE':'TIE')
   await page.getByLabel(name+' evidência concreta ou limite').fill('Mecanismo sintético; sem avaliação estética humana.')
 }
 await page.getByRole('button',{name:'Gerar JSON de avaliação'}).click()
 const out=await page.locator('#out').textContent()
 assert.equal(JSON.parse(out).judgments[0].dimensions.usabilidade.choice,'NAO_MEDIDO')
 assert.deepEqual(outside,[]);assert.deepEqual(errors,[])
 await writeFile(process.argv[3]||'ui-test-review.json',out+'\n',{flag:'wx'})
 await page.screenshot({path:process.argv[4]||'viewer-fixture.png',fullPage:true})
 console.log('PASSOU: duas imagens abertas, formulário acionado, usabilidade não forçada, JSON gerado, nenhuma requisição externa observada pela página')
}finally{await browser.close()}
