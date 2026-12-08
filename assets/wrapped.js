/* AI Mindset Wrapped · card layout and offline presentation. */
const Q = new URLSearchParams(location.search);
const PNG = Q.has('png') || Q.has('card');
const desktop = matchMedia('(min-width: 1100px)');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const still = () => PNG || Q.has('still') || reducedMotion.matches;
const locale = {
  ru: {
    save: 'картинка', share: 'поделиться картинкой', download: 'сохранить PNG', list: 'лист', sound: 'звук',
    board: 'борд', deck: 'дека', boardDownload: 'сохранить борд PNG',
    coverage: 'покрытие', nav: 'навигация', screens: 'экраны', prev: 'назад', next: 'вперёд',
    start: 'нажми, чтобы начать · со звуком', silent: 'без звука', soundBlocked: 'звук заблокирован · нажми «звук»',
    title: 'выбери карточки', hint: 'отметь нужные карточки и выбери формат PNG.',
    private: 'включить названия проектов и файлов в PNG', all: 'выбрать все', zip: 'скачать ZIP',
    format: 'формат', both: 'оба', png: 'PNG', busy: 'готовлю картинки…', ready: 'картинка готова · нажми ещё раз',
    done: 'готово', empty: 'выбери хотя бы одну карточку', failed: 'не удалось создать PNG. Попробуй открыть файл в Chromium.',
    exportHidden: 'подробности скрыты в PNG',
    shareFailed: 'системный шеринг недоступен · скачиваю PNG', months: 'запросы по месяцам', missing: 'нет данных',
    set: 'набор · выбери до четырёх карточек', setDownload: 'набор одной картинкой', setCopy: 'скопировать',
    setShare: 'поделиться набором', setReady: 'набор готов · нажми ещё раз', slot: 'карточка',
    setPrivacy: 'в экспорте скрыты личные детали из памяти, моделей, инструментов, файлов и решений.',
    copyCaption: 'скопировать подпись', comments: 'показать в комментариях', showYours: 'покажи свой',
    captionCopied: 'подпись скопирована', captionSelect: 'выдели и скопируй подпись выше',
    copied: 'скопировано · вставь в комментарий через Cmd+V или Ctrl+V', copyFallback: 'буфер недоступен · PNG скачан',
    close: 'закрыть', prompts: 'запросов', monthNames: 'янв фев мар апр май июн июл авг сен окт ноя дек'
  },
  en: {
    save: 'image', share: 'share image', download: 'save PNG', list: 'list', sound: 'sound',
    board: 'board', deck: 'deck', boardDownload: 'save board PNG',
    coverage: 'coverage', nav: 'navigation', screens: 'slides', prev: 'previous', next: 'next',
    start: 'tap to start · with sound', silent: 'without sound', soundBlocked: 'sound is blocked · tap “sound”',
    title: 'choose your cards', hint: 'select the cards and choose a PNG size.',
    private: 'include project and file names in PNGs', all: 'select all', zip: 'download ZIP',
    format: 'format', both: 'both', png: 'PNG', busy: 'creating images…', ready: 'image ready · tap again',
    done: 'done', empty: 'choose at least one card', failed: 'could not create PNG. Try opening the file in Chromium.',
    exportHidden: 'details hidden in the PNG',
    shareFailed: 'sharing unavailable · saving PNG', months: 'prompts by month', missing: 'no data',
    set: 'set · choose up to four cards', setDownload: 'set as one image', setCopy: 'copy',
    setShare: 'share set', setReady: 'set ready · tap again', slot: 'card',
    setPrivacy: 'exports hide private details from memories, models, tools, files and decisions.',
    copyCaption: 'copy caption', comments: 'show in comments', showYours: 'show yours',
    captionCopied: 'caption copied', captionSelect: 'select and copy the caption above',
    copied: 'copied · paste into a comment with Cmd+V or Ctrl+V', copyFallback: 'clipboard unavailable · PNG downloaded',
    close: 'close', prompts: 'prompts', monthNames: 'jan feb mar apr may jun jul aug sep oct nov dec'
  }
};
const $ = (selector, root = document) => root.querySelector(selector);
const data = window.__WRAPPED__;
const L = locale[data.lang];
const usesGlyphs = data.style !== 'native' && data.style !== 'classic';
const deckEl = $('#deck'), vp = $('#vp'), stage = $('.stage'), rail = $('#rail');
const board = $('#board'), viewToggle = $('#view-toggle');
const save = $('#save'), soundButton = $('#sound'), bootScreen = $('#boot-screen');
const sound = createSound(!still() && Q.get('sound') !== '0');
let els, cur = -1, timers = [], feedbackTimer;
let gesture, moving = [], animations = [];
const screenParam = new URLSearchParams(location.hash.slice(1)).get('s') ?? Q.get('s');
let preferredView = Q.get('view') || (data.example && screenParam === null ? 'board' : 'deck');

const esc = value => String(value ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const fmt = value => String(value).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
const nn = n => String(n).padStart(2, '0');
const A = (kind, delay = 0) => ` data-a="${kind}" style="--d:${delay}ms"`;
const nameSize = name => Math.max(27, Math.min(68, 96 - 2 * name.length,
  605 / Math.max(...name.split(' ').map(word => word.length))));
const bigSize = value => Math.min(152, 641 / (fmt(value).length - .35));
const count = (value, delay) => ` data-count="${value}" data-d="${delay}">${fmt(value)}`;
const head = title => `<h2 class="art-title"${A('up', 200)}>${esc(title)}</h2>`;
const note = text => text ? `<p class="card-note"${A('up', 900)}>${esc(text)}</p>` : '';
const empty = (text = data.empty) => `<p class="empty-note"${A('up', 350)}>${esc(text)}</p>`;
const art = (rows, cls = '') => usesGlyphs ? `<pre class="code-art ${cls}" aria-hidden="true">${rows.map((row, i) =>
  `<span${A('wipe', 220 + i * 27)}>${esc(row).replace(/[+✦]/g, '<b>$&</b>')}</span>`).join('')}</pre>` : '';
const stats = (items, delay = 400) => `<dl class="art-stats">${items.map(([value, label], i) =>
  `<div${A('up', delay + i * 120)}><dt>${esc(label)}</dt><dd${count(value, delay + i * 120 + 100)}</dd></div>`).join('')}</dl>`;
const facts = entries => entries.length ? `<ul class="facts">${entries.map((row, i) =>
  `<li${A('up', 365 + i * 100)}><div><h3>${esc(row.title)}</h3>${row.text ? `<p>${esc(row.text)}</p>` : ''}</div>
    <b>${esc(row.value)}</b></li>`).join('')}</ul>` : empty();

function chart(values, git) {
  const cols = usesGlyphs ? columns(values, '++', 12) : null;
  const max = Math.max(0, ...values);
  const months = L.monthNames.split(' ');
  return `<div class="glyph-chart" role="list" aria-label="${L.months}">${values.map((value, i) => {
    const gitValues = Object.entries(git || {}).filter(([key]) => +key.slice(5) === i + 1);
    const gitCount = gitValues.reduce((sum, [, value]) => sum + value, 0);
    const bar = cols ? `<pre aria-hidden="true">${esc(cols[i].join('\n'))}</pre>` :
      `<div class="chart-track" aria-hidden="true"><i style="--level:${max ? value / max : 0}"></i></div>`;
    return `<div class="glyph-column${max && value === max ? ' peak' : ''}" role="listitem"
      aria-label="${months[i]}: ${value ?? L.missing}"${A('grow', 490 + i * 45)}>
      ${bar}<span aria-hidden="true">${months[i]}</span>
      <b aria-hidden="true">${value == null ? '·' : fmt(value)}</b>
      ${git ? `<small>${gitCount || '·'}</small>` : ''}</div>`;
  }).join('')}</div>`;
}
const T = {};
const metainfo = s => `<div class="cover-meta"><span>${esc(s.sub)}</span>${s.example ? `<span>${esc(s.example)}</span>` : ''}</div>`;
const nativeVoxels = `<div class="native-voxels" aria-hidden="true">${'<i></i>'.repeat(7)}</div>`;
function portrait(rows, stickers = []) {
  let figure = '';
  if (usesGlyphs) {
    figure = `<pre class="portrait-code" aria-hidden="true">${rows.map((row, i) =>
      `<span style="--row:${i}">${esc(row)}</span>`).join('')}</pre>`;
  } else if (data.style === 'native') {
    figure = nativeVoxels;
  } else if (data.logo) {
    figure = `<img class="classic-mark" alt="" src="${data.logo}">`;
  }
  const numbers = stickers.map(([value, label]) =>
    `<div class="sticker"><b>${fmt(value)}</b><span>${esc(label)}</span></div>`).join('');
  return figure || numbers ? `<div class="portrait">${figure}${numbers}</div>` : '';
}

T.cover = s => `${metainfo(s)}
  ${data.style === 'terminal' ? `<p class="terminal-prompt">$ wrapped --year ${esc(s.year)} <span aria-hidden="true"></span></p>` : ''}
  ${portrait(s.art, s.stickers)}
  <div class="cover-text" style="--name-size:${nameSize(s.name)}px;--number-size:${bigSize(s.number) * .55}px">
    <h1>${esc(s.name)}</h1>
    ${s.number == null ? '' : `<div class="cover-number"><b>${fmt(s.number)}</b><p><strong>${esc(s.number_title)}</strong><span>${esc(s.number_label)}</span></p></div>`}
  </div>
  <button class="card-button" data-next type="button">${esc(s.cta)} <span aria-hidden="true">→</span></button>`;

T.big = s => `${head(s.title)}
  <div class="big-core" style="--big-size:${bigSize(s.number)}px"><b${count(s.number, 440)}</b><p>${esc(s.text)}</p></div>
  ${note(s.note)}`;

T.metrics = s => `${head(s.title)}${stats(s.stats)}${chart(s.values, s.git)}
  ${note([s.git_note, s.note].filter(Boolean).join(' · '))}`;

T.heat = s => {
  const max = Math.max(1, ...s.heat.flat());
  const marks = '·:+=#';
  const ticks = Array.from({length: 24}, (_, h) => h % 4 === 0 ? nn(h) : '');
  const heatRow = (values, label, peak, delay, total = false) => `<div class="heat-row${total ? ' heat-total' : ''}"${A('up', delay)}>
    <b>${esc(label)}</b><div>${values.map((n, hour) => {
      const level = Math.ceil(4 * Math.sqrt(n / peak));
      const time = `${nn(hour)}:00 · ${fmt(n)} ${L.prompts}`;
      return `<i class="heat-${level}" title="${esc(label)} ${time}" aria-label="${time}">${usesGlyphs ? marks[level] : ''}</i>`;
    }).join('')}</div></div>`;
  const rows = s.heat.map((row, i) => heatRow(row, s.days[i], max, 435 + i * 72)).join('');
  const total = s.hours ? heatRow(s.hours, 'Σ', Math.max(1, ...s.hours), 935, true) : '';
  return `${head(s.title)}<div class="heat-figure">
    <div class="heat-hours"${A('up', 330)}>${ticks.map(h => `<span>${h}</span>`).join('')}</div>
    <div class="heat-grid">${rows}</div>${total}
  </div>${facts(s.entries)}${note(s.note)}`;
};

T.results = s => `${head(s.title)}${s.summary ? `<p class="summary"${A('up', 285)}>${esc(s.summary)}</p>` : ''}
  ${s.hiddenDetails ? empty(L.exportHidden) : facts(s.entries)}${note(s.note)}`;

T.dna = s => `${head(s.title)}${s.hiddenDetails ? empty(L.exportHidden) :
  `<ul class="dna-list">${s.entries.map((row, i) => {
    const level = Math.round(row.share * 20);
    return `<li${A('up', 330 + i * 85)}><strong>${esc(row.title)}</strong><b>${esc(row.value)}</b>
      <span class="dna-bar" aria-hidden="true">${'█'.repeat(level)}<i>${'·'.repeat(20 - level)}</i></span>
      <small>${fmt(row.count)} ${esc(s.calls)}</small></li>`;
  }).join('')}</ul>`}${note(s.note)}`;

T.paths = s => `${head(s.title)}${facts(s.entries)}${note(s.note)}`;

const ratioBlock = row => row ? `<div class="profile-ratio"${A('up', 740)}>
  <b>${esc(row.value)}</b><span>${esc(row.title)}</span></div>` : '';

T.funnel = s => `${head(s.title)}
  <ol class="funnel-steps">${s.entries.map((row, i) => `<li${A('up', 345 + i * 125)}>
    <b>${esc(row.value)}</b><span>${esc(row.title)}</span>
  </li>`).join('')}</ol>${ratioBlock(s.ratio)}${note(s.note)}`;

T['month-map'] = s => {
  const months = L.monthNames.split(' ');
  const max = Math.max(1, ...s.values);
  return `${head(s.title)}<dl class="month-map">${s.values.map((value, i) =>
    `<div class="month-cell${value === null ? ' missing' : ''}"${A('up', 345 + i * 40)}>
      <dt>${months[i]}</dt><dd>${value === null ? `<span aria-label="${L.missing}">·</span>` : fmt(value)}</dd>
      <span class="month-level" style="--level:${(value ?? 0) / max}" aria-hidden="true"></span>
    </div>`).join('')}</dl>${note(s.note)}`;
};

const register = (columns, rows, cls = '') => `<table class="register ${cls}">
  <thead><tr>${columns.map(label => `<th scope="col">${esc(label)}</th>`).join('')}</tr></thead>
  <tbody>${rows.join('')}</tbody></table>`;
T.register = s => `${head(s.title)}<div class="register-stack"${A('up', 360)}>
  ${s.entries.length ? register(s.columns.slice(0, 2), s.entries.map(row =>
    `<tr><th scope="row">${esc(row.title)}</th><td>${esc(row.value)}</td></tr>`), 'register-totals') : ''}
  ${s.decisions.length ? register(s.columns.slice(2), s.decisions.map(row =>
    `<tr><td>${row.date ? `<time datetime="${esc(row.date)}">${esc(row.date)}</time>` : '·'}</td>
      <td>${esc(row.label)}</td></tr>`), 'register-log') : ''}
  ${s.hiddenDetails && !s.entries.length ? empty(L.exportHidden) : ''}
  </div>${ratioBlock(s.ratio)}${note(s.note)}`;

T.decision = s => `${head(s.title)}${s.label ?
  `<div class="decision-line"${A('up', 400)}>
    ${s.date ? `<time datetime="${esc(s.date)}">${esc(s.date)}</time>` : ''}
    <p>${esc(s.label)}</p></div>` : empty(L.exportHidden)}`;

T.groups = s => `${head(s.title)}<div class="work-groups">
  ${s.groups.map(([label, entries], i) => `<section class="work-group"${A('up', 350 + i * 110)}>
    <h3>${esc(label)}</h3>${entries.length ? facts(entries) : `<p class="quiet">${esc(data.noData)}</p>`}
  </section>`).join('')}</div>${note(s.note)}`;

T.quarters = s => `${head(s.title)}<div class="quarter-wrap">${s.rows.map((row, i) =>
  `<section class="quarter"${A('up', 330 + i * 180)}><div><h3>${esc(row.title)}</h3><span>${esc(row.period)}</span></div>
    ${row.stats.length ? stats(row.stats, 400 + i * 180) : `<p class="quiet">${esc(data.noData)}</p>`}</section>`).join('')}</div>${note(s.note)}`;

T.persona = s => `<p class="eyebrow"${A('up', 180)}>${esc(s.title)}</p>
  ${head(s.head)}${portrait(s.art)}<p class="summary"${A('up', 300)}>${esc(s.text)}</p>
  ${facts(s.entries)}${note(s.note)}`;

T.memory = s => `${head(s.title)}${s.cards.length ? `<div class="memory-stack" data-rows="${s.cards.length}">${s.cards.map((card, i) =>
  `<section class="memory-item"${A('up', 330 + i * 100)}><h3>${esc(card.title)}</h3>
    ${card.kind === 'quote' ? `<blockquote>«${esc(card.text)}»</blockquote>` : `<p>${esc(card.text)}</p>`}</section>`).join('')}</div>`
  : `<p class="reflection"${A('up', 360)}>${esc(s.text)}</p>${art(s.art, 'echo-art')}${note(s.note)}`}`;

T.share = s => `${metainfo(s)}
  ${portrait(s.art)}
  <div class="share-person"${A('up', 450)}><h2 style="--name-size:${nameSize(s.name)}px">${esc(s.name)}</h2>${s.persona ? `<p>${esc(s.persona)}</p>` : ''}</div>
  ${s.stats.length ? stats(s.stats, 590) : ''}<button class="card-button" data-share type="button"${A('up', 770)}>${esc(s.cta)} <span aria-hidden="true">↑</span></button>`;

T.next = s => `${head(s.title)}<p class="reflection"${A('up', 340)}>${esc(s.text)}</p>${art(s.art, 'echo-art')}
  <div class="show-yours"><strong>${L.showYours}</strong><div><button type="button" data-set-download>${L.setDownload}</button><button type="button" data-set-copy>${L.setCopy}</button><a href="${esc(data.shareUrl)}" target="_blank" rel="noopener noreferrer">${L.comments}</a></div></div><ul class="next-links">${s.items.map((item, i) =>
    `<li${A('up', 500 + i * 130)}><a href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">
      <span>${esc(item.title)}</span><span>${esc(item.date)} ↗</span></a></li>`).join('')}</ul>`;

function slideHTML(s, i, n) {
  const classes = `slide th-${data.style} t-${s.type}`;
  const final = s.id === 'share' || s.id === 'next';
  const credit = final ? data.finalCredit : data.credit;
  return `<section class="${classes}" data-id="${esc(s.id)}" aria-label="${esc(s.title)}">
    <div class="guides" aria-hidden="true"><i></i><i></i></div>
    ${usesGlyphs ? numberBackdrop(s) : ''}
    <header class="chrome" aria-hidden="true">
      <div class="slide-dots">${Array.from({ length: n }, (_, j) => `<i${i === j ? ' class="current"' : ''}></i>`).join('')}</div>
      <span>${nn(i + 1)} / ${nn(n)}</span>
    </header>
    <div class="body">${T[s.type](s)}</div>
    ${credit ? `<div class="wrapped-credit">${final ? `<img alt="" width="17" height="17" src="${data.logo}">` : ''}${esc(credit)}</div>` : ''}
  </section>`;
}
function render() {
  const n = data.slides.length;
  deckEl.innerHTML = data.slides.map((s, i) => slideHTML(s, i, n)).join('');
  els = [...deckEl.children];
  els.forEach(el => { el.inert = true; });
  rail.innerHTML = data.slides.map((s, i) => `<button type="button" data-i="${i}"><span>${nn(i + 1)}</span><span>${esc(s.title)}</span></button>`).join('');
}

function fitBoard() {
  const rows = Math.ceil(data.slides.length / 7);
  if (rows > 2) board.style.setProperty('--board-ratio', 7 * 9 / 16 / rows);
  const width = board.firstElementChild?.getBoundingClientRect().width;
  if (width) board.style.setProperty('--board-scale', width / 450);
}

function showView() {
  const showBoard = desktop.matches && !PNG && preferredView === 'board';
  if (showBoard) {
    if (!board.children.length) {
      const n = data.slides.length;
      board.innerHTML = data.slides.map((s, i) => `<div class="board-tile">
        <div class="board-frame" aria-hidden="true" inert>${slideHTML(s, i, n)}</div>
        <button type="button" data-i="${i}" aria-label="${esc(i === 0 ? s.name : s.title)}"></button>
      </div>`).join('');
    }
    if (!bootScreen.hidden) $('#boot-silent').click();
    clearMovement();
    gesture = null;
    timers.forEach(clearTimeout);
    timers = [];
    sound.clear();
  }
  document.body.classList.toggle('board-view', showBoard);
  board.hidden = !showBoard;
  vp.hidden = showBoard;
  save.hidden = showBoard;
  viewToggle.hidden = !desktop.matches || PNG;
  viewToggle.textContent = showBoard ? L.deck : L.board;
  if (showBoard) fitBoard();
  else {
    fit();
    if (cur >= 0) updateControls();
  }
}

function setView(view, index) {
  preferredView = view;
  try {
    const url = new URL(location.href);
    url.searchParams.set('view', view);
    if (index !== undefined) url.hash = 's=' + (index + 1);
    history.replaceState(null, '', url);
  } catch {}
  showView();
}

function clearMovement() {
  animations.forEach(animation => animation.cancel());
  moving.forEach(el => {
    el.classList.remove('adjacent');
    el.style.removeProperty('transform');
  });
  moving = [];
  animations = [];
}

const shift = x => `translateX(${x}px)`;

function place(current, adjacent, edge, offset) {
  moving = adjacent ? [current, adjacent] : [current];
  current.style.transform = shift(offset);
  if (adjacent) {
    adjacent.classList.add('adjacent');
    adjacent.style.transform = shift(offset + edge);
  }
}

function settle(current, adjacent, edge, from, to) {
  place(current, adjacent, edge, to);
  const style = getComputedStyle(vp);
  const turn = parseFloat(style.getPropertyValue('--turn'));
  const duration = Math.max(170, turn * Math.abs(to - from) / deckEl.offsetWidth);
  const easing = style.getPropertyValue('--ease').trim();
  animations = moving.map((el, i) => {
    const base = i ? edge : 0;
    return el.animate([{transform: shift(from + base)}, {transform: shift(to + base)}],
      {duration, easing, fill: 'both'});
  });
  const first = animations[0];
  first.finished.then(() => {
    if (animations[0] === first) clearMovement();
  }, () => {});
}

function go(index, {user = false, offset = 0, animate = true} = {}) {
  const i = Math.max(0, Math.min(els.length - 1, index));
  if (i === cur) return;
  clearMovement();
  gesture = null;
  const previous = els[cur], card = els[i], s = data.slides[i];
  const direction = Math.sign(i - cur);
  cur = i;
  if (previous) {
    previous.inert = true;
    previous.classList.remove('cur');
  }
  card.inert = false;
  card.classList.add('cur');
  timers.forEach(clearTimeout);
  timers = [];
  sound.clear();
  if (previous && animate && !still()) {
    const edge = direction * deckEl.offsetWidth;
    // The incoming card is now current; the outgoing card remains visible during the turn.
    previous.classList.add('adjacent');
    settle(card, previous, -edge, offset + edge, 0);
    if (sound.enabled) {
      sound.cue(direction < 0 ? 'paper' : 'tear');
      slideCues(card, s.type, i === els.length - 1, (ms, fn) => timers.push(setTimeout(fn, ms)), sound.cue);
    }
  }
  if (user) {
    try { history.replaceState(null, '', '#s=' + (i + 1)); } catch {}
  }
  updateControls();
}

function swipeFeedback() {
  if (still()) return;
  if (typeof navigator.vibrate === 'function') navigator.vibrate(8);
  else if (/iPhone/.test(navigator.userAgent)) $('#swipe-feedback-label').click();
}

function wireSwipe() {
  const interactive = 'a,button,input,label,select,textarea';
  const reset = () => {
    if (!gesture) return;
    const {adjacent, edge, offset} = gesture;
    gesture = null;
    clearMovement();
    if (offset && !still()) settle(els[cur], adjacent, edge, offset, 0);
  };
  vp.addEventListener('pointerdown', event => {
    if (!bootScreen.hidden || !event.isPrimary || event.button !== 0 || event.target.closest(interactive)) return;
    clearMovement();
    gesture = {id: event.pointerId, x: event.clientX, y: event.clientY,
      width: vp.clientWidth, time: event.timeStamp, axis: '', offset: 0, edge: 0, adjacent: null};
    vp.setPointerCapture(event.pointerId);
  });
  vp.addEventListener('pointermove', event => {
    if (gesture?.id !== event.pointerId) return;
    const dx = event.clientX - gesture.x, dy = event.clientY - gesture.y;
    if (!gesture.axis && Math.max(Math.abs(dx), Math.abs(dy)) >= 8) {
      gesture.axis = Math.abs(dx) > Math.abs(dy) ? 'x' : 'y';
    }
    if (gesture.axis !== 'x' || still()) return;
    const direction = dx <= 0 ? 1 : -1;
    const adjacent = els[cur + direction];
    const edge = direction * deckEl.offsetWidth;
    const drag = Math.max(-1, Math.min(1, dx / gesture.width)) * deckEl.offsetWidth;
    const offset = adjacent ? drag : drag * .21;
    if (gesture.adjacent && gesture.adjacent !== adjacent) clearMovement();
    Object.assign(gesture, {adjacent, edge, offset});
    place(els[cur], adjacent, edge, offset);
  });
  vp.addEventListener('pointerup', event => {
    if (gesture?.id !== event.pointerId) return;
    const {x, y, width, time, axis, offset} = gesture;
    const dx = event.clientX - x, dy = event.clientY - y;
    const direction = dx < 0 ? 1 : -1;
    const threshold = event.timeStamp - time < 260 ? 36 : width * .23;
    if (axis !== 'y' && Math.abs(dx) >= threshold && Math.abs(dx) > Math.abs(dy) && els[cur + direction]) {
      swipeFeedback();
      go(cur + direction, {user: true, offset});
    } else if (Math.abs(dx) < 8 && Math.abs(dy) < 8 && !axis) {
      gesture = null;
      const bounds = vp.getBoundingClientRect();
      go(cur + ((event.clientX - bounds.left) / bounds.width < .3 ? -1 : 1), {user: true});
    } else reset();
  });
  for (const type of ['pointercancel', 'lostpointercapture']) {
    vp.addEventListener(type, event => { if (gesture?.id === event.pointerId) reset(); });
  }
  reducedMotion.addEventListener('change', () => {
    if (still()) clearMovement();
    document.documentElement.classList.toggle('still', still());
  });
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
  go(index);
  if (cur === 0) els[0].classList.add('is-opening');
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
  viewToggle.onclick = () => {
    if (board.hidden) {
      setView('board');
      board.querySelector(`[data-i="${cur}"]`)?.focus({preventScroll: true});
    } else {
      setView('deck');
    }
  };
  board.onclick = event => {
    const tile = event.target.closest('[data-i]');
    if (!tile) return;
    const index = Number(tile.dataset.i);
    go(index, {animate: false});
    setView('deck', index);
    vp.focus({preventScroll: true});
  };
  save.onclick = () => window.exportCards?.one(cur);
  soundButton.onclick = () => {
    sound.setEnabled(!sound.enabled);
    updateSound();
    if (sound.enabled) sound.cue('tap');
  };
  addEventListener('keydown', event => {
    if (!board.hidden || !bootScreen.hidden || event.target.closest('dialog,input,textarea,select,[contenteditable]')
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
  wireSwipe();
  new ResizeObserver(() => board.hidden ? fit() : fitBoard()).observe(stage);
  desktop.addEventListener('change', showView);
}

async function boot() {
  document.body.classList.toggle('png', PNG);
  document.body.classList.add(data.style);
  document.documentElement.classList.toggle('still', still());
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
  board.setAttribute('aria-label', L.board);
  board.setAttribute('role', 'group');
  $('#controls').setAttribute('aria-label', L.nav);
  $('#coverage summary').textContent = L.coverage;
  $('#coverage p').textContent = data.coverage.summary;
  $('#coverage ul').innerHTML = data.coverage.details.map(item => `<li>${esc(item)}</li>`).join('');
  render(); wire(); showView();
  if (!board.hidden) {
    sound.setEnabled(false, false);
    updateSound();
  }
  const screen = Number(screenParam || 1);
  startPresentation(Number.isFinite(screen) ? Math.trunc(screen) - 1 : 0);
  await document.fonts.ready;
  window.wrappedReady = true;
}
boot();
