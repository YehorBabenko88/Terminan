const { chromium } = require('@playwright/test');
const { spawn } = require('node:child_process');
const assert = require('node:assert/strict');
(async () => {
  const child = spawn('python', ['dist/terminan.pyz'], {stdio:'inherit'});
  let browser;
  try {
    let ready=false;
    for(let i=0;i<50;i++){
      try { if((await fetch('http://127.0.0.1:8765/api/status')).ok){ready=true;break;} }catch{}
      await new Promise(r=>setTimeout(r,100));
    }
    assert.ok(ready,'packaged server must start');
    browser=await chromium.launch();
    const page=await browser.newPage();
    const errors=[];
    page.on('pageerror', e=>errors.push(e.message));
    await page.goto('http://127.0.0.1:8765/');
    await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('V1_LEGACY_DISPLAY_NOT_ATTESTED') && document.querySelector('#research-state').dataset.state==='UNAVAILABLE');
    assert.equal(await page.locator('#research-state').getAttribute('data-state'),'UNAVAILABLE');
    assert.equal(await page.locator('#graph-state').getAttribute('data-state'),'UNAVAILABLE');
    await page.waitForFunction(()=>document.querySelector('#graph-state').dataset.adapter==='LOADED');
    const asset=await page.request.get('http://127.0.0.1:8765/assets/graph_view.mjs');
    assert.equal(asset.status(),200);
    assert.match(asset.headers()['content-type'],/^text\/javascript/);
    assert.equal(asset.headers()['x-content-type-options'],'nosniff');
    assert.equal((await page.request.get('http://127.0.0.1:8765/assets/unknown.mjs')).status(),404);
    assert.match(await page.locator('#graph-state').innerText(),/UNAVAILABLE/);
    assert.match(await page.locator('#graph-authority').innerText(),/Только чтение/);
    assert.equal(await page.locator('#graph-state canvas').count(),0);
    assert.match(await page.locator('#status').innerText(),/V1_LEGACY_DISPLAY_NOT_ATTESTED/);
    const r=await page.request.get('http://127.0.0.1:8765/api/research?symbol=BTCUSDT');
    assert.equal(r.status(),503);
    await page.goto('http://127.0.0.1:8765/monitor');
    await page.waitForFunction(()=>document.querySelector('#error').textContent.includes('Мониторинг недоступен'));
    assert.equal(await page.locator('#online').innerText(),'—');
    assert.equal(await page.locator('#source').innerText(),'UNAVAILABLE');
    assert.deepEqual(errors,[]);
    console.log('Packaged browser smoke: PASS (unbound sources only)');
  }finally{if(browser)await browser.close();child.kill();}
})().catch(e=>{console.error(e);process.exitCode=1;});
