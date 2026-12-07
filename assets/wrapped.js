/* AI Mindset Wrapped · карточка 9:16 (450×800), локальные данные, наклейки и счётчики.
   ?s=N – экран · ?still=1 – финальный кадр · ?png=1 – только карточка */
const Q = new URLSearchParams(location.search);
const DECK = 'aim', PUBLIC = false;
const STILL = Q.has('still') || Q.has('png'), PNG = Q.has('png') || Q.has('card');
const IN_TELEGRAM = false;
const locale = {
  ru: {save:'PNG текущей', list:'Лист', sound:'Звук', coverage:'Покрытие', source:'Источник', nav:'Навигация', screens:'Экраны', prev:'Назад', next:'Вперёд', title:'Выгрузка карточек', hint:'Отметь карточки. Если Safari не создаёт картинку, открой файл в Chrome.', private:'Показать названия приватных проектов при выгрузке', all:'Выбрать все', zip:'Скачать ZIP', png:'PNG', busy:'Готовим изображения…', done:'Готово', empty:'Выбери хотя бы одну карточку', failed:'Не удалось создать PNG. Попробуй Chrome.', months:'По месяцам', missing:'нет данных', close:'Закрыть', monthNames:'янв фев мар апр май июн июл авг сен окт ноя дек'},
  en: {save:'Current PNG', list:'List', sound:'Sound', coverage:'Coverage', source:'Source', nav:'Navigation', screens:'Slides', prev:'Previous', next:'Next', title:'Export cards', hint:'Select cards. If Safari cannot create an image, open this file in Chrome.', private:'Show private project names in exports', all:'Select all', zip:'Download ZIP', png:'PNG', busy:'Creating images…', done:'Done', empty:'Select at least one card', failed:'Could not create PNG. Try Chrome.', months:'By month', missing:'no data', close:'Close', monthNames:'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'}
};
let L = locale.ru;
const monthNames = () => L.monthNames.split(' ');
const HOLD = {
  cover: 5000, note: 8500, versus: 7000, big: 5200, timeline: 8000, grid4: 6500,
  stairs: 6800, cloud: 6300, bars: 7000, hill: 9000, quotes: 8500, cta: 7500,
  shrink: 7200, tree: 8500, sign: 5700, metrics: 7500,
  harness: 9000, results: 8000, people: 7500, oborot: 8500
};
const THEME = { paper: '--white', ink: '--field' };
const $ = (s, r = document) => r.querySelector(s);
const deckEl = $('#deck'), vp = $('#vp'), stage = $('.stage'), rail = $('#rail');
const save = $('#save'), soundButton = $('#sound');
const sound = createSound(!STILL && !PNG && Q.get('sound') !== '0');
const exitTimers = new WeakMap();
let data, els = [], cur = -1, timers = [], playback = 0, panel = null, telegram = null;
let autoplay = Q.get('auto') === '1' && !PNG, autoTimer;


const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const md = s => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`(.+?)`/g, '<code>$1</code>').replace(/\n/g, '<br>');
const fmt = (v, f) => f === 'raw' ? String(v) : String(v).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
const nn = n => String(n).padStart(2, '0');
const A = (k, d = 0, more = '') => ` data-a="${k}" style="--d:${d}ms;${more}"`;
const cnt = (v, d, f) => typeof v === 'number'
  ? ` data-count="${v}" data-d="${d}"${f ? ` data-fmt="${f}"` : ''}>${STILL ? fmt(v, f) : '0'}`
  : `>${md(v)}`;
const stk = (list = [], base = 0, step = 170) => list.map((s, i) =>
  `<span class="stk stk-${s.style || 'ink'}"${A('slap', base + i * step, `--r:${s.rot || 0}deg;left:${s.x}px;top:${s.y}px;${s.w ? `width:${s.w}px;` : ''}`)}>${md(s.text)}</span>`).join('');
const words = (t, base, step) => {
  let bold = false, i = 0;
  return String(t).split(/(\s+)/).map(w => {
    if (/^\s+$/.test(w)) return w;
    let open = w.startsWith('**'), x = w.replace(/\*\*/g, '');
    if (open) bold = true;
    const h = `<span class="w" style="--d:${base + (i++) * step}ms">${bold ? `<b>${esc(x)}</b>` : esc(x)}</span>`;
    if (w.endsWith('**') && w.length > 2) bold = false;
    return h;
  }).join('');
};
const wc = t => String(t).split(/\s+/).filter(Boolean).length;
const logo = (cls, animation = '') => `<span class="aim-logo ${cls}" aria-hidden="true"${animation}></span>`;
const pre = (rows, cls, start, step, cues) => `<pre class="code-art ${cls}" aria-hidden="true">${rows.map((row, i) =>
  `<span${A('wipe', start + i * step)}${cues && i % cues === 0 ? ' data-art-cue' : ''}>${esc(row)}</span>`).join('')}</pre>`;
const head = (s, kicker = '') => `${kicker ? `<div class="kick"${A('up', 160)}>${md(kicker)}</div>` : ''}
  <h2 class="h2 art-title"${A('up', 240)}>${md(s.head)}</h2>`;
const stats = (items, base) => `<dl class="art-stats">${items.map(([value, label], i) =>
  `<div${A('up', base + i * 120)}><dt>${esc(label)}</dt><dd${cnt(value, base + i * 120 + 100)}</dd></div>`).join('')}</dl>`;
const chart = (s, height, start) => {
  const peaks = columns(s.values, s.glyph, height);
  const max = Math.max(0, ...s.values.filter(value => value != null));
  const accent = max ? s.values.indexOf(max) : -1;
  const months = monthNames();
  return `<div class="glyph-chart" role="list" aria-label="${L.months}">${peaks.map((col, i) =>
    `<div class="glyph-column${i === accent ? ' peak' : ''}" role="listitem" aria-label="${months[i]}: ${s.values[i] ?? L.missing}"${A('grow', start + i * 55)}>
      <pre aria-hidden="true">${esc(col.join('\n'))}</pre><span aria-hidden="true">${months[i]}</span><b aria-hidden="true">${s.values[i] == null ? '·' : fmt(s.values[i])}</b>
    </div>`).join('')}</div>`;
};
const deckLink = href => PUBLIC && /^(\.\/|\?deck=naming)$/.test(href)
  ? `${href}${href.includes('?') ? '&' : '?'}cut=public` : href;

/* типы экранов */
const T = {};
T.cover = s => `
  ${logo('cover-logo', A('wipe', 250))}
  ${stk(s.stickers, 1000)}
  <div class="cv">
    <div class="kick cv-kick"${A('up', 500)}>${md(s.kicker)}</div>
    <h1 class="cv-title"${A('up', 650)}>${md(s.head)}</h1>
    <div class="cv-sub"${A('up', 850)}>${md(s.sub)}</div>
  </div>
  <button class="cta-btn" data-next${A('up', 1500)}>${esc(s.cta)} <span>→</span></button>`;

T.note = s => {
  const end = 500 + wc(s.text) * 32;
  return `<div class="nt">
    <div class="kick"${A('up', 250)}>${md(s.kicker)}</div>
    <p class="nt-text">${words(s.text, 500, 32)}</p>
    <div class="nt-sign"${A('up', end + 150)}>${md(s.sign)}
      <svg viewBox="0 0 200 16" preserveAspectRatio="none"><path pathLength="1" data-draw style="--d:${end + 450}ms" d="M2 11 C 40 3, 80 15, 120 7 S 180 5, 198 10"/></svg></div>
  </div>${stk(s.stickers, end + 700)}`;
};

T.versus = s => {
  const na = s.a.items.length, t1 = 350 + na * 120, t2 = t1 + 500;
  const row = (r, i, big, base) => `<div class="vs-row${big ? ' big' : ''}"${A(big ? 'right' : 'left', base + i * (big ? 200 : 120))}>
      <b${typeof r[0] === 'number' ? cnt(r[0], base + i * 200 + 150, r[2]) : `>${esc(r[0])}`}</b><span>${md(r[1])}</span></div>`;
  return `<div class="vs${s.mono ? ' vs-mono' : ''}">
    <div class="vs-a"><div class="kick"${A('up', 250)}>${md(s.a.label)}</div>
      ${s.a.items.map((r, i) => row(r, i, false, 350)).join('')}
      ${s.a.stamp ? `<span class="stamp"${A('stamp', t1 + 150, '--r:-9deg')}>${esc(s.a.stamp)}</span>` : ''}</div>
    <svg class="vs-arrow" viewBox="0 0 34 64"><path pathLength="1" data-draw style="--d:${t1 + 350}ms" d="M17 2 V58 M6 46 L17 60 L28 46"/></svg>
    <div class="vs-b"><div class="kick"${A('up', t2)}>${md(s.b.label)}</div>
      ${s.b.items.map((r, i) => row(r, i, true, t2 + 150)).join('')}</div>
    ${s.caption ? `<p class="cap vs-cap"${A('up', t2 + 200 + s.b.items.length * 200 + 300)}>${md(s.caption)}</p>` : ''}
  </div>`;
};

T.big = s => `<div class="bn">
    <div class="kick"${A('up', 250)}>${md(s.kicker)}</div>
    <div class="huge${typeof s.num === 'number' ? '' : ' txt'}"${A('up', 350, typeof s.num === 'number' ? `--fs:${Math.min(232, Math.floor((378 - (s.unit ? 10 + 16 * s.unit.length : 0)) / (fmt(s.num, s.fmt).length * .6)))}px` : '')}><span${cnt(s.num, 450, s.fmt)}</span>${s.unit ? `<small>${md(s.unit)}</small>` : ''}</div>
    <p class="big-text"${A('up', 1250)}>${md(s.text)}</p>
    ${s.small ? `<p class="small"${A('up', 1550)}>${md(s.small)}</p>` : ''}
  </div>${stk(s.stickers, 1700)}`;

T.timeline = s => {
  const months = monthNames();
  const rows = months.map((month, i) => {
    const entries = s.items.filter(item => item.m === i + 1);
    const line = entries.map(({code, day}) => `{${code}${day ? `:${day}` : ''}}`).join(' ++ ');
    return `<span${A('wipe', 410 + i * 84)} data-art-cue title="${esc(entries.map(item => item.src).join(' · '))}">${month} ${i === months.length - 1 ? '└' : '├'}${entries.length ? '──' : '··'} ${esc(line || '·')}</span>`;
  });
  return `${head(s, s.kicker)}
    <pre class="code-art lab-reel">${rows.join('')}</pre>
    <p class="art-note"${A('up', 1590)}>${md(s.caption)}</p>`;
};

T.grid4 = s => `<div class="kick"${A('up', 200)}>${md(s.kicker)}</div>
  <div class="g4">${s.cards.map((c, i) => `<div class="g4-c${c.accent ? ' acc' : ''}"${A('flip', 350 + i * 170)}>
    <span>${esc(c.code)}</span><b>${esc(c.word)}</b><em>${esc(c.when)}</em><p>${md(c.line)}</p>${c.num ? `<i>${md(c.num)}</i>` : ''}</div>`).join('')}</div>
  ${s.caption ? `<p class="cap g4-cap"${A('up', 1250)}>${md(s.caption)}</p>` : ''}`;

T.stairs = s => `<div class="kick"${A('up', 200)}>${md(s.kicker)}</div>
  <h2 class="h2"${A('up', 330)}>${md(s.head)}</h2>
  <div class="st">${s.steps.map((st, i) => `<div class="st-col">
    <div class="st-lab"${A('up', 750 + i * 230)}><b>${esc(st.code)}</b><span>${esc(st.when)}</span></div>
    <i class="st-bar${st.accent ? ' acc' : ''}" style="height:${st.h}px;--d:${600 + i * 230}ms" data-a="grow"></i>
    <p class="st-note"${A('fade', 900 + i * 230)}>${md(st.note || '')}</p></div>`).join('')}</div>
  <p class="cap st-cap"${A('up', 1700)}>${md(s.caption)}</p>`;

T.cloud = s => `<div class="kick cl-title"${A('up', 200)}>${md(s.kicker)}</div>
  ${s.head ? `<h2 class="h2 cl-title"${A('up', 330)}>${md(s.head)}</h2>` : ''}
  ${stk(s.stickers, 600, s.step || 150)}
  ${s.caption ? `<p class="cap cl-cap"${A('up', 650 + (s.stickers || []).length * (s.step || 150) + 200)}>${md(s.caption)}</p>` : ''}`;

T.bars = s => {
  const max = Math.max(...s.bars.map(b => b[1])), H = 260;
  return `<div class="kick"${A('up', 200)}>${md(s.kicker)}</div>
  <div class="bars-big"${A('up', 300)}><b${cnt(s.big, 400)}</b><span>${md(s.bigLabel)}</span></div>
  <div class="bars">${s.bars.map((b, i) => `<div class="bar-col">
    <span class="bar-v"${A('fade', 800 + i * 110)}>${fmt(b[1])}</span>
    <i class="bar${b[1] === max ? ' acc' : ''}" style="height:${Math.max(3, Math.round(b[1] / max * H))}px;--d:${550 + i * 110}ms" data-a="grow"></i>
    <span class="bar-l">${esc(b[0])}</span></div>`).join('')}</div>
  <p class="cap bars-cap"${A('up', 1500)}>${md(s.caption)}</p>
  ${s.note ? `<p class="bars-note"${A('up', 1700)}>${md(s.note)}</p>` : ''}`;
};

T.hill = s => {
  const tf = 1000 + s.formula.length * 170, tx = tf + 250, ts = tx + (s.example || '').length * 22 + 300;
  return `${stk(s.tag ? [s.tag] : [], 300)}
  <div class="kick${s.tag ? ' hl-kick' : ''}"${A('up', 450)}>${md(s.kicker)}</div>
  <h2 class="hill-title"${A('up', 600)}>${md(s.head)}</h2>
  <div class="formula">${s.formula.map((f, i) => `<span class="tok${f.acc ? ' acc' : ''}"${A('drop', 1000 + i * 170, `--r:${i % 2 ? 2.5 : -2.5}deg`)}>${esc(f.t)}</span>`).join('')}</div>
  ${s.example ? `<div class="hill-ex" data-type="${esc(s.example)}" data-d="${tx}"></div>` : ''}
  ${s.files?.length ? pre(filenameHill(s.files), 'file-hill', tx, 110, 2) : ''}
  ${s.stats && s.stats.length ? `<div class="hill-stats">${s.stats.map((r, i) => `<div${A('up', ts + i * 160)}><b${cnt(r[0], ts + i * 160, r[2])}</b><span>${md(r[1])}</span></div>`).join('')}</div>` : ''}
  ${s.link ? `<a class="hill-link" href="${esc(deckLink(s.link.href))}"${A('up', ts + 500)}>${esc(s.link.text)} →</a>` : ''}`;
};

T.quotes = s => `<div class="kick"${A('up', 200)}>${md(s.kicker)}</div>
  <div class="qs">${s.items.map((q, i) => `<figure class="q${q.accent ? ' acc' : ''}"${A('drop', 400 + i * 650, `--r:${[-2, 1.6, -1.2][i % 3]}deg`)}>
    <blockquote>${md(q.text)}</blockquote><figcaption>${md(q.who)}</figcaption></figure>`).join('')}</div>`;

T.cta = s => `<div class="kick"${A('up', 200)}>${md(s.kicker)}</div>
  ${logo('finish-logo', A('wipe', 370))}
  <h2 class="cta-title"${A('up', 320)}>${md(s.head)}</h2>
  <div class="tix">${s.items.map((t, i) => {
    const inner = `<span>${esc(t.when)}</span><b>${md(t.what)}</b><em>${esc(t.host || '')}</em>`;
    return t.url ? `<a class="tix-i" href="${esc(deckLink(t.url))}"${/^https?:/.test(t.url) ? ' target="_blank" rel="noopener"' : ''}${A('right', 650 + i * 190)}>${inner}</a>`
      : `<div class="tix-i"${A('right', 650 + i * 190)}>${inner}</div>`;
  }).join('')}</div>
  <p class="cap tix-cap"${A('up', 700 + s.items.length * 190 + 250)}>${md(s.caption)}</p>`;

T.shrink = s => {
  const ws = s.long.split(' '), t = 1100 + ws.length * 70;
  return `<div class="kick"${A('up', 200)}>${md(s.kicker)}</div>
  <p class="sh-long"${A('fade', 350)}>${ws.map((w, i) => `<span class="${s.keep.includes(i) ? 'keep' : 'drop'}" style="--d:${1100 + i * 70}ms">${esc(w)}</span>`).join(' ')}</p>
  <div class="sh-res"${A('up', t + 200)}>${md(s.result)}</div>
  <p class="cap"${A('up', t + 600)}>${md(s.caption)}</p>`;
};

T.tree = s => {
  const t1 = s.t1 || 1700, tq = t1 + 700, tb = tq + s.query.length * 70 + 300;
  return `<div class="kick"${A('up', 200)}>${md(s.kicker)}</div>
  <div class="tr-box"${A('up', 250)}>
    <div class="tr-tree" data-t="${t1}">${s.tree.map((l, i) => `<div class="tr-l" style="--ind:${l[0]};--d:${350 + i * 110}ms" data-a="left">${esc(l[1])}</div>`).join('')}</div>
    <i class="tr-bar" data-t="${tb}" style="--y:${s.hit}"></i>
    <div class="tr-flat" data-t="${t1 + 150}">
      <div class="tr-q"><span>&gt;</span><span data-type="${esc(s.query)}" data-d="${tq}" data-step="70"></span><i class="caret"></i></div>
      ${s.flat.map((f, i) => `<div class="tr-f" style="--d:${i * 80}ms">${esc(f)}</div>`).join('')}
    </div>
  </div>
  <p class="cap tr-cap"${A('up', tb + 400)}>${md(s.caption)}</p>`;
};

T.sign = s => `${head(s)}
  ${pre(logoRows, 'code-sign', 380, 47, 5)}`;

T.metrics = s => `${head(s)}
  <div class="art-score"${A('up', 340)}><b${cnt(s.value, 440)}</b><p>${md(s.label)}</p></div>
  ${s.stats ? stats(s.stats, 940) : ''}
  ${chart(s, 13, 1180)}
  <p class="art-note"${A('up', 1880)}>${md(s.note)}</p>`;

T.heat = s => {
  const values = s.heat.flat().map(Number), max = Math.max(1, ...values);
  return `${head(s, s.kicker)}<div class="heat-hours">${[0, 6, 12, 18, 23].map(n => `<span>${n}</span>`).join('')}</div><div class="heat-grid">${s.heat.map((row, i) => `<div class="heat-row"><b>${esc((s.days || [])[i] || i + 1)}</b><div>${row.map((v, h) => `<i title="${esc((s.days || [])[i] || i + 1)} ${h}:00 · ${esc(v)}" style="--heat:${Number(v) ? .15 + .85 * Number(v) / max : 0}"></i>`).join('')}</div></div>`).join('')}</div><p class="art-note">${md(s.caption || '')}</p>`;
};

T.harness = s => `${head(s)}
  ${stats(s.stats, 400)}
  ${chart(s, 5, 720)}
  <ol class="harness-tree">${s.entries.map((entry, i) => `<li${A('wipe', 1230 + i * 54)} data-art-cue title="${esc(entry.src)}">
    <span aria-hidden="true">${i === s.entries.length - 1 ? '└─' : '├─'}</span><b>${esc(entry.date)}</b><span>${esc(entry.title)}</span>
  </li>`).join('')}</ol>
  <p class="art-note"${A('up', 2050)}>${md(s.note)}</p>`;

T.results = s => `${head(s)}
  <ul class="facts">${s.entries.map(({title, value, text, src}, i) => `<li${A('up', 370 + i * 114)} title="${esc(src)}">
    <h3>${esc(title)}</h3><span>${value ? `<b>${esc(value)}</b> ` : ''}${esc(text)}</span>
  </li>`).join('')}</ul>
  <p class="art-note"${A('up', 1300)}>${md(s.note)}</p>`;

T.people = s => `${head(s)}
  <div class="art-score"${A('up', 340)}><b>${esc(s.value)}</b><p>${md(s.label)}</p></div>
  <div class="art-score places"${A('up', 690)}><b>${esc(s.places)}</b><p>${md(s.placesLabel)}</p></div>
  <p class="cap"${A('up', 1060)}>${md(s.text)}</p>
  <p class="art-note"${A('up', 1290)}>${md(s.note)}</p>`;

T.oborot = s => `${head(s)}
  <p class="cap"${A('up', 360)}>${md(s.text)}</p>
  <div class="oborot-cards">${s.entries.map((entry, i) => `<a class="oborot-card" href="${esc(entry.url)}" target="_blank" rel="noopener"${A('flip', 640 + i * 230)}>
    ${pre(cardDrawings[i], 'oborot-art', 820 + i * 230, 48, 3)}
    <h3>${esc(entry.title)}</h3><p>${md(entry.text)}</p><span aria-hidden="true">→</span>
  </a>`).join('')}</div>`;

/* сборка */
function bgRows(s) {
  if (!s.bg) return '';
  const rows = Array.from({ length: s.bgRows || 5 }, (_, i) => s.bg[i % s.bg.length]);
  return `<div class="bgtype" aria-hidden="true">${rows.map((w, i) => {
    const line = Array(6).fill(w).join(' · ');
    return `<div class="r" style="--from:${i % 2 ? 40 : -40}%;--d:${80 + i * 110}ms;--sp:${70 + i * 9}s"><span>${esc(line)} · ${esc(line)} · </span></div>`;
  }).join('')}</div>`;
}
function pieces(s) {
  const p = (s.pieces || []).slice(-3);
  return p.length ? `<div class="pcs">${p.map((x, i) => `<div class="pc" style="--r:${[-2, 1.5, -1][i]}deg">${md(x.text)}<span>${esc(x.who)}${x.acceptedBy ? ' · принял ' + esc(x.acceptedBy) : ''}</span></div>`).join('')}</div>` : '';
}
function slideHTML(s, i, n) {
  const body = (T[s.type] || (() => `<p class="cap">нет типа ${esc(s.type)}</p>`))(s);
  return `<section class="slide th-${s.theme || 'paper'} t-${s.type}" data-id="${esc(s.id)}" aria-label="${esc(s.title || s.id)}">
    ${bgRows(s)}<div class="guides"><i></i><i></i></div><div class="crease"></div>
    <header class="chrome"><b>${logo('header-logo')}${esc(data.brand || 'AI Mindset')}</b><span>${esc(data.label || '')} · ${nn(i + 1)} / ${nn(n)}</span></header>
    <div class="slide-dots" aria-hidden="true">${Array.from({ length: n }, (_, j) => `<i${i === j ? ' class="current"' : ''}></i>`).join('')}</div>
    <div class="body">${body}</div>
    ${PUBLIC ? '' : pieces(s)}
    ${s.src ? `<p class="src">${md(s.src)}</p>` : ''}
    ${data.links ? `<div class="wrapped-credit">${esc(data.links)}</div>` : ''}
  </section>`;
}
function render() {
  const n = data.slides.length;
  deckEl.innerHTML = data.slides.map((s, i) => slideHTML(s, i, n)).join('');
  els = [...deckEl.querySelectorAll('.slide')];
  rail.innerHTML = data.slides.map((s, i) => `<button type="button" data-i="${i}"><span>${nn(i + 1)}</span><span>${esc(s.title || s.id)}</span></button>`).join('');
}
function jag() {
  let p = [], x = 0;
  while (x < 100) { p.push(`${x.toFixed(1)}% ${(2 + Math.random() * 12).toFixed(1)}px`); x += 1.2 + Math.random() * 2.6; }
  p.push('100% 6px', '100% 100%', '0 100%');
  deckEl.style.setProperty('--jag', `polygon(${p.join(',')})`);
}

function zig() {  /* зубчатый край бирок: полигон по реальному размеру */
  deckEl.querySelectorAll('.stk-tag').forEach(el => {
    const w = el.offsetWidth, h = el.offsetHeight, z = 7, n = Math.max(4, Math.round(h / 8)), p = [];
    for (let i = 0; i <= n; i++) p.push(`${i % 2 ? z : 0}px ${(i * h / n).toFixed(1)}px`);
    for (let i = n; i >= 0; i--) p.push(`${w - (i % 2 ? z : 0)}px ${(i * h / n).toFixed(1)}px`);
    el.style.clipPath = `polygon(${p.join(',')})`;
  });
}

/* проигрывание */
const at = (ms, fn) => { if (STILL) return fn(); timers.push(setTimeout(fn, ms)); };
function reset(el) {
  el.classList.remove('on');
  el.querySelectorAll('[data-t]').forEach(n => n.classList.remove('go'));
  el.querySelectorAll('[data-count]').forEach(n => { n.textContent = STILL ? fmt(+n.dataset.count, n.dataset.fmt) : fmt(0, n.dataset.fmt); });
  el.querySelectorAll('[data-type]').forEach(n => { n.textContent = STILL ? n.dataset.type : ''; });
}
function play(el, sequence, s, final) {
  if (!STILL && (sound.available || IN_TELEGRAM)) {
    slideCues(el, s.type, final, at, (effect, i) => {
      sound.cue(effect, i);
      if (effect === 'slap') telegram?.impact('light');
    });
  }
  el.querySelectorAll('[data-count]').forEach(n => {
    const to = +n.dataset.count, f = n.dataset.fmt, dur = 1400;
    if (STILL) return;
    at(+n.dataset.d || 0, () => {
      const t0 = performance.now();
      const tick = now => {
        if (sequence !== playback) return;
        const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 4);
        n.textContent = fmt(Math.round(to * e), f);
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
  });
  el.querySelectorAll('[data-type]').forEach(n => {
    const txt = n.dataset.type, step = +(n.dataset.step || 22);
    if (STILL) return;
    for (let i = 1; i <= txt.length; i++) at((+n.dataset.d || 0) + i * step, () => { n.textContent = txt.slice(0, i); });
  });
  el.querySelectorAll('[data-t]').forEach(n => at(+n.dataset.t, () => n.classList.add('go')));
}
function url(i) {
  const q = new URLSearchParams(location.search);
  q.set('s', i + 1);
  if (DECK === 'aim') q.delete('deck');
  return '?' + q.toString() + location.hash;
}
function go(i, how = 'anim', byUser = false) {
  i = Math.max(0, Math.min(els.length - 1, i));
  if (i === cur) return;
  const sequence = ++playback;
  const dir = i > cur ? 1 : -1, prev = els[cur], next = els[i], s = data.slides[i];
  const animate = how === 'anim' && !STILL;
  timers.forEach(clearTimeout); timers = [];
  sound.clear();
  clearTimeout(exitTimers.get(next));
  cur = i;
  els.forEach(e => e.classList.remove('cur', 'in-unfold', 'in-tear', 'in-back'));
  if (prev) {
    if (animate) {
      prev.classList.add('prev', 'out');
      exitTimers.set(prev, setTimeout(() => {
        prev.classList.remove('prev', 'out');
        reset(prev);
      }, 820));
    } else { prev.classList.remove('prev', 'out'); reset(prev); }
  }
  next.classList.remove('prev', 'out');
  reset(next);
  next.classList.add('cur');
  if (animate) {
    const turn = dir < 0 ? 'in-back' : s.enter === 'tear' ? 'in-tear' : 'in-unfold';
    next.classList.add(turn);
    sound.cue(turn === 'in-tear' ? 'tear' : 'paper');
  }
  if (prev && (animate || byUser)) telegram?.impact('soft');
  void next.offsetWidth;
  const start = () => {
    if (sequence !== playback) return;
    next.classList.add('on');
    play(next, sequence, s, i === els.length - 1);
  };
  if (STILL) start();
  else requestAnimationFrame(() => requestAnimationFrame(start));
  if (byUser) {
    const address = location.protocol === 'file:' ? '#s=' + (i + 1) : url(i);
    history.replaceState(null, '', address);
  }
  updateControls(s);
  if (panel) panel.setSlide(s.id);
  syncTelegram();
  clearTimeout(autoTimer);
  if (autoplay && i < els.length - 1) autoTimer = setTimeout(() => go(i + 1), HOLD[s.type] || 6000);
}
function fit() {
  if (PNG) { vp.style.width = '450px'; vp.style.height = '800px'; deckEl.style.transform = 'none'; return; }
  const k = Math.min(1, stage.clientWidth / 450, stage.clientHeight / 800);
  vp.style.width = 450 * k + 'px'; vp.style.height = 800 * k + 'px';
  deckEl.style.transform = `scale(${k})`;
  revealCurrent();
}

function revealCurrent() {
  const active = rail.children[cur];
  if (!active || !rail.clientHeight) return;
  const row = active.getBoundingClientRect(), list = rail.getBoundingClientRect();
  if (row.top < list.top) rail.scrollTop -= list.top - row.top;
  if (row.bottom > list.bottom) rail.scrollTop += row.bottom - list.bottom;
}

function updateControls(s) {
  [...rail.children].forEach((item, i) => {
    if (i === cur) item.setAttribute('aria-current', 'true');
    else item.removeAttribute('aria-current');
  });
  revealCurrent();
  $('#position').textContent = `${nn(cur + 1)} / ${nn(els.length)}`;
  $('#prev').disabled = cur === 0;
  $('#next').disabled = cur === els.length - 1;
  $('#source').hidden = !s.src;
  $('#source-text').innerHTML = md(s.src);

}

function syncTelegram() {
  if (!telegram || cur < 0) return;
  const token = THEME[data.slides[cur].theme] || THEME.paper;
  const color = getComputedStyle(els[cur]).getPropertyValue(token).trim();
  telegram.setSlide(color, cur === 0, cur === els.length - 1);
}

/* ввод */
function stopAuto() {
  autoplay = false;
  clearTimeout(autoTimer);
  autoTimer = undefined;
}
function navigate(i) {
  stopAuto();
  if (cur >= 0) go(i, 'anim', true);
}
function updateSoundButton() {
  soundButton.setAttribute('aria-pressed', String(sound.enabled));
}
function wire() {
  $('#prev').onclick = () => navigate(cur - 1);
  $('#next').onclick = () => navigate(cur + 1);
  rail.onclick = e => {
    const row = e.target.closest('[data-i]');
    if (row) navigate(Number(row.dataset.i));
  };
  save.onclick = () => window.exportCards?.one(cur);
  soundButton.hidden = !sound.available;
  soundButton.onclick = () => { sound.toggle(); updateSoundButton(); };
  const armSound = e => {
    if (!e.isTrusted || e.target.closest?.('#sound')) return;
    sound.unlock();
    updateSoundButton();
  };
  if (sound.available) {
    for (const event of ['pointerup', 'keydown', 'click']) addEventListener(event, armSound, true);
  }
  addEventListener('pointerdown', stopAuto);
  addEventListener('keydown', e => {
    if (e.target.closest?.('dialog,input,textarea,select,[contenteditable]') || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.target.closest?.('a,button') && [' ', 'Enter'].includes(e.key)) return;
    if (['ArrowRight', ' ', 'Enter', 'PageDown'].includes(e.key)) { e.preventDefault(); navigate(cur + 1); }
    if (['ArrowLeft', 'PageUp'].includes(e.key)) { e.preventDefault(); navigate(cur - 1); }
  });
  deckEl.addEventListener('click', e => {
    if (e.target.closest('[data-next]')) navigate(cur + 1);
  });
  let start;
  deckEl.addEventListener('pointerdown', e => {
    if (e.isPrimary && e.button === 0 && !e.target.closest('a,button')) {
      start = { x: e.clientX, y: e.clientY, auto: autoplay && autoTimer != null };
    }
  });
  deckEl.addEventListener('pointerup', e => {
    if (!start || !e.isPrimary) return;
    const dx = e.clientX - start.x, dy = e.clientY - start.y, wasAuto = start.auto;
    start = null;
    if (e.target.closest('a,button')) return;
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) return navigate(cur + (dx < 0 ? 1 : -1));
    if (!wasAuto && Math.abs(dx) < 8 && Math.abs(dy) < 8) {
      const r = deckEl.getBoundingClientRect();
      navigate(cur + ((e.clientX - r.left) / r.width < 0.3 ? -1 : 1));
    }
  });
  deckEl.addEventListener('pointercancel', () => { start = null; });
  new ResizeObserver(fit).observe(stage);
}
async function boot() {
  if (PNG) document.body.classList.add('png');
  if (STILL) document.documentElement.classList.add('still');
  data = window.__WRAPPED__;
  if (!data || !Array.isArray(data.slides) || !data.slides.length) throw new Error('Missing wrapped data');
  L = locale[data.lang] || locale.ru;
  document.documentElement.lang = data.lang || 'ru';
  if (/^#[0-9a-f]{6}$/i.test(data.accent || '')) document.documentElement.style.setProperty('--red', data.accent);
  document.title = data.title || 'AI Mindset Wrapped';
  $('#save').textContent = L.save; $('#list-open').textContent = L.list; soundButton.textContent = L.sound;
  $('#prev').setAttribute('aria-label', L.prev); $('#next').setAttribute('aria-label', L.next);
  rail.setAttribute('aria-label', L.screens); $('.ctrl').setAttribute('aria-label', L.nav);
  $('#source h2').textContent = L.source;
  const coverage = data.coverage || {};
  $('#coverage summary').textContent = L.coverage;
  $('#coverage p').textContent = coverage.summary || '';
  $('#coverage ul').innerHTML = (coverage.details || []).map(x => `<li>${esc(x)}</li>`).join('');
  $('#coverage').hidden = !coverage.summary && !(coverage.details || []).length;
  render(); jag(); wire(); fit();
  document.fonts.ready.then(zig);
  const screen = Number(new URLSearchParams(location.hash.slice(1)).get('s') || Q.get('s') || 1);
  go(Number.isFinite(screen) ? Math.trunc(screen) - 1 : 0, 'none');
  await document.fonts.ready;
  window.wrappedReady = true;
}
boot().catch(e => { deckEl.innerHTML = `<p style="padding:30px;color:#fff;font:14px monospace">${esc(e.message)}</p>`; });
