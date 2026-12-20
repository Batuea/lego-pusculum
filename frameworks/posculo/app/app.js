const path = require('node:path');
const express = require('express');
const cookieParser = require('cookie-parser');
const i18n = require('i18n');

i18n.configure({
  locales: ['it', 'en'],
  defaultLocale: 'it',
  directory: path.join(__dirname, 'locales'),
  cookie: 'lang',
  updateFiles: false,
  objectNotation: true,
});

const app = express();
app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'views'));
app.use(cookieParser());
app.use(i18n.init);
app.use(express.static(path.join(__dirname, '..', 'public')));
const { routes, data, model, languages } = require('./data');
for (const directory of ['images', 'tei']) {
  app.use('/' + directory, express.static(path.join(__dirname, '../../../sources', directory)));
}
for (const [view, route] of Object.entries(routes)) {
  app.get(route, (req, res) => res.render(view, model(data(), view, req.getLocale(), req.query.w)));
  if (/\/\d+$/.test(route))
    app.get(route.slice(0, route.lastIndexOf('/')), (req, res) => res.redirect(route));
}
app.get(routes.leggo + '/facsimile', (req, res) => res.redirect(routes.facsimile));
app.get('/lang/:code', (req, res) => {
  const code = languages.includes(req.params.code) ? req.params.code : 'it';
  const next =
    typeof req.query.next === 'string' && /^\/(?![\/\\])[^\\\x00-\x1f]*$/.test(req.query.next)
      ? req.query.next
      : '/';
  res.cookie('lang', code, { maxAge: 365 * 24 * 3600 * 1000, sameSite: 'lax' });
  res.redirect(next);
});
app.use((req, res) => res.status(404).send('404 | Lego Pusculum'));
module.exports = app;
