// Optional smoke test after npm run dev. Does not send texts to external services.
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const browser=await chromium.launch();
try {
  for(const [width,colorScheme] of [[390,'light'],[390,'dark'],[1280,'light'],[1280,'dark']]){
    const p=await browser.newPage({viewport:{width,height:850},colorScheme});
    const errors=[];
    p.on('pageerror',err=>errors.push(err.message));
    p.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
    p.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text())});
    await p.goto('http://127.0.0.1:8000/confronto/2');
    assert.equal(await p.locator('svg .sel').count(),3);
    await p.locator('#v22 .place').click();
    assert.equal(await p.locator('.popover-body li').count(),2);
    await p.locator('.popover-body li:last-child .rtext').click();
    await p.locator('[data-page="10v"] .sel').waitFor();
    assert.equal(await p.locator('#v22 .on').innerText(),'commentans');
    await p.locator('#v22 .on').click();
    await p.locator('.popover-body [data-source-id="bergamo"]').click();
    await p.locator('[data-page="10r"] .sel').waitFor();
    assert.equal(await p.locator('#v22 .on').innerText(),'commentus');
    await p.locator('#v18 .vn').click();
    await p.locator('[data-w="berlin"]').click();
    await p.locator('[data-page="10v"] .sel').waitFor();
    await p.locator('#zoom').press('End');
    const ratio=await p.locator('[data-page="10v"]').evaluate(e=>e.querySelector('svg').getBoundingClientRect().width/e.querySelector('img').getBoundingClientRect().width);
    assert.ok(Math.abs(ratio-1)<0.001);
    await p.locator('#reset').click();
    await p.locator('#v10 .vn').click();
    await p.locator('[data-w="bergantini_1740"]').click();
    assert.equal(await p.locator('svg .sel').count(),2);
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.screenshot({path:'offline/check-'+width+'-'+colorScheme+'.png'});
    await p.locator('#place-b2-v022-c02 .where').click();
    await p.locator('#v22 .on').waitFor();
    assert.deepEqual(errors,[]);
    await p.close();
  }
} finally { await browser.close() }
