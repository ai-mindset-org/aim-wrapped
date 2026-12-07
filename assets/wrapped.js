/* AI Mindset Wrapped · card layout and offline presentation. */
const Q = new URLSearchParams(location.search);
const PNG = Q.has('png') || Q.has('card');
const STILL = PNG || Q.has('still') || matchMedia('(prefers-reduced-motion: reduce)').matches;
const locale = {
  ru: {
    save: 'Картинка', share: 'Поделиться картинкой', download: 'Сохранить PNG', list: 'Лист', sound: 'Звук',
    coverage: 'Покрытие', nav: 'Навигация', screens: 'Экраны', prev: 'Назад', next: 'Вперёд',
    start: 'Нажми, чтобы начать · со звуком', silent: 'Без звука', soundBlocked: 'Звук заблокирован · нажми «Звук»',
    title: 'Выбери карточки', hint: 'Отметь нужные карточки и выбери формат PNG.',
    private: 'Включить названия проектов и файлов в PNG', all: 'Выбрать все', zip: 'Скачать ZIP',
    format: 'Формат', both: 'Оба', png: 'PNG', busy: 'Готовлю картинки…', ready: 'Картинка готова · нажми ещё раз',
    done: 'Готово', empty: 'Выбери хотя бы одну карточку', failed: 'PNG не создан. Попробуй открыть файл в Chromium.',
    shareFailed: 'Системный шеринг недоступен · скачиваю PNG', months: 'Запросы по месяцам', missing: 'нет данных',
    close: 'Закрыть', prompts: 'запросов', monthNames: 'янв фев мар апр май июн июл авг сен окт ноя дек'
  },
  en: {
    save: 'Image', share: 'Share image', download: 'Save PNG', list: 'List', sound: 'Sound',
    coverage: 'Coverage', nav: 'Navigation', screens: 'Slides', prev: 'Previous', next: 'Next',
    start: 'Tap to start · with sound', silent: 'Without sound', soundBlocked: 'Sound is blocked · tap “Sound”',
    title: 'Choose your cards', hint: 'Select the cards and choose a PNG size.',
    private: 'Include project and file names in PNGs', all: 'Select all', zip: 'Download ZIP',
    format: 'Format', both: 'Both', png: 'PNG', busy: 'Creating images…', ready: 'Image ready · tap again',
    done: 'Done', empty: 'Choose at least one card', failed: 'Could not create PNG. Try opening the file in Chromium.',
    shareFailed: 'Sharing unavailable · saving PNG', months: 'Prompts by month', missing: 'no data',
    close: 'Close', prompts: 'prompts', monthNames: 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'
  }
};
const $ = (selector, root = document) => root.querySelector(selector);
const data = window.__WRAPPED__;
const L = locale[data.lang];
const deckEl = $('#deck'), vp = $('#vp'), stage = $('.stage'), rail = $('#rail');
const save = $('#save'), soundButton = $('#sound'), bootScreen = $('#boot-screen');
const sound = createSound(!STILL && Q.get('sound') !== '0');
const exitTimers = new WeakMap();
let els, cur = -1, timers = [], playback = 0, feedbackTimer;

const esc = value => String(value ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const fmt = value => String(value).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
const nn = n => String(n).padStart(2, '0');
const A = (kind, delay = 0) => ` data-a="${kind}" style="--d:${delay}ms"`;
const nameSize = name => Math.min(68, Math.max(34, 96 - 2 * name.length));
const count = (value, delay) => ` data-count="${value}" data-d="${delay}">${STILL ? fmt(value) : 0}`;
const head = title => `<h2 class="art-title"${A('up', 200)}>${esc(title)}</h2>`;
const note = text => text ? `<p class="card-note"${A('up', 900)}>${esc(text)}</p>` : '';
const empty = () => `<p class="empty-note"${A('up', 350)}>${esc(data.empty)}</p>`;
const art = (rows, cls = '') => `<pre class="code-art ${cls}" aria-hidden="true">${rows.map((row, i) =>
  `<span${A('wipe', 220 + i * 27)}>${esc(row).replace(/[+#=]/g, '<b>$&</b>')}</span>`).join('')}</pre>`;
const stats = (items, delay = 400) => `<dl class="art-stats">${items.map(([value, label], i) =>
  `<div${A('up', delay + i * 120)}><dt>${esc(label)}</dt><dd${count(value, delay + i * 120 + 100)}</dd></div>`).join('')}</dl>`;
const facts = entries => entries.length ? `<ul class="facts">${entries.map((row, i) =>
  `<li${A('up', 365 + i * 100)}><div><h3>${esc(row.title)}</h3>${row.text ? `<p>${esc(row.text)}</p>` : ''}</div>
    <b>${esc(row.value)}</b></li>`).join('')}</ul>` : empty();

function chart(values, git) {
  const cols = columns(values, '++', 12);
  const max = Math.max(0, ...values);
  const months = L.monthNames.split(' ');
  return `<div class="glyph-chart" role="list" aria-label="${L.months}">${cols.map((col, i) => {
    const gitValues = Object.entries(git || {}).filter(([key]) => +key.slice(5) === i + 1);
    const gitCount = gitValues.reduce((sum, [, value]) => sum + value, 0);
    return `<div class="glyph-column${max && values[i] === max ? ' peak' : ''}" role="listitem"
      aria-label="${months[i]}: ${values[i] ?? L.missing}"${A('grow', 490 + i * 45)}>
      <pre aria-hidden="true">${esc(col.join('\n'))}</pre><span aria-hidden="true">${months[i]}</span>
      <b aria-hidden="true">${values[i] == null ? '·' : fmt(values[i])}</b>
      ${git ? `<small>${gitCount || '·'}</small>` : ''}</div>`;
  }).join('')}</div>`;
}
const T = {};
T.cover = s => `
  <div class="cover-meta"${A('up', 190)}><span>${esc(s.sub)}</span>${s.example ? `<span>${esc(s.example)}</span>` : ''}</div>
  ${art(s.art, 'cover-art')}
  <div class="cover-text" style="--name-size:${nameSize(s.name)}px">
    <h1${A('up', 400)}>${esc(s.name)}</h1>
    <p${A('up', 520)}>${esc(s.promise)} <strong>${esc(s.scale)}</strong></p>
  </div>
  <button class="card-button" data-next type="button"${A('up', 680)}>${esc(s.cta)} <span aria-hidden="true">→</span></button>`;

T.big = s => `${head(s.title)}
  <div class="big-core"${A('up', 340)}><b${count(s.number, 440)}</b><p>${esc(s.text)}</p></div>
  ${art(s.art, 'echo-art')}${note(s.note)}`;

T.metrics = s => `${head(s.title)}${stats(s.stats)}${chart(s.values, s.git)}
  ${note([s.git_note, s.note].filter(Boolean).join(' · '))}`;

T.heat = s => {
  const max = Math.max(1, ...s.heat.flat());
  const marks = '·:+=#';
  const ticks = Array.from({length: 24}, (_, h) => h % 4 === 0 ? nn(h) : '');
  const rows = s.heat.map((row, i) => `<div class="heat-row"${A('up', 435 + i * 72)}>
    <b>${esc(s.days[i])}</b><div>${row.map((n, hour) => {
      const level = Math.ceil(4 * Math.sqrt(n / max));
      return `<i class="heat-${level}" title="${esc(s.days[i])} ${nn(hour)}:00 · ${n} ${L.prompts}" aria-label="${nn(hour)}:00 · ${n}">${marks[level]}</i>`;
    }).join('')}</div></div>`).join('');
  return `${head(s.title)}<div class="heat-figure">
    <div class="heat-hours"${A('up', 330)}>${ticks.map(h => `<span>${h}</span>`).join('')}</div>
    <div class="heat-grid">${rows}</div>
  </div>${facts(s.entries)}${note(s.note)}`;
};

T.results = s => `${head(s.title)}${s.summary ? `<p class="summary"${A('up', 285)}>${esc(s.summary)}</p>` : ''}
  ${facts(s.entries)}${note(s.note)}`;

T.groups = s => `${head(s.title)}<div class="work-groups">
  ${s.groups.map(([label, entries], i) => `<section class="work-group"${A('up', 350 + i * 110)}>
    <h3>${esc(label)}</h3>${entries.length ? facts(entries) : `<p class="quiet">${esc(data.noData)}</p>`}
  </section>`).join('')}</div>${note(s.note)}`;

T.quarters = s => `${head(s.title)}<div class="quarter-wrap">${s.rows.map((row, i) =>
  `<section class="quarter"${A('up', 330 + i * 180)}><div><h3>${esc(row.title)}</h3><span>${esc(row.period)}</span></div>
    ${row.stats.length ? stats(row.stats, 400 + i * 180) : `<p class="quiet">${esc(data.noData)}</p>`}</section>`).join('')}</div>${note(s.note)}`;

T.persona = s => `<p class="eyebrow"${A('up', 180)}>${esc(s.title)}</p>
  ${head(s.head)}${art(s.art, 'echo-art')}<p class="summary"${A('up', 300)}>${esc(s.text)}</p>
  ${facts(s.entries)}${note(s.note)}`;

T.memory = s => `${head(s.title)}${s.cards.length ? `<div class="memory-stack" data-rows="${s.cards.length}">${s.cards.map((card, i) =>
  `<section class="memory-item"${A('up', 330 + i * 100)}><h3>${esc(card.title)}</h3>
    ${card.kind === 'quote' ? `<blockquote>«${esc(card.text)}»</blockquote>` : `<p>${esc(card.text)}</p>`}</section>`).join('')}</div>`
  : `<p class="reflection"${A('up', 360)}>${esc(s.text)}</p>${art(s.art, 'echo-art')}${note(s.note)}`}`;

T.share = s => `<div class="cover-meta"${A('up', 190)}><span>${esc(s.sub)}</span>${s.example ? `<span>${esc(s.example)}</span>` : ''}</div>
  ${art(s.art, 'share-art')}
  <div class="share-person"${A('up', 450)}><h2 style="--name-size:${nameSize(s.name)}px">${esc(s.name)}</h2><p>${esc(s.persona)}</p></div>
  ${stats(s.stats, 590)}<button class="card-button" data-share type="button"${A('up', 770)}>${esc(s.cta)} <span aria-hidden="true">↑</span></button>`;

T.next = s => `${head(s.title)}<p class="reflection"${A('up', 340)}>${esc(s.text)}</p>${art(s.art, 'echo-art')}
  <div class="show-yours"><strong>Покажи свой</strong><div><button type="button" data-set-download>Набор одной картинкой</button><button type="button" data-set-copy>Скопировать</button><a href="${esc(data.shareUrl)}" target="_blank" rel="noopener noreferrer">Показать в комментариях</a></div></div><ul class="next-links">${s.items.map((item, i) =>
    `<li${A('up', 500 + i * 130)}><a href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">
      <span>${esc(item.title)}</span><span>${esc(item.date)} ↗</span></a></li>`).join('')}</ul>`;

function slideHTML(s, i, n) {
  const classes = `slide th-${data.theme} t-${s.type}`;
  return `<section class="${classes}" data-id="${esc(s.id)}" aria-label="${esc(s.title)}">
    <div class="guides" aria-hidden="true"><i></i><i></i></div><div class="crease"></div>
    <header class="chrome" aria-hidden="true">
      <div class="slide-dots">${Array.from({ length: n }, (_, j) => `<i${i === j ? ' class="current"' : ''}></i>`).join('')}</div>
      <span>${nn(i + 1)} / ${nn(n)}</span>
    </header>
    <div class="body">${T[s.type](s)}</div>
    ${data.credit && s.id !== 'next' ? `<div class="wrapped-credit">${esc(data.credit)}</div>` : ''}
  </section>`;
}
function render() {
  const n = data.slides.length;
  deckEl.innerHTML = data.slides.map((s, i) => slideHTML(s, i, n)).join('');
  els = [...deckEl.children];
  rail.innerHTML = data.slides.map((s, i) => `<button type="button" data-i="${i}"><span>${nn(i + 1)}</span><span>${esc(s.title)}</span></button>`).join('');
}

function play(el, sequence, s, final, motion) {
  const at = (ms, fn) => timers.push(setTimeout(fn, ms));
  if (motion && sound.enabled) slideCues(el, s.type, final, at, sound.cue);
  el.querySelectorAll('[data-count]').forEach(node => {
    const value = Number(node.dataset.count);
    node.textContent = fmt(motion ? 0 : value);
    if (!motion) return;
    at(Number(node.dataset.d), () => {
      const start = performance.now();
      const tick = time => {
        if (sequence !== playback) return;
        const p = Math.min(1, (time - start) / 1100);
        node.textContent = fmt(Math.round(value * (1 - (1 - p) ** 4)));
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
  });
}
function go(index, {animate = true, user = false, force = false} = {}) {
  const i = Math.max(0, Math.min(els.length - 1, index));
  if (i === cur && !force) return;
  const sequence = ++playback;
  const prev = i !== cur && els[cur], card = els[i], s = data.slides[i];
  const motion = animate && !STILL;
  timers.forEach(clearTimeout); timers = [];
  sound.clear();
  clearTimeout(exitTimers.get(card));
  const backwards = i < cur;
  cur = i;
  els.forEach(el => {
    el.inert = el !== card;
    el.classList.remove('cur', 'in-unfold', 'in-back');
  });
  if (prev && motion) {
    prev.classList.add('prev', 'out');
    exitTimers.set(prev, setTimeout(() => prev.classList.remove('prev', 'out', 'on'), 820));
  } else if (prev) {
    prev.classList.remove('prev', 'out', 'on');
  }
  card.classList.remove('prev', 'out', 'on');
  card.classList.add('cur');
  if (motion) {
    card.classList.add(backwards ? 'in-back' : 'in-unfold');
    if (!force) sound.cue(backwards ? 'paper' : 'tear');
  }
  const start = () => {
    if (sequence !== playback) return;
    card.classList.add('on');
    play(card, sequence, s, i === els.length - 1, motion);
  };
  if (motion) requestAnimationFrame(() => requestAnimationFrame(start));
  else start();
  if (user) {
    try { history.replaceState(null, '', '#s=' + (i + 1)); } catch {}
  }
  updateControls();
}

function fit() {
  const k = PNG ? 1 : Math.min(1, stage.clientWidth / 450, stage.clientHeight / 800);
  vp.style.width = 450 * k + 'px';
  vp.style.height = 800 * k + 'px';
  deckEl.style.transform = `scale(${k})`;
  vp.style.setProperty('--scale', k);
}
function updateControls() {
  [...rail.children].forEach((item, i) => {
    if (i === cur) item.setAttribute('aria-current', 'step');
    else item.removeAttribute('aria-current');
  });
  const active = rail.children[cur], bounds = rail.getBoundingClientRect(), row = active.getBoundingClientRect();
  if (rail.clientHeight && row.top < bounds.top) rail.scrollTop -= bounds.top - row.top;
  if (rail.clientHeight && row.bottom > bounds.bottom) rail.scrollTop += row.bottom - bounds.bottom;
  $('#position').textContent = `${nn(cur + 1)}/${nn(els.length)}`;
  $('#prev').disabled = cur === 0;
  $('#next').disabled = cur === els.length - 1;
  save.setAttribute('aria-label', navigator.share ? L.share : L.download);
  window.exportCards?.prepare(cur);
}

function showStatus(message) {
  const status = $('#share-status');
  clearTimeout(feedbackTimer);
  status.textContent = message;
  feedbackTimer = setTimeout(() => { status.textContent = ''; }, 4500);
}

function updateSound() {
  soundButton.setAttribute('aria-pressed', String(sound.enabled));
}

function startPresentation(index) {
  go(index, {animate: false});
  if (!sound.enabled) return;
  const controls = [deckEl, rail, $('#controls'), $('#side')];
  controls.forEach(el => { el.inert = true; });
  vp.classList.add('awaiting-start');
  bootScreen.hidden = false;
  const start = silent => {
    bootScreen.hidden = true;
    vp.classList.remove('awaiting-start');
    controls.forEach(el => { el.inert = false; });
    sound.setEnabled(!silent, !silent);
    updateSound();
    go(index, {animate: !silent, force: true});
    if (!silent) {
      sound.cue('boot');
      setTimeout(() => { if (sound.enabled && !sound.running) showStatus(L.soundBlocked); }, 800);
    }
    vp.focus({preventScroll: true});
  };
  $('#boot-start').onclick = () => start(false);
  $('#boot-silent').onclick = () => start(true);
}

function wire() {
  const navigate = i => { if (bootScreen.hidden) go(i, {user: true}); };
  $('#prev').onclick = () => navigate(cur - 1);
  $('#next').onclick = () => navigate(cur + 1);
  rail.onclick = event => {
    const row = event.target.closest('[data-i]');
    if (row) navigate(Number(row.dataset.i));
  };
  save.onclick = () => window.exportCards?.one(cur);
  soundButton.onclick = () => {
    sound.setEnabled(!sound.enabled);
    updateSound();
    if (sound.enabled) sound.cue('tap');
  };
  addEventListener('keydown', event => {
    if (!bootScreen.hidden || event.target.closest('dialog,input,textarea,select,[contenteditable]')
        || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.target.closest('a,button') && [' ', 'Enter'].includes(event.key)) return;
    if (['ArrowRight', ' ', 'Enter', 'PageDown'].includes(event.key)) {
      event.preventDefault();
      navigate(cur + 1);
    }
    if (['ArrowLeft', 'PageUp'].includes(event.key)) {
      event.preventDefault();
      navigate(cur - 1);
    }
  });
  deckEl.addEventListener('click', event => {
    if (event.target.closest('[data-next]')) navigate(cur + 1);
    if (event.target.closest('[data-share]')) window.exportCards?.one(cur);
    if (event.target.closest('[data-set-download]')) window.exportCards?.setDownload();
    if (event.target.closest('[data-set-copy]')) window.exportCards?.setCopy();
  });
  let start;
  deckEl.addEventListener('pointerdown', event => {
    if (event.isPrimary && event.button === 0 && !event.target.closest('a,button')) start = event;
  });
  deckEl.addEventListener('pointerup', event => {
    if (!start || !event.isPrimary) return;
    const dx = event.clientX - start.clientX, dy = event.clientY - start.clientY;
    start = null;
    if (event.target.closest('a,button')) return;
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) navigate(cur + (dx < 0 ? 1 : -1));
    else if (Math.abs(dx) < 8 && Math.abs(dy) < 8) {
      const bounds = deckEl.getBoundingClientRect();
      navigate(cur + ((event.clientX - bounds.left) / bounds.width < .3 ? -1 : 1));
    }
  });
  deckEl.addEventListener('pointercancel', () => { start = null; });
  new ResizeObserver(fit).observe(stage);
}

async function boot() {
  document.body.classList.toggle('png', PNG);
  document.body.classList.toggle('paper', data.theme === 'paper');
  document.documentElement.classList.toggle('still', STILL);
  save.textContent = L.save;
  $('#list-open').textContent = L.list;
  $('#boot-start').textContent = L.start;
  $('#boot-silent').textContent = L.silent;
  soundButton.textContent = L.sound;
  soundButton.hidden = !sound.available;
  updateSound();
  for (const [id, label, sign] of [['prev', L.prev, '←'], ['next', L.next, '→']]) {
    const button = $('#' + id);
    button.setAttribute('aria-label', label);
    button.textContent = sign;
  }
  rail.setAttribute('aria-label', L.screens);
  $('#controls').setAttribute('aria-label', L.nav);
  $('#coverage summary').textContent = L.coverage;
  $('#coverage p').textContent = data.coverage.summary;
  $('#coverage ul').innerHTML = data.coverage.details.map(item => `<li>${esc(item)}</li>`).join('');
  render(); wire(); fit();
  const screen = Number(new URLSearchParams(location.hash.slice(1)).get('s') || Q.get('s') || 1);
  startPresentation(Number.isFinite(screen) ? Math.trunc(screen) - 1 : 0);
  await document.fonts.ready;
  window.wrappedReady = true;
}
boot();
