// LeggoLeopardi text–facsimile selection, extended to multiple pages and tokens.
(() => {
  const $ = (s) => document.querySelector(s),
    all = (s) => [...document.querySelectorAll(s)];
  const root = $('.facs'),
    witness = root.dataset.witness;
  const edition = window.posculoEdition;
  const { strings: L } = JSON.parse($('#edition').textContent);
  const { witnesses, places, equivalences } = edition;
  const tokens = new Map(),
    active = new Map(),
    here = witnesses[witness];
  const categories = [...new Set(Object.values(witnesses).map((source) => source.category))];
  const reference = (verse) => edition.label + '.' + verse;
  for (const w of Object.values(witnesses))
    for (const v of Object.values(w.verses)) for (const t of v.tokens) tokens.set(t.id, t);
  function add(parent, tag, text, cls = '', click) {
    const e = document.createElement(tag);
    e.textContent = text;
    e.className = cls;
    if (click) e.onclick = click;
    parent.append(e);
    return e;
  }
  const same = (v) => root.querySelectorAll('[data-v="' + CSS.escape(v) + '"]');
  const light = (v, cls, on) => same(v).forEach((el) => el.classList.toggle(cls, on));
  const box = $('.viewport'),
    folio = $('#folio'),
    zoom = $('#zoom');
  const params = new URLSearchParams(location.hash.slice(1));
  const toggle = $('#analysis-toggle');
  let analysisEnabled = params.get('analysis') !== 'off';
  function syncAnalysis() {
    toggle.setAttribute('aria-pressed', String(analysisEnabled));
    toggle.classList.toggle('on', analysisEnabled);
    toggle.querySelector('span').textContent = analysisEnabled ? 'ON' : 'OFF';
    all('.token.word:not(.place)').forEach((a) => (a.tabIndex = analysisEnabled ? 0 : -1));
  }
  toggle.onclick = () => {
    close();
    analysisEnabled = !analysisEnabled;
    if (analysisEnabled) params.delete('analysis');
    else params.set('analysis', 'off');
    syncAnalysis();
    remember();
  };
  syncAnalysis();
  const verseNumbers = Object.keys(here.verses);
  const requested = params.get('v');
  let selected = verseNumbers.includes(requested) ? requested : verseNumbers[0];
  function remember() {
    params.set('v', selected);
    const hash = '#' + params.toString();
    if (location.hash !== hash) history.replaceState(null, '', hash);
    all('[data-w],.links a,.lang a').forEach((a) => (a.hash = hash));
  }
  function center(el) {
    const b = box.getBoundingClientRect(),
      r = el.getBoundingClientRect();
    box.scrollTop += r.top - b.top + (r.height - box.clientHeight) / 2;
    box.scrollLeft += r.left - b.left + (r.width - box.clientWidth) / 2;
    indicate();
  }
  function indicate() {
    const y = box.getBoundingClientRect().top + box.clientHeight / 2;
    const p =
      all('.page').find((e) => e.getBoundingClientRect().bottom >= y) || $('.page:last-child');
    if (!p) return;
    folio.value = p.dataset.page;
    $('#current').textContent = L.page + ' ' + folio.value;
    all('[data-step]').forEach(
      (b) => (b.disabled = !folio.options[folio.selectedIndex + Number(b.dataset.step)]),
    );
  }
  function select(v, reveal = false) {
    all('.sel').forEach((el) => el.classList.remove('sel'));
    light(v, 'sel', true);
    const text = [...same(v)].find((el) => !el.closest('svg'));
    const n = text?.dataset.verse || v;
    if (here.verses[n]) selected = n;
    remember();
    if (reveal && text) text.scrollIntoView({ block: 'center' });
    const zone = $('svg a.sel polygon');
    if (zone) center(zone);
  }
  if (box) {
    function page() {
      const el = $('[data-page="' + CSS.escape(folio.value) + '"]');
      if (el) {
        box.scrollTop = el.offsetTop - $('.page').offsetTop;
        indicate();
      }
    }
    folio.onchange = page;
    all('[data-step]').forEach(
      (b) =>
        (b.onclick = () => {
          folio.selectedIndex += Number(b.dataset.step);
          page();
        }),
    );
    box.onscroll = indicate;
    zoom.oninput = () => {
      all('.page').forEach((el) => (el.style.width = zoom.value + '%'));
      $('#reset').textContent = zoom.value + '%';
      const zone = $('svg a.sel polygon');
      if (zone) center(zone);
    };
    $('#reset').onclick = () => {
      zoom.value = 100;
      zoom.oninput();
    };
    let drag;
    box.onpointerdown = (e) => {
      if (e.pointerType === 'mouse' && e.button === 0)
        drag = [e.clientX, e.clientY, box.scrollLeft, box.scrollTop];
    };
    box.ondragstart = (e) => e.preventDefault();
    box.onpointermove = (e) => {
      if (!drag || !e.buttons) return;
      const [x, y, left, top] = drag;
      if (Math.hypot(x - e.clientX, y - e.clientY) > 5) {
        box.setPointerCapture(e.pointerId);
        box.scrollTo(left + x - e.clientX, top + y - e.clientY);
      }
    };
    box.onpointerup = box.onpointercancel = () => (drag = null);
  }
  all('[data-v]').forEach((el) => {
    const v = el.dataset.v;
    el.onmouseenter = () => light(v, 'hl', true);
    el.onmouseleave = () => light(v, 'hl', false);
    el.onfocus = () => light(v, 'hl', true);
    el.onblur = () => light(v, 'hl', false);
    el.addEventListener('click', (e) => {
      e.preventDefault();
      select(v, !!el.closest('svg'));
      const a = e.target.closest('[data-token]');
      if (a) {
        const t = tokens.get(a.id),
          p = active.get(t.locus);
        if ((p && a.classList.contains('place')) || (analysisEnabled && t.analysis))
          open(a, a.classList.contains('place') ? p : null, t);
        else close();
      } else close();
    });
  });

  // Normalization affects grouping only. Keep the originals and their token IDs.
  const checked = (key) =>
    all('[data-' + key + ']')
      .filter((el) => el.checked)
      .map((e) => e.dataset[key]);
  // Comparison keys exist only for the current filter settings. A merged
  // group retains all spellings, token IDs and witness support for navigation.
  function comparisonKey(reading, categories, ignore) {
    let text = reading.text;
    if (!categories.includes('case')) text = text.toLowerCase();
    if (ignore.includes('uv')) text = text.replaceAll('v', 'u').replaceAll('V', 'U');
    if (ignore.includes('ij')) text = text.replaceAll('j', 'i').replaceAll('J', 'I');
    if (ignore.includes('lig'))
      text = text
        .replaceAll('æ', 'ae')
        .replaceAll('œ', 'oe')
        .replaceAll('Æ', 'AE')
        .replaceAll('Œ', 'OE');
    if (ignore.includes('amp') && text === '&') text = 'et';
    if (ignore.includes('hyphen')) text = text.replace(/[-‐¬]/g, '');
    if (ignore.includes('custom') && Object.hasOwn(equivalences, text)) text = equivalences[text];
    if (!categories.includes('space')) text = text.replace(/\s+/g, ' ');
    return JSON.stringify([
      text,
      reading.state,
      categories.includes('abbr') && reading.abbr,
      categories.includes('space') && reading.space,
    ]);
  }

  function filtered(place, sources, categories, ignore) {
    if (!categories.includes(place.category)) return;
    const groups = new Map();
    for (const reading of place.readings) {
      const ids = Object.keys(reading.support).filter((source) => sources.includes(source));
      if (!ids.length) continue;
      const key = comparisonKey(reading, categories, ignore);
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push({ ...reading, ids });
    }
    if (groups.size > 1) return { ...place, groups: [...groups.values()] };
  }
  // Use the source tabs as the canonical URLs for Express and offline pages.
  function visitReading(p, source) {
    if (source === witness) {
      revealReading(p);
      return;
    }
    const tab = all('[data-w]').find((el) => el.dataset.w === source);
    const hash = new URLSearchParams(params);
    hash.set('v', String(p.verse));
    hash.set('locus', p.id);
    location.assign(tab.getAttribute('href').split('#')[0] + '#' + hash);
  }
  function revealReading(p) {
    close();
    select(String(p.verse), true);
    const words = all('[data-locus="' + p.id + '"]');
    words.forEach((el) => el.classList.add('on'));
    // An omission has no token to focus. Show the verse instead.
    (words[0] || $('#v' + p.verse + ' .vn')).focus({ preventScroll: true });
  }
  function readings(parent, p) {
    const ul = add(parent, 'ul', '');
    for (const group of p.groups) {
      const li = add(ul, 'li', '');
      for (const r of group) {
        const source = r.ids.includes(witness) ? witness : r.ids[0];
        const ids = r.support[source];
        const jump = () => visitReading(p, source);
        if (!ids.length) add(li, 'button', L.omission, 'rtext', jump);
        if (r.state === 'illegible') add(li, 'i', L.illegible);
        for (const [i, id] of ids.entries()) {
          const t = tokens.get(id);
          if (i) li.append(t.space);
          const btn = add(li, 'button', t.text, 'rtext', jump);
          btn.title = witnesses[source].label + ' ' + reference(p.verse);
          if (root.classList.contains('show-expansions') && t.abbr.length)
            add(li, 'small', L.abbr + ' ' + t.abbr.map((k) => t.text[k]).join(''));
        }
        if (p.category === 'space') add(li, 'small', '␣ × ' + r.space.length);
        for (const cat of categories) {
          const supporting = r.ids.filter((id) => witnesses[id].category === cat);
          if (!supporting.length) continue;
          const line = add(li, 'span', (L[cat] || cat) + ', ', 'wits');
          supporting.forEach((id, index) => {
            if (index) line.append(', ');
            const button = add(line, 'button', witnesses[id].label, 'source-link', () =>
              visitReading(p, id),
            );
            button.dataset.sourceId = id;
          });
        }
      }
    }
  }
  function navigate(p) {
    if (!here.verses[p.verse]) {
      // The selected witness may not cover this verse. Jump to an attested one.
      visitReading(p, p.groups[0][0].ids[0]);
      return;
    }
    const target = $('[data-locus="' + p.id + '"]') || $('#v' + p.verse + ' .vn');
    select(String(p.verse), true);
    target.focus({ preventScroll: true });
    open(target, p, tokens.get(target.id));
  }
  function refresh() {
    close();
    const sources = checked('source'),
      cats = checked('cat'),
      ignore = checked('ignore');
    root.classList.toggle('show-expansions', cats.includes('abbr'));
    // Keep shared links short. Store only settings changed from the initial markup.
    for (const key of ['source', 'cat', 'ignore']) {
      const defaults = all('[data-' + key + '][checked]')
        .map((el) => el.dataset[key])
        .join(',');
      const value = checked(key).join(',');
      if (value === defaults) params.delete(key);
      else params.set(key, value);
    }
    remember();
    active.clear();
    const list = $('.places');
    list.replaceChildren();
    for (const place of Object.values(places)) {
      const p = filtered(place, sources, cats, ignore);
      if (!p) continue;
      active.set(p.id, p);
      const li = add(list, 'li', '');
      li.id = 'place-' + p.id;
      const btn = add(li, 'button', reference(p.verse), 'where', () => navigate(p));
      add(btn, 'small', L[p.category] || p.category);
      add(btn, 'small', p.status === 'reviewed' ? L.reviewed : L.review);
      readings(li, p);
      for (const link of edition.links.filter((l) => l.ids.includes(p.id))) {
        for (const id of link.ids.filter((id) => id !== p.id && places[id])) {
          const btn = add(li.lastElementChild, 'li', link.note + ' ');
          add(btn, 'button', L.linked + ' ' + reference(places[id].verse), 'wits', () => {
            if (active.has(id)) navigate(active.get(id));
            else select(String(places[id].verse), true);
          });
        }
      }
    }
    if (!active.size) add(list, 'li', L.empty);
    $('#count').textContent = active.size + ' ' + L.variants.toLowerCase();
    all('[data-token]').forEach((a) => {
      const t = tokens.get(a.id),
        on = sources.includes(witness) && active.has(t.locus);
      a.classList.toggle('place', on);
      a.dataset.locus = active.has(t.locus) ? t.locus : '';
      a.tabIndex = on || (analysisEnabled && t.analysis) ? 0 : -1;
    });
  }

  const pop = $('#popover'),
    body = $('.popover-body'),
    tabs = $('#tabs');
  let anchor;
  function close() {
    pop.hidden = true;
    all('.token.on').forEach((a) => a.classList.remove('on'));
  }
  function showAnalysis(t) {
    const a = t?.analysis;
    if (!a) {
      add(body, 'p', L.missing);
      return;
    }
    const basis = L.basis?.[a.basis] || a.basis;
    add(body, 'small', L.suggest + (basis ? ' (' + basis + ')' : ''));
    add(body, 'strong', a.suggested_meaning || L.review);
    add(body, 'p', a.surface + ' → ' + (a.lemma || '—'));
    if (a.lookup && a.lookup !== a.surface) add(body, 'small', L.lookup + ' ' + a.lookup);
    if (a.enclitic) add(body, 'small', '-' + a.enclitic + ' (' + a.enclitic_meaning + ')');
    const ul = add(body, 'ul', '');
    for (const c of a.candidates) {
      const li = add(ul, 'li', c.lemma + ', ' + c.meaning);
      add(li, 'small', c.morphology + ' ' + c.matched_cues.join(', '));
      const link = add(li, 'a', 'Logeion ↗');
      link.href = c.logeion;
      link.target = '_blank';
      link.rel = 'noreferrer';
    }
    if (!a.candidates.length) {
      const link = add(body, 'a', 'Logeion ↗');
      link.href = a.logeion;
      link.target = '_blank';
      link.rel = 'noreferrer';
    }
  }
  function open(a, p, t, analysis = false) {
    close();
    anchor = a;
    if (p) all('[data-locus="' + p.id + '"]').forEach((el) => el.classList.add('on'));
    else a.classList.add('on');
    pop.hidden = false;
    function display(mode) {
      tabs.replaceChildren();
      body.replaceChildren();
      $('#popover-title').textContent = L[mode] + ' ' + reference(selected);
      if (analysisEnabled && p && t?.analysis) {
        tabs.setAttribute('role', 'tablist');
        for (const key of ['variants', 'analysis']) {
          const b = add(tabs, 'button', L[key], 'wtab' + (key === mode ? ' on' : ''), () =>
            display(key),
          );
          b.setAttribute('role', 'tab');
          b.setAttribute('aria-selected', key === mode);
          b.onkeydown = (e) => {
            if (['ArrowLeft', 'ArrowRight'].includes(e.key))
              display(key === 'variants' ? 'analysis' : 'variants');
          };
        }
      } else tabs.removeAttribute('role');
      if (mode === 'variants') readings(body, p);
      else showAnalysis(t);
      pop.scrollTop = 0;
      if (innerWidth > 800) {
        const r = a.getBoundingClientRect();
        pop.style.left =
          Math.max(8, Math.min(innerWidth - pop.offsetWidth - 12, r.left - 20)) + 'px';
        pop.style.top =
          Math.max(
            8,
            r.bottom + pop.offsetHeight + 12 < innerHeight
              ? r.bottom + 8
              : r.top - pop.offsetHeight - 8,
          ) + 'px';
      } else pop.removeAttribute('style');
      (tabs.querySelector('.on') || $('.popover-close')).focus({ preventScroll: true });
    }
    display(p && (!analysisEnabled || !analysis) ? 'variants' : 'analysis');
  }
  function dismiss() {
    close();
    anchor?.focus({ preventScroll: true });
  }
  $('.popover-close').onclick = dismiss;
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !pop.hidden) dismiss();
  });
  document.addEventListener('pointerdown', (e) => {
    if (!pop.contains(e.target)) close();
  });
  window.addEventListener('resize', () => {
    close();
    if (box) indicate();
  });
  if (box) {
    for (const key of ['source', 'cat', 'ignore']) {
      all('[data-' + key + ']').forEach((el) => {
        if (params.has(key)) el.checked = params.get(key).split(',').includes(el.dataset[key]);
        el.onchange = refresh;
      });
    }
    all('[data-group]').forEach(
      (btn) =>
        (btn.onclick = () => {
          const g = btn.dataset.group;
          all('[data-source]').forEach(
            (el) => (el.checked = g === 'all' || witnesses[el.dataset.source].category === g),
          );
          refresh();
        }),
    );
    refresh();
  }
  const destination = active.get(params.get('locus'));
  params.delete('locus');
  if (destination && String(destination.verse) === selected && here.verses[selected])
    revealReading(destination);
  else select(selected, verseNumbers.indexOf(selected) >= 4);
})();
