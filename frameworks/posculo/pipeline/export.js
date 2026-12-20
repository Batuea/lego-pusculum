// Render the same views locally, including offline navigation and the language switch.
const fs = require('node:fs');
const path = require('node:path');
const ejs = require('ejs');
const { routes, languages, witnessViews, data, model } = require('../app/data');

const root = path.join(__dirname, '..');
const output = path.join(root, 'offline');
const edition = data();
const ids = Object.keys(edition.witnesses);
const pages = [];
fs.mkdirSync(output, { recursive: true });

for (const view of Object.keys(routes)) {
  const filename = path.join(root, 'app/views', view + '.ejs');
  const render = ejs.compile(fs.readFileSync(filename, 'utf8'), { filename });
  for (const lang of languages) {
    for (const id of witnessViews.includes(view) ? ids : ids.slice(0, 1)) {
      const locals = model(edition, view, lang, id, true);
      const name = locals.url(view);
      fs.writeFileSync(path.join(output, name), render(locals));
      pages.push(name);
    }
  }
}
// Do not publish obsolete HTML left by a previous registry or smoke test.
fs.writeFileSync(path.join(output, 'pages.json'), JSON.stringify(pages, null, 2));
console.log('Exported %d pages to %s', pages.length, output);
