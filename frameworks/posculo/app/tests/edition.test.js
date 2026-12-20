const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ejs = require('ejs');
const { routes, data, model } = require('../data');
const edition = data();
function render(view, lang, id, offline) {
  const filename = path.join(__dirname, '../views', view + '.ejs');
  return ejs.render(fs.readFileSync(filename, 'utf8'), model(edition, view, lang, id, offline), {
    filename,
  });
}
// Adapted from upstream app, nav and facsimile tests.
test('navigation and assets in all local views', () => {
  for (const lang of ['it', 'en'])
    for (const view in routes) {
      for (const id of Object.keys(edition.witnesses)) {
        const html = render(view, lang, id, true);
        assert.ok(html.includes('<html lang="' + lang + '">'));
        assert.doesNotMatch(html, /Infinito|WikiLeopardi|Starita|Giacomo/);
        for (const [, link] of html.matchAll(/(?:src|href)="([^"]+)"/g)) {
          if (!/^(https:|#|data:)/.test(link))
            assert.ok(fs.existsSync(path.resolve('offline', link)), link);
        }
      }
    }
});
test('registered tabs, transcribed verses, one polygon per linked shape, language-independent text', () => {
  for (const w of Object.values(edition.witnesses)) {
    const it = render('facsimile', 'it', w.id, false),
      en = render('facsimile', 'en', w.id, false);
    assert.equal(it.match(/data-w="/g).length, Object.keys(edition.witnesses).length);
    assert.equal(it.match(/class="fverse /g).length, Object.keys(w.verses).length);
    assert.equal(
      (it.match(/<polygon /g) || []).length,
      Object.values(w.pages).flatMap((p) => p.zones).length,
    );
    assert.equal(
      it
        .replaceAll('aria-label="Verso ', 'aria-label="Verse ')
        .match(/<article[^]*?<\/article>/)[0],
      en.match(/<article[^]*?<\/article>/)[0],
    );
  }
});
test('unknown source falls back to first registered source', () => {
  assert.equal(
    model(edition, 'facsimile', 'it', 'missing').sel.id,
    Object.keys(edition.witnesses)[0],
  );
});
test(
  'Express language switch, routes and local redirect guard',
  { skip: !fs.existsSync('node_modules/supertest') },
  async () => {
    const request = require('supertest')(require('../app'));
    for (const url of Object.values(routes)) await request.get(url).expect(200);
    await request.get('/lang/en?next=//example.com').expect('Location', '/').expect(302);
    await request.get('/lang/en?next=/leggo/2').expect('Location', '/leggo/2').expect(302);
    await request.get('/confronto/' + (edition.book + 1)).expect(404);
  },
);

test('exported data script matches the build without a network request', () => {
  const vm = require('node:vm');
  const window = {};
  vm.runInNewContext(fs.readFileSync('public/data/edition.js', 'utf8'), { window });
  assert.deepEqual(JSON.parse(JSON.stringify(window.posculoEdition)), edition);
});

test('only Project lists a byte-exact download beside each witness in both languages', async () => {
  const request = require('supertest')(require('../app'));
  const { parseHTML } = await import('linkedom');
  const sources = Object.values(edition.witnesses);
  for (const lang of ['it', 'en']) {
    for (const view of Object.keys(routes)) {
      if (view === 'progetto') continue;
      for (const source of sources) {
        assert.doesNotMatch(render(view, lang, source.id, true), /tei-download|data-xml=|<a [^>]*download=/);
      }
    }
    const { document } = parseHTML(render('progetto', lang, sources[0].id, true));
    assert.equal(document.querySelectorAll('a[download]').length, sources.length);
    for (const source of sources) {
      const link = document.querySelector('a[download][data-witness="' + source.id + '"]');
      const citation = link.closest('.project-source').querySelector('a:not([download])');
      assert.equal(citation.textContent, source.label);
      assert.equal(citation.getAttribute('href'), lang + '-facsimile-' + source.id + '.html');
      assert.ok(link.getAttribute('aria-label').includes(source.label));
      assert.match(link.getAttribute('aria-label'), lang === 'it' ? /^Scarica/ : /^Download/);
      const original = fs.readFileSync(path.resolve('../../sources', source.tei));
      assert.deepEqual(Buffer.from(link.dataset.xml, 'base64'), original);
      assert.deepEqual(fs.readFileSync(path.resolve('offline', link.getAttribute('href'))), original);
    }
  }

  const project = await request.get(routes.progetto).expect(200);
  const { document } = parseHTML(project.text);
  for (const source of sources) {
    const link = document.querySelector('a[download][data-witness="' + source.id + '"]');
    assert.equal(link.getAttribute('href'), '/' + source.tei);
    const original = fs.readFileSync(path.resolve('../../sources', source.tei));
    const response = await request
      .get('/' + source.tei)
      .buffer(true)
      .parse((res, done) => {
        const chunks = [];
        res.on('data', (chunk) => chunks.push(chunk));
        res.on('end', () => done(null, Buffer.concat(chunks)));
      })
      .expect(200);
    assert.deepEqual(response.body, original);
  }
});

test('a different book and partial witness use their own labels and counts', () => {
  const first = Object.values(edition.witnesses)[0];
  const sample = {
    ...first,
    id: 'sample',
    category: 'other',
    verses: { 31: { n: 31, tokens: [], notes: [] } },
  };
  const fixture = { ...edition, book: 3, label: 'III', coverage: '31', witnesses: { sample } };
  const locals = model(fixture, 'leggo', 'en', 'sample', true);
  const filename = path.join(__dirname, '../views/leggo.ejs');
  const html = ejs.render(fs.readFileSync(filename, 'utf8'), locals, { filename });
  assert.match(html, /III, 31/);
  assert.doesNotMatch(locals.method, /24 verses of Book II/);
  assert.equal(html.match(/data-w="/g).length, 1);
  assert.match(html, /id="v31"/);
  assert.match(html, /en-facsimile-sample.html/);
});
