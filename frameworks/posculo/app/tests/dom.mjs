// Exercise interaction without a browser. DOM_MODULE can override linkedom.
import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import ejs from 'ejs';
import data from '../data.js';
const { parseHTML } = await import(process.env.DOM_MODULE || 'linkedom');
const edition = data.data();
function render(id, hash = '', width = 1100) {
  const filename = 'app/views/facsimile.ejs';
  const markup = ejs.render(
    fs.readFileSync(filename, 'utf8'),
    data.model(edition, 'facsimile', 'it', id),
    { filename },
  );
  const { document, window } = parseHTML(markup);
  window.posculoEdition = edition;
  const $ = (s) => document.querySelector(s);
  for (const el of document.querySelectorAll('input')) el.checked = el.hasAttribute('checked');
  const select = $('#folio');
  Object.defineProperty(select, 'value', { writable: true, value: '' });
  window.Element.prototype.scrollIntoView = function () {};
  const location = {
    hash,
    assign(url) {
      this.destination = url;
    },
  };
  vm.runInNewContext(fs.readFileSync('public/js/facsimile.js', 'utf8'), {
    document,
    window,
    location,
    URLSearchParams,
    innerWidth: width,
    innerHeight: 900,
    CSS: { escape: (s) => s },
    history: {
      replaceState(a, b, h) {
        location.hash = h;
      },
    },
  });
  return { $, document, window, location };
}
for (const source of Object.values(edition.witnesses)) {
  const { $, document } = render(source.id, '#v=absent');
  assert.equal(document.querySelectorAll('.fverse').length, Object.keys(source.verses).length);
  assert.equal($('a[download]'), null);
  assert.ok($('.fverse.sel'));
}

// This navigation fixture refers to the four original witnesses in Book II.
const sample = ['bergamo', 'berlin', 'ellissen_1857', 'bergantini_1740'];
if (
  edition.book === 2 &&
  sample.every((id) => edition.witnesses[id]?.verses[22]) &&
  Object.keys(edition.witnesses).length === sample.length
)
  for (const width of [390, 1100]) {
    const { $, document, window, location } = render('bergamo', '', width);
    assert.equal(document.querySelectorAll('svg .sel').length, 3);
    assert.equal($('#v22 .token').classList.contains('place'), false);
    assert.equal(location.hash, '#v=1');
    for (const key of ['uv', 'amp']) assert.ok($('[data-ignore="' + key + '"]').checked);
    for (const key of ['punct', 'case', 'abbr'])
      assert.equal($('[data-cat="' + key + '"]').checked, false);
    assert.equal($('#v1 .ex').textContent, 'n');
    assert.equal($('#v18 .place .ex'), null);
    assert.equal($('.show-expansions'), null);
    const abbr = $('[data-cat="abbr"]');
    abbr.checked = true;
    abbr.onchange();
    assert.ok($('.show-expansions'));
    assert.ok($('#v18 .place .ex'));
    abbr.checked = false;
    abbr.onchange();
    assert.equal($('#v18 .place .ex'), null);
    const word = $('#v22 .place');
    assert.equal(word.textContent, 'commentus');
    word.click();
    assert.equal($('#popover').hidden, false);
    assert.equal(document.querySelectorAll('.popover-body li').length, 2);
    assert.ok(!$('.popover-body').textContent.includes('fidei'));
    $('#tabs button:last-child').click();
    assert.match($('.popover-body').textContent, /commentus/);
    $('#tabs button:first-child').click();
    $('.popover-body li:last-child .rtext').click();
    assert.equal(location.destination, '/confronto/2?w=berlin#v=22&locus=b2-v022-c02');
    const landed = render('berlin', '#' + location.destination.split('#')[1], width);
    assert.equal(landed.$('#v22 .on').textContent, 'commentans');
    assert.ok(landed.$('[data-page="10v"] .sel'));
    assert.equal(landed.$('#popover').hidden, true);
    $('.popover-body [data-source-id="ellissen_1857"]').click();
    assert.match(location.destination, /w=ellissen_1857#v=22&locus=b2-v022-c02/);
    $('#place-b2-v022-c02 [data-source-id="bergantini_1740"]').click();
    assert.match(location.destination, /w=bergantini_1740#v=22&locus=b2-v022-c02/);
    $('#place-b2-v022-c02 [data-source-id="bergamo"]').click();
    assert.equal($('#v22 .on').textContent, 'commentus');
    document.dispatchEvent(Object.assign(new window.Event('keydown'), { key: 'Escape' }));
    assert.equal($('#popover').hidden, true);
    $('#v1 .token').click();
    assert.match($('.popover-body').textContent, /greatest/);
    $('#place-b2-v022-c02 .where').click();
    assert.ok(word.classList.contains('on'));
    $('[data-group="printed_editions"]').click();
    assert.equal($('#place-b2-v022-c02'), null);
    $('[data-group="all"]').click();
    $('#v18 .vn').click();
    assert.match(location.hash, /v=18/);
    const berlin = render('berlin', location.hash, width);
    assert.ok(berlin.$('[data-page="10v"] .sel'));
    berlin
      .$('svg [data-v="10"]')
      .dispatchEvent(new berlin.window.Event('click', { bubbles: true }));
    assert.ok(berlin.$('#v10.sel'));
    berlin.$('#zoom').value = 210;
    berlin.$('#zoom').oninput();
    assert.equal(berlin.$('.page').style.width, '210%');
    const print = render('bergantini_1740', '#v=10', width);
    for (const page of ['269', '270']) assert.ok(print.$('[data-page="' + page + '"] .sel'));
    console.log('DOM interactions passed at innerWidth', width);
  }
