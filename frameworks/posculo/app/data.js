const fs = require('node:fs');
const path = require('node:path');
const config = require('../editorial/edition.json');
const routes = {
  home: '/',
  leggo: '/leggo/' + config.book,
  facsimile: '/confronto/' + config.book,
  traduco: '/traduco/' + config.book,
  progetto: '/progetto',
};
const witnessViews = ['leggo', 'facsimile'];
const languages = ['it', 'en'];
const downloads = { it: 'Scarica il file TEI XML di', en: 'Download TEI XML for' };

function data() {
  const edition = JSON.parse(
    fs.readFileSync(path.join(__dirname, '../public/data/edition.json'), 'utf8'),
  );
  if (edition.book !== config.book) throw new Error('Book changed. Run npm run update.');
  return edition;
}

function staticName(view, lang, id) {
  if (view === 'home' && lang === 'it') return 'index.html';
  const suffix = witnessViews.includes(view) ? '-' + id : '';
  return lang + '-' + view + suffix + '.html';
}

// Both renderers use the same selection and URL rules. Only their base paths differ.
function model(edition, view, lang, witnessId, offline = false) {
  const sources = Object.values(edition.witnesses);
  const sel = sources.find((source) => source.id === witnessId) || sources[0];
  const groups = [...new Set(sources.map((source) => source.category))];
  const strings = require('./locales/' + lang + '.json');
  const originalScope = config.methodScope;
  const samePassage =
    edition.book === originalScope?.book && edition.coverage === originalScope.coverage;
  // The opening sentence in the original locale files describes a specific sample.
  const method =
    config.method?.[lang] ||
    (samePassage ? strings.method : strings.method.slice(strings.method.indexOf('. ') + 2));
  const sourceBase = offline ? '../../../sources/' : '/';
  function url(target, id = sel.id, language = lang) {
    if (offline) return staticName(target, language, id);
    return routes[target] + (witnessViews.includes(target) ? '?w=' + id : '');
  }
  return {
    edition,
    view,
    lang,
    sel,
    sources,
    groups,
    url,
    path: routes[view],
    strings,
    __: (key) => strings[key] || key,
    method,
    teiDownload(source) {
      return {
        label: downloads[lang] + ' ' + source.label,
        href: sourceBase + source.tei,
        name: path.basename(source.tei),
        // Local file URLs can have different origins. Keep a byte-exact fallback.
        bytes: offline
          ? fs.readFileSync(path.join(__dirname, '../../../sources', source.tei)).toString('base64')
          : null,
      };
    },
    leggoHref: url('leggo'),
    confrontoHref: url('facsimile'),
    traducoHref: url('traduco'),
    asset: offline ? '../public' : '',
    image: sourceBase,
  };
}

module.exports = { routes, languages, witnessViews, data, model };
