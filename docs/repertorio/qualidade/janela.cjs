// Offline synthetic UI. Supply playwright-core locally and a compatible browser.
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const spec = process.env.PLAYWRIGHT_CORE || 'playwright-core';
const { chromium } = require(spec);
const browserPath = process.env.CHROMIUM;
const digest = b => crypto.createHash('sha256').update(b).digest('hex');
const source = digest(fs.readFileSync(__filename));
async function main() {
  const browser = await chromium.launch({
    ...(browserPath ? {executablePath: browserPath} : {}), headless: true
  });
  try {
    const rows = {};
    for (const covered of [false, true]) {
      const ctx = await browser.newContext({viewport: {width: 420,height: 150}, offline: true});
      const page = await ctx.newPage();
      await page.setContent(`<!doctype html><html lang=pt-BR><meta charset=utf-8><title>Contador</title>
        <style>body{font:16px sans-serif;padding:20px;color:#19252b}button{font:inherit;padding:6px 12px}
        .cover{position:fixed;inset:0;background:transparent}output{margin-left:10px}</style>
        <button onclick="document.querySelector('output').value=Number(document.querySelector('output').value)+1">Registrar</button>
        <output aria-label="Registros">0</output>${covered ? '<div class=cover aria-hidden=true></div>' : ''}</html>`);
      const b = page.getByRole('button', {name:'Registrar',exact:true});
      const value = () => page.locator('output').textContent();
      const pixels = await page.screenshot();
      if (process.env.CAPTURE_DIR) fs.writeFileSync(path.join(process.env.CAPTURE_DIR, (covered?'covered':'baseline')+'.png'),pixels,{flag:'wx'});
      const count = await b.count();
      await b.dispatchEvent('click');   // Deliberately weak control.
      const synthetic = await value();
      await page.keyboard.press('Tab'); assert.equal(await b.evaluate(e=>e===document.activeElement),true);
      await page.keyboard.press('Enter'); const keyboard = await value();
      let pointer='clicked';
      try { await b.click({timeout:1500}); }
      catch(e) {
        // Generic infrastructure/browser timeout must never count as detection.
        if (e.name !== 'TimeoutError' || !String(e.message).includes('intercepts pointer events')) throw e;
        pointer='intercepted';
      }
      const afterPointer = await value();
      assert.equal(count,1); assert.equal(synthetic,'1'); assert.equal(keyboard,'2');
      assert.equal(pointer,covered?'intercepted':'clicked');
      assert.equal(afterPointer,covered?'2':'3');
      rows[covered?'transparent_overlay':'correct']={
        screenshot_sha256:digest(pixels),controls:count,after_event:synthetic,after_tab_enter:keyboard,
        pointer_result:pointer,after_pointer:afterPointer};
      await ctx.close();
    }
    assert.equal(rows.correct.screenshot_sha256,rows.transparent_overlay.screenshot_sha256);
    console.log(JSON.stringify({scope:'single headless Chromium, offline fixture; pointer and keyboard, not physical device',
      playwright_core:require(require.resolve(spec+'/package.json')).version,chromium:browser.version(),
      source_sha256:source,results:rows},null,2));
  } finally {await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1});
