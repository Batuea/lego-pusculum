const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const ejs=require('ejs');
const {routes,data,model}=require('../data');
const edition=data();
function render(view,lang,id,offline){
  const filename=path.join(__dirname,'../views',view+'.ejs');
  return ejs.render(fs.readFileSync(filename,'utf8'),model(edition,view,lang,id,offline),{filename});
}
// Adapted from upstream app, nav and facsimile tests.
test('navigation and assets in all local views',()=>{
  for(const lang of ['it','en'])for(const view in routes){
    for(const id of Object.keys(edition.witnesses)){
      const html=render(view,lang,id,true);
      assert.ok(html.includes('<html lang="'+lang+'">'));
      assert.doesNotMatch(html,/Infinito|WikiLeopardi|Starita|Giacomo/);
      for(const [,link] of html.matchAll(/(?:src|href)="([^"]+)"/g)){
        if(!/^(https:|#|data:)/.test(link))assert.ok(fs.existsSync(path.resolve('offline',link)),link);
      }
    }
  }
});
test('four tabs, 24 verses, one polygon per linked shape, language-independent text',()=>{
  for(const w of Object.values(edition.witnesses)){
    const it=render('facsimile','it',w.id,false), en=render('facsimile','en',w.id,false);
    assert.equal(it.match(/data-w="/g).length,4);
    assert.equal(it.match(/class="fverse /g).length,24);
    assert.equal(it.match(/<polygon /g).length,Object.values(w.pages).flatMap(p=>p.zones).length);
    assert.equal(it.replaceAll('aria-label="Verso ','aria-label="Verse ').match(/<article[^]*?<\/article>/)[0],en.match(/<article[^]*?<\/article>/)[0]);
  }
});
test('unknown source falls back to first registered source',()=>{
  assert.equal(model(edition,'facsimile','it','missing').sel.id,'bergamo');
});
test('Express language switch, routes and local redirect guard',{skip:!fs.existsSync('node_modules/supertest')},async()=>{
  const request=require('supertest')(require('../app'));
  for(const url of Object.values(routes))await request.get(url).expect(200);
  await request.get('/lang/en?next=//example.com').expect('Location','/').expect(302);
  await request.get('/lang/en?next=/leggo/2').expect('Location','/leggo/2').expect(302);
  await request.get('/confronto/12').expect(404);
});
