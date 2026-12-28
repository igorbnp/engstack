// Optional capture tool; requires an already available Playwright installation.
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const {chromium}=await import(pathToFileURL(resolve(process.env.PLAYWRIGHT_DIR,'index.mjs')).href)
const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true})
try{
 const page=await browser.newPage({viewport:{width:1024,height:768},deviceScaleFactor:1})
 const outside=[]
 await page.route('**/*',r=>r.request().url().startsWith('file://')?r.continue():(outside.push(r.request().url()),r.abort()))
 for(const n of ['split','bands']){
  await page.goto(pathToFileURL(resolve('specimens',n+'.html')).href)
  await page.evaluate(()=>document.fonts.ready)
  await page.screenshot({path:'assets/'+n+'.png'})
 }
 if(outside.length)throw Error('external resource')
 console.log('2 synthetic mockups captured; no external page requests. No user task measured.')
}finally{await browser.close()}
