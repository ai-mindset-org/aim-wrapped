/* Личная дека на движке AI Mindset Wrapped: бумага, последовательное меню, ветка, звук и снег. */
const data = window.__WRAPPED__;
const Q = new URLSearchParams(location.search);
const PNG = Q.has('png'), SQUARE = Q.get('png') === '1x1';
const STILL = PNG || Q.has('still');
const WIDE = matchMedia('(min-width:1100px)');
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)');
const $ = (selector, root = document) => root.querySelector(selector);
const t = (ru, en) => data.lang === 'en' ? en : ru;
const esc = value => String(value ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;'}[c]));
const md = value => esc(value).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`(.+?)`/g, '<code>$1</code>').replace(/\n/g, '<br>');
const formatter = new Intl.NumberFormat(data.lang === 'ru' ? 'ru-RU' : 'en-US', {maximumFractionDigits: 2});
const fmt = value => typeof value === 'number' ? formatter.format(value) : String(value ?? '');
const nn = n => String(n).padStart(2, '0');
const A = (key, delay = 0, style = '') => ` data-a="${key}" style="--d:${delay}ms;${style}"`;
const cnt = (value, delay) => typeof value === 'number'
  ? ` data-count="${value}" data-d="${delay}">${STILL ? fmt(value) : '0'}` : `>${esc(value)}`;
const deckEl = $('#deck'), vp = $('#vp'), rail = $('#rail');
const branchSheet = $('#branch-sheet'), menuSheet = $('#menu-sheet'), branchSide = $('#branch-side');
const branchToggle = $('#branch-toggle'), soundButton = $('#sound');
const sound = createSound(!STILL, Q.get('sound') === '0');
const instant = () => STILL || REDUCED.matches;

function makeProgress(id, size, storage) {
  const key = `aim-wrapped:${id}:opened`;
  let opened = 0;
  try { opened = Math.trunc(Number(storage().getItem(key))) || 0; } catch {}
  opened = Math.max(0, Math.min(size - 1, opened));
  return {
    get opened() { return opened; },
    limit: () => Math.min(size - 1, opened + 1),
    visit(index) {
      if (index <= opened || index > opened + 1 || index >= size) return;
      opened = index;
      try { storage().setItem(key, String(opened)); } catch {}
    },
  };
}

const progress = makeProgress(data.id, data.slides.length, () => localStorage);
let cur = -1, els = [], timers = [], sheetTimers = [], playback = 0;
const exitTimers = new WeakMap(), turns = new WeakMap();
const TURN_MS = 560;
const at = (ms, fn) => { if (instant()) return fn(); timers.push(setTimeout(fn, ms)); };

const sticker = (s, i) => `<span class="stk stk-${s.style}"${A('slap', 1400 + i * 170,
  `--r:${s.rot}deg;--stk-x:${s.x}px;--stk-y:${s.y}px;`)}>${esc(s.text)}</span>`;
const head = s => `<div class="kick${s.flow ? ' flow' : ''}"${A('up', 160)}>${md(s.kicker)}</div>
  <h2 class="h2 art-title"${A('up', 240)}>${esc(s.head)}</h2>`;
const note = s => s.note ? `<p class="art-note"${A('up', 920)}>${esc(s.note)}</p>` : '';
const stats = (items, base) => `<dl class="art-stats">${items.map(([value, label], i) =>
  `<div${A('up', base + i * 120)}><dt>${esc(label)}</dt><dd${cnt(value, base + i * 120 + 100)}</dd></div>`).join('')}</dl>`;
const useHTML = (s, title = t('возьми в следующий год', 'take into next year')) =>
  s ? `<aside class="use"${A('up', 1350)}><span class="use-k">${esc(title)}</span><p>${md(s.take)}</p></aside>` : '';

function branchTree(slide) {
  const tree = slide.tree;
  if (!tree?.nodes?.length) return '';
  let step = 0;
  const level = nodes => `<ul>${nodes.map((node, i) => `<li><div class="branch-row" style="--d:${Math.min(800, 54 * step++)}ms">
    <span><span class="branch-glyph" aria-hidden="true">${i === nodes.length - 1 ? '└─' : '├─'}</span>
    <span class="branch-text">${esc(node.t)}${node.v != null ? ` <b>${esc(fmt(node.v))}</b>` : ''}</span></span></div>
    ${node.nodes?.length ? level(node.nodes) : ''}</li>`).join('')}</ul>`;
  return `<b class="branch-root">${esc(tree.root)}</b><div class="branch-tree">${level(tree.nodes)}</div>`;
}

const T = {};
T.cover = (s, forExport) => `<div class="cover-story"><figure class="cover-art">
    <div class="cover-plate" aria-hidden="true"></div>
    <div class="cover-figure" aria-hidden="true">${rollingRows(personalArt(s))}</div>
    <div class="cover-stamps">${s.stickers.map((item, i) =>
      `<span class="cover-stamp ${i ? '' : 'cover-stamp-red'}" style="--lean:${item.rot}deg">${esc(item.text)}</span>`).join('')}</div>
    <figcaption>${esc(s.persona || s.title)}</figcaption>
  </figure><div><div class="kick cv-kick">${esc(s.title)} / ${esc(s.year)}</div>
  <h1 class="cv-title">${esc(s.name)}</h1>
  ${s.example ? `<p class="cv-sub">${esc(s.example)}</p>` : ''}
  ${!s.number && !s.tree ? `<p class="cv-sub">${esc(data.empty)}</p>` : ''}
  </div>${forExport ? '' : `<div class="cover-actions"><button class="cta-btn" data-next type="button">${t('развернуть', 'start')} <span>→</span></button>
  <span class="turn-hint">${t('→ или пробел', '→ or space')}</span></div>`}</div>`;

T.big = s => `<div class="bn">
    <div class="kick flow"${A('up', 250)}>${md(s.kicker)}</div>
    <div class="huge"${A('up', 350, `--fs:${Math.min(218, Math.floor(366 / (fmt(s.num).length * .6)))}px`)}>
      <span${cnt(s.num, 450)}</span><small>${esc(s.unit)}</small>
    </div>
    <p class="big-text"${A('up', 1250)}>${md(s.text)}</p>
    <p class="small"${A('up', 1550)}>${esc(s.note)}</p>
  </div>`;

T.prompt = s => `${head(s)}<div class="prompt-frame"${A('up', 380)}><p><b aria-hidden="true">&gt;</b>
  <span data-type="${esc(s.quote)}" data-d="540" data-step="19">${instant() ? esc(s.quote) : ''}</span><i class="caret" aria-hidden="true"></i>
  </p></div>${s.date ? note({note: s.date}) : ''}`;
T.quote = s => `${head(s)}<blockquote class="quote-block"${A('up', 470)}><span class="hook-mark" aria-hidden="true">“</span>${esc(s.quote)}</blockquote>${s.date ? note({note:s.date}) : ''}`;
T.timeline = s => {
  const max = Math.max(...s.rows.map(row => row.value));
  return `${head(s)}<ol class="month-index">${s.rows.slice(-12).map((row, i, rows) =>
    `<li class="${row.value === max ? 'peak' : ''}"${A('wipe', 420 + i * 70)} data-art-cue>
      <time datetime="${esc(row.date)}">${esc(row.date)}</time><i aria-hidden="true">${i === rows.length - 1 ? '└──' : '├──'}</i><strong>${fmt(row.value)}</strong>
    </li>`).join('')}</ol>${note(s)}`;
};

function density(value, max) {
  return value == null ? 0 : value === 0 ? 9 : 18 + Math.round(82 * Math.sqrt(value / Math.max(1, max)));
}
T.matrix = s => {
  const weeks = s.weeks.slice(-54);
  const max = Math.max(1, ...weeks.flatMap(week => week.days));
  const monthName = new Intl.DateTimeFormat(data.lang, {month:'short', timeZone:'UTC'});
  const groups = [];
  for (const week of weeks) {
    const month = week.date.slice(0, 7);
    if (groups.at(-1)?.month === month) groups.at(-1).weeks.push(week);
    else groups.push({month, weeks:[week]});
  }
  const bands = [];
  for (let i = 0; i < groups.length; i += 4) bands.push(groups.slice(i, i + 4));
  return `${head(s)}<div class="calendar" role="img" aria-label="${esc(s.title)}">${bands.map((band, bandIndex) =>
    `<div class="calendar-band">${band.map(({month, weeks}, i) => {
      const title = monthName.format(new Date(month + '-01T00:00Z'));
      return `<div class="calendar-group"${A('up', 360 + (bandIndex * 4 + i) * 55)}>
        <span class="calendar-label">${esc(title)}</span><div class="calendar-weeks">
        ${weeks.map(week => `<div class="calendar-week">${week.days.map((n, d) => {
          const day = new Date(week.date + 'T00:00Z');
          day.setUTCDate(day.getUTCDate() + d);
          const title = day.toISOString().slice(0, 10) + ' · ' + (n == null ? t('нет записи', 'no record') : fmt(n));
          return `<span class="calendar-day${n == null ? ' missing' : ''}" title="${esc(title)}" style="--density:${density(n, max)}%">${n === 0 ? '·' : ''}</span>`;
        }).join('')}</div>`).join('')}
        </div></div>`;
    }).join('')}</div>`).join('')}</div>${note(s)}`;
};
T.heat = s => {
  const max = Math.max(...s.heat.flat());
  return `${head(s)}<div class="heatmap" role="img" aria-label="${esc(s.title)}"${A('up', 390)}>${s.heat.map((row, i) =>
    `<span>${esc(s.days[i])}</span>${row.map((n, h) => `<i class="calendar-day" title="${nn(h)}:00 · ${fmt(n)}" style="--density:${density(n, max)}%"></i>`).join('')}`).join('')}</div>${note(s)}`;
};
T.clock = s => {
  const max = Math.max(...s.hours);
  return `${head(s)}<div class="clock-face" role="img" aria-label="${esc(s.peak)}"${A('up', 360)}>
    ${s.hours.map((n, h) => `<div class="clock-tick${n ? ' active' : ''}${`${nn(h)}:00` === s.peak ? ' peak' : ''}"
      style="--angle:${h * 360 / s.hours.length}deg;--length:${6 + 30 * n / max}px;--d:${430 + h * 27}ms" title="${nn(h)}:00 · ${fmt(n)}">
      <i>${h % 3 === 0 ? nn(h) : '·'}</i><span data-a="growy"></span></div>`).join('')}
    <div class="clock-center"><b>${esc(s.peak)}</b><small>${t('пик запросов', 'prompt peak')}</small></div>
    </div>${s.estimate == null ? '' : `<div class="clock-total"${A('up', 950)}><b>${fmt(s.estimate)}</b> ${t('ч · оценка активного времени', 'h · estimated active time')}</div>`}${note(s)}`;
};

const tile = (row, i, style = '') => `<li${A('flip', 335 + i * 110, style)}><h3>${esc(row.title)}</h3><b style="--len:${String(row.value ?? '').length || 1}">${esc(row.value)}</b></li>`;
T.receipt = s => `${head(s)}<ul class="receipt-grid">${s.entries.map((row, i) => tile(row, i)).join('')}</ul>${note(s)}`;
T.funnel = s => `${head(s)}<ol class="funnel-grid">${s.entries.map((row, i) => tile(row, i, `--route:${100 - i * 9}%`)).join('')}</ol>
  ${s.ratio ? `<p class="funnel-ratio"${A('up', 870)}><b>${esc(s.ratio.value)}</b><span>${esc(s.ratio.title)}</span></p>` : ''}${note(s)}`;
T.voice = s => `${head(s)}<ul class="voice-list">${s.entries.map((row, i) => `<li${A('up', 360 + i * 75)}>
  <i class="file-icon" aria-hidden="true">{ ~ }</i><span>${esc(row.title)}</span><b>${esc(row.value)}</b><small>${esc(row.text)}</small></li>`).join('')}</ul>`;
T['channel-tree'] = s => `${head(s)}<ol class="channel-preview">${s.entries.map((row, i) => `<li${A('left', 360 + i * 75)}>
  <span>${i === s.entries.length - 1 ? '└─' : '├─'} ${esc(row.t)}</span><b>${row.v == null ? '' : fmt(row.v)}</b></li>`).join('')}</ol>${note(s)}`;
T.dna = s => `${head(s)}<ul class="dna-list">${s.entries.map((row, i) => {
  const marks = '≡+×#▒:';
  return `<li class="dna-row"${A('wipe', 365 + i * 102)}><div><strong>${esc(row.title)}</strong><b>${esc(row.value)}</b></div>
  <pre aria-hidden="true">${marks[i].repeat(Math.max(1, Math.round(row.share * 30)))}</pre><small>${fmt(row.count)} ${t('выз.', 'calls')}</small></li>`;
}).join('')}</ul>${note(s)}`;
T.paths = s => `${head(s)}<ol class="path-list">${s.entries.map((row, i) => `<li${A('left', 360 + i * 100)}>
  <span>${i === s.entries.length - 1 ? '└─' : '├─'} <code>${esc(row.title)}</code></span><strong>${esc(row.value)}</strong></li>`).join('')}</ol>${note(s)}`;
T.bars = s => {
  const peak = Math.max(...s.entries.map(e => e.count));
  return `${head(s)}<div class="bars">${s.entries.map((row, i) =>
    `<div class="bar-col" title="${esc(row.title)} · ${esc(row.value)}"><span class="bar-v">${esc(row.value)}</span>
    <i class="bar${i === 0 ? ' acc' : ''}"${A('grow', 420 + i * 76, `--bar-height:${Math.max(3, 224 * row.count / peak)}px`)}></i>
    <b class="bar-l">${esc(row.title)}</b></div>`).join('')}</div>${note(s)}`;
};
T.results = s => `${head(s)}<ul class="facts">${s.entries.map((row, i) =>
  `<li${A('up', 340 + i * 86)}><h3>${esc(row.title)}</h3><b>${esc(row.value)}</b><span>${esc(row.text)} ${t('ответов', 'replies')}</span></li>`).join('')}</ul>${note(s)}`;
T.versus = s => `${head(s)}<div class="compare-stack">${s.entries.map((row, i) =>
  `<div${A(i ? 'left' : 'up', 390 + i * 425)}><small>${esc(row.title)}</small><strong>${esc(row.value)}</strong>
    <span>${t('запросов', 'prompts')}</span><small>${esc(row.text)}</small></div>`).join('')}</div>${note(s)}`;
T.register = s => `${head(s)}<div class="register"${A('up', 360)}>
  ${s.entries.length ? `<table><tbody>${s.entries.map(row => `<tr><th scope="row">${esc(row.title)}</th><td>${esc(row.value)}</td></tr>`).join('')}</tbody></table>` : ''}
  ${s.decisions.length ? `<ol>${s.decisions.map(row => `<li><time>${esc(row.date)}</time>${esc(row.label)}</li>`).join('')}</ol>` : ''}
  </div>${note(s)}`;
T.decision = s => T.quote({...s, quote:s.label});
T.persona = s => `<div class="kick flow"${A('up', 160)}>${md(s.kicker)}</div><h2 class="art-title"${A('up', 240)}>${esc(s.title)}</h2>
  <div class="persona-tiles" aria-label="${esc(s.head)}">${s.head.toUpperCase().split(/\s+/).map((word, j) =>
  `<span class="persona-word" aria-hidden="true">${Array.from(word).map((c, i) => `<i class="letter-tile${i === 0 && j === 0 ? ' acc' : ''}"${A('drop', 370 + (i + j * 7) * 34)}>${esc(c)}</i>`).join('')}</span>`).join('')}</div>
  <ul class="persona-evidence">${s.entries.map((row, i) => `<li${A('up', 920 + i * 130)}><span>${esc(row.title)}</span><b>${esc(row.value)}</b></li>`).join('')}</ul>`;
T.memory = s => `${head(s)}<ol class="memory-list">${s.cards.map((row, i) =>
  `<li${A('up', 360 + i * 170)}><b>${esc(row.title)}</b><p>${esc(row.text)}</p></li>`).join('')}</ol>`;
/* v0.8.0: командный срез – часы по людям, общие цифры, месяцы и рекорды */
T.team = s => {
  const max = Math.max(...s.board.map(row => row[1]), 1);
  const peak = Math.max(...(s.values || []).filter(Boolean), 1);
  const rows = 560 + s.board.length * 100, tail = rows + 700;
  const months = t('янв фев мар апр май июн июл авг сен окт ноя дек', 'jan feb mar apr may jun jul aug sep oct nov dec').split(' ');
  return `${head(s)}
  <div class="team-score"${A('up', 340)}><b${cnt(s.value, 440)}</b><p>${esc(s.label)}</p></div>
  <ol class="team-board">${s.board.map(([who, hours], i) => `<li${A('up', 520 + i * 100)}>
    <span>${esc(who)}</span><i class="tb-bar${i === 0 ? ' acc' : ''}"${A('wipe', 600 + i * 100, `--w:${Math.max(4, Math.round(hours / max * 100))}%`)}></i><b>${fmt(hours)}</b></li>`).join('')}</ol>
  ${stats(s.stats, rows)}
  ${(s.values || []).some(Boolean) ? `<div class="team-months">${s.values.map((v, i) => `<span title="${months[i]} · ${v ? fmt(v) : '-'}">
    <i class="${v === peak ? 'acc' : ''}"${A('grow', rows + 200 + i * 45, `--h:${v ? Math.max(6, Math.round(v / peak * 100)) : 2}%`)}></i><small>${months[i]}</small></span>`).join('')}</div>` : ''}
  <ul class="team-records">${s.records.map((r, i) => `<li${A('left', tail + i * 150)}><b>${esc(r.v)}</b> <span>${esc(r.who)}</span></li>`).join('')}</ul>
  ${note({note: s.note})}`;
};
T.share = s => `<div class="share-card"><div class="kick flow"${A('up', 160)}>${md(s.kicker)}</div>
  <h2 class="cv-title"${A('up', 260)}>${esc(s.name)}</h2><p class="share-persona"${A('up', 360)}>${esc(s.persona || s.year)}</p>
  <pre class="summary-art" aria-hidden="true"${A('wipe', 510)}>${esc(personalArt(s).join('\n'))}</pre>
  ${stats(s.stats, 730)}
  ${s.example ? `<p class="scope-note">${esc(s.example)}</p>` : ''}
  ${useHTML({take:s.nextText}, s.nextTitle)}</div>`;

function publicSlide(raw) {
  if (raw.localOnly || (raw.type === 'register' && !raw.entries.length)) {
    return {id:raw.id, title:raw.title, head:raw.title, type:'redacted', theme:raw.theme};
  }
  return {...raw, ...raw.share, tree:undefined};
}
T.redacted = s => `${head(s)}<p class="export-redacted"${A('up', 430)}>${t('этот текст остаётся в локальной деке.', 'this text stays in the local deck.')}</p>`;

function slideHTML(s, i, total, forExport = false) {
  const credit = s.id === 'share' && data.credit ? `<small class="credit-mark">
    <img alt="" src="${esc(data.logo)}">${esc(data.credit)}</small>` : '';
  /* v0.7.0: на картинке и в mp4 каждого экрана остаётся подпись с адресом, откуда взялась дека */
  const mark = (forExport || PNG) && data.mark && s.id !== 'share' ? `<small class="export-mark">${data.mark.split(' · ').map((part, j, all) => j < all.length - 1 ? `<span>${esc(part)} · </span>` : esc(part)).join('')}</small>` : '';
  return `<section class="slide th-${esc(s.theme)} t-${esc(s.type)}${s.enter === 'tear' ? ' torn' : ''}${s.id === 'cover' ? ' cover-printed' : ''}"
   data-id="${esc(s.id)}" aria-label="${esc(s.title)}">
    <div class="paper-edge"><div class="guides"><i></i><i></i></div></div>
    <header class="chrome"><b>${esc(data.title)}</b><span>${nn(i + 1)} / ${nn(total)}</span></header>
    <div class="slide-dots" aria-hidden="true">${Array.from({length:total}, (_, j) =>
      `<i class="${j === i ? 'current' : j < i ? 'filled' : ''}"></i>`).join('')}</div>
    <div class="body">${T[s.type](s, forExport)}${s.id === 'cover' ? '' : (s.stickers || []).map(sticker).join('')}${useHTML(s.use)}</div>
    ${credit}${mark}</section>`;
}

function updateBranch(s) {
  const tree = branchTree(s);
  branchSide.hidden = !WIDE.matches || !tree;
  branchToggle.hidden = WIDE.matches || !tree;
  $('#branch-desktop').innerHTML = branchSide.hidden ? '' : tree;
  const count = nodes => nodes.reduce((sum, node) => sum + 1 + count(node.nodes || []), 0);
  $('#branch-summary').textContent = t('ветка', 'branch');
  $('#branch-count').textContent = tree ? count(s.tree.nodes) : '';
}

function cueBranches(container, schedule) {
  if (instant() || !sound.enabled) return;
  container.querySelectorAll('.branch-row').forEach((row, i) => {
    schedule(parseFloat(row.style.getPropertyValue('--d')), () => sound.cue('branch', i));
  });
}
function openBranch() {
  const mobile = $('#branch-mobile');
  mobile.innerHTML = branchTree(data.slides[cur]);
  branchSheet.showModal();
  cueBranches(mobile, (delay, callback) => sheetTimers.push(setTimeout(callback, delay)));
}
function jag() {
  const points = [];
  let x = 0;
  while (x < 100) {
    points.push(`${x.toFixed(1)}% ${(3 + Math.random() * 4).toFixed(1)}px`);
    x += 1.6 + Math.random() * 1.6;
  }
  points.push('100% 5px', '100% 100%', '0 100%');
  deckEl.style.setProperty('--jag', `polygon(${points.join(',')})`);
}

function reset(el) {
  el.classList.remove('on');
  el.querySelectorAll('[data-count]').forEach(n => {
    n.classList.remove('landed');
    n.textContent = fmt(instant() ? Number(n.dataset.count) : 0);
  });
  el.querySelectorAll('[data-type]').forEach(n => { n.textContent = instant() ? n.dataset.type : ''; });
}
function play(el, sequence, slide, final) {
  if (instant()) return;
  if (sound.available) slideCues(el, slide.type, final, at, (effect, i) => sound.cue(effect, i));
  if (!branchSide.hidden) cueBranches(branchSide, at);
  el.querySelectorAll('[data-count]').forEach(n => {
    const target = Number(n.dataset.count);
    at(Number(n.dataset.d), () => {
      const start = performance.now();
      const tick = now => {
        if (sequence !== playback) return;
        const p = Math.min(1, (now - start) / 1400), ease = 1 - Math.pow(1 - p, 4);
        n.textContent = fmt(p === 1 ? target : Math.round(target * ease));
        if (p < 1) requestAnimationFrame(tick);
        else {
          n.classList.add('landed');
          if (n === el.querySelector('[data-count]')) sound.cue('land');
        }
      };
      requestAnimationFrame(tick);
    });
  });
  el.querySelectorAll('[data-type]').forEach(n => {
    const characters = Array.from(n.dataset.type);
    const step = Math.min(Number(n.dataset.step), 5200 / characters.length);
    n.dataset.step = step;
    for (let i = 1; i <= characters.length; i++) {
      at(Number(n.dataset.d) + i * step, () => { n.textContent = characters.slice(0, i).join(''); });
    }
  });
}

function textEnd(slide) {
  const box = slide.getBoundingClientRect();
  let best = null;
  for (const element of slide.querySelectorAll('.body p, .body .use, .body ul, .body ol')) {
    const rect = element.getBoundingClientRect();
    if (rect.height && rect.bottom <= box.bottom && (!best || rect.bottom > best.bottom)) best = rect;
  }
  return best && best.bottom - 14;
}
function flowKick(slide, from) {
  const kick = slide.querySelector('.body .kick.flow');
  if (!kick) return;
  const scale = vp.getBoundingClientRect().width / 450;
  const distance = (from - kick.getBoundingClientRect().top) / scale;
  if (distance < 40) return;
  kick.classList.add('flowing');
  kick.animate([
    {transform:`translateY(${distance}px)`, opacity:0, filter:'blur(3px)'},
    {transform:`translateY(${distance * .55}px)`, opacity:1, filter:'blur(0px)', offset:.35},
    {transform:'none', opacity:1, filter:'blur(0px)'},
  ], {duration:900, easing:'cubic-bezier(.2,.86,.24,1)', delay:120, fill:'backwards'})
    .finished.catch(() => {}).then(() => kick.classList.remove('flowing'));
}

function menuState() {
  const last = STILL ? els.length - 1 : progress.limit();
  const menu = data.slides.map((s, i) => {
    const locked = i > last;
    const label = locked ? t('закрытый экран', 'locked slide') : s.title;
    return `<button type="button" class="${locked ? 'locked' : i > progress.opened ? 'upnext' : ''}" data-i="${i}"
      aria-disabled="${locked}" aria-current="${i === cur}"><span>${nn(i + 1)}</span><em class="rail-text">${esc(label)}</em></button>`;
  }).join('');
  for (const list of [rail, $('#menu-list')]) {
    const active = list.contains(document.activeElement);
    list.innerHTML = menu;
    if (active) $(`button[data-i="${cur}"]`, list)?.focus({preventScroll:true});
  }
  const active = rail.children[cur];
  if (!active || !rail.clientHeight) return;
  const row = active.getBoundingClientRect(), list = rail.getBoundingClientRect();
  if (row.top < list.top) rail.scrollTop -= list.top - row.top;
  if (row.bottom > list.bottom) rail.scrollTop += row.bottom - list.bottom;
}

function go(index, animate = true, user = false, drag = 0) {
  const last = STILL ? els.length - 1 : progress.limit();
  if (index < 0 || index > last || index === cur || !els[index]) return;
  if (branchSheet.open) branchSheet.close();
  if (menuSheet.open) menuSheet.close();
  if (user && !instant()) sound.unlock();
  const sequence = ++playback;
  const dir = index > cur ? 1 : -1, prev = els[cur], next = els[index], slide = data.slides[index];
  const turning = animate && prev && !instant() && typeof next.animate === 'function';
  const anchor = turning && dir > 0 ? textEnd(prev) : null;
  const width = deckEl.clientWidth;
  const motion = {duration:drag ? 420 : TURN_MS, easing:'cubic-bezier(.2,.86,.24,1)'};
  timers.forEach(clearTimeout);
  timers = [];
  sound.clear();
  if (prev) document.documentElement.classList.add('has-turned');
  cur = index;
  if (!STILL) progress.visit(index);
  for (const el of els) {
    clearTimeout(exitTimers.get(el));
    turns.get(el)?.cancel();
    el.classList.remove('cur', 'prev', 'incoming');
    if (el !== next && el !== prev) el.classList.remove('on');
    el.inert = el !== next;
  }
  if (prev && turning) {
    prev.classList.add('prev');
    const end = drag ? -dir * width * .38 : -dir * 34;
    turns.set(prev, prev.animate([
      {transform:`translateX(${drag}px) scale(1)`, opacity:1, filter:'blur(0px) brightness(1)'},
      {transform:`translateX(${end}px) scale(.92)`, opacity:.3, filter:'blur(3px) brightness(.7)'},
    ], {...motion, fill:'forwards'}));
    exitTimers.set(prev, setTimeout(() => {
      prev.classList.remove('prev');
      turns.get(prev)?.cancel();
      reset(prev);
    }, motion.duration));
  } else if (prev) reset(prev);
  reset(next);
  next.classList.add('cur');
  if (turning) {
    next.classList.add('incoming');
    const offset = drag ? dir * (width - Math.abs(drag)) : dir * width * .15;
    turns.set(next, next.animate([
      {transform:`translateX(${offset}px) rotate(${dir * 1.6}deg) scale(.985)`, opacity:.35, filter:'blur(2px)'},
      {transform:`translateX(${offset * .06}px) rotate(${dir * -.25}deg) scale(1.003)`, opacity:1, filter:'blur(0px)', offset:.72},
      {transform:'none', opacity:1, filter:'blur(0px)'},
    ], motion));
    if (anchor) flowKick(next, anchor);
    exitTimers.set(next, setTimeout(() => next.classList.remove('incoming'), motion.duration));
    sound.cue(slide.enter === 'tear' ? 'tear' : 'paper');
  }
  const start = () => {
    if (sequence !== playback) return;
    next.classList.add('on');
    play(next, sequence, slide, index === els.length - 1);
    if (!instant()) sound.bed(index, index === els.length - 1);
  };
  if (instant()) start();
  else requestAnimationFrame(() => requestAnimationFrame(start));
  $('#position').textContent = `${nn(index + 1)}/${nn(els.length)}`;
  $('#prev').disabled = index === 0;
  $('#next').disabled = index === els.length - 1;
  if (!PNG) {
    updateBranch(slide);
    menuState();
  }
  if (user) {
    const query = new URLSearchParams(location.search);
    query.set('s', index + 1);
    // Some file:// clients prohibit replaceState with a query change.
    try { history.replaceState(null, '', `?${query}`); } catch {}
  }
}

function fit() {
  const scale = vp.getBoundingClientRect().width / 450;
  deckEl.style.transform = `scale(${scale})`;
}

function wireGesture() {
  let drag = null;
  deckEl.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0 || event.target.closest('button,a,input')) return;
    drag = {id:event.pointerId, x:event.clientX, y:event.clientY, dx:0, slide:els[cur]};
  });
  deckEl.addEventListener('pointermove', event => {
    if (event.pointerId !== drag?.id) return;
    const dx = event.clientX - drag.x, dy = Math.abs(event.clientY - drag.y);
    if (dy > 12 && dy > Math.abs(dx)) { drag = null; return; }
    if (Math.abs(dx) < 9 || Math.abs(dx) < dy) return;
    deckEl.setPointerCapture(event.pointerId);
    drag.dx = dx;
    if (!instant()) {
      drag.slide.style.setProperty('--drag', `${dx * 450 / vp.getBoundingClientRect().width}px`);
    }
  });
  function end(event) {
    if (event.pointerId !== drag?.id) return;
    const {dx, slide} = drag;
    drag = null;
    slide.style.removeProperty('--drag');
    if (event.type !== 'pointerup' || Math.abs(dx) < 46) return;
    go(cur + (dx < 0 ? 1 : -1), true, true, dx * 450 / vp.getBoundingClientRect().width);
  }
  for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) deckEl.addEventListener(event, end);
}
function wire() {
  $('#prev').onclick = () => go(cur - 1, true, true);
  $('#next').onclick = () => go(cur + 1, true, true);
  $('#menu-open').onclick = () => menuSheet.showModal();
  branchToggle.onclick = openBranch;
  $('#branch-side-title').onclick = openBranch;
  branchSheet.addEventListener('close', () => { sheetTimers.forEach(clearTimeout); sheetTimers = []; });
  const menuClick = event => {
    const button = event.target.closest('button[data-i]');
    if (!button) return;
    if (button.getAttribute('aria-disabled') === 'true') {
      button.classList.remove('nope');
      void button.offsetWidth;
      button.classList.add('nope');
    } else if (Number(button.dataset.i) === cur) {
      if (menuSheet.open) menuSheet.close();
    } else go(Number(button.dataset.i), true, true);
  };
  rail.onclick = menuClick;
  $('#menu-list').onclick = menuClick;
  deckEl.addEventListener('click', event => {
    if (event.target.closest('[data-next]')) go(cur + 1, true, true);
  });
  addEventListener('keydown', event => {
    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey ||
        document.querySelector('dialog[open]') || event.target.closest?.('button,input,textarea,select,summary,[contenteditable]') && event.key === ' ') return;
    const step = ['ArrowRight', 'PageDown', ' '].includes(event.key) ? 1 :
      ['ArrowLeft', 'PageUp'].includes(event.key) ? -1 : 0;
    if (step) { event.preventDefault(); go(cur + step, true, true); }
  });
  function updateSound() {
    soundButton.textContent = sound.enabled ? t('звук вкл', 'sound on') : t('звук выкл', 'sound off');
    soundButton.setAttribute('aria-pressed', String(sound.enabled));
  }
  soundButton.hidden = !sound.available;
  soundButton.onclick = () => {
    sound.setEnabled(!sound.enabled);
    if (sound.enabled) { sound.unlock(); sound.bed(cur, cur === els.length - 1); }
    updateSound();
  };
  updateSound();
  WIDE.addEventListener('change', () => updateBranch(data.slides[cur]));
  wireGesture();
}

function boot() {
  document.body.classList.add(`palette-${data.style}`);
  document.body.style.setProperty('--red', data.accent);
  if (STILL) document.documentElement.classList.add('still');
  if (PNG) document.body.classList.add('png');
  if (SQUARE) document.body.classList.add('square-view');
  deckEl.innerHTML = data.slides.map((s, i) => slideHTML(PNG ? publicSlide(s) : s, i, data.slides.length, PNG)).join('');
  els = [...deckEl.querySelectorAll('.slide')];
  if (SQUARE) els.forEach(el => el.classList.add('square'));
  jag();
  fit();
  new ResizeObserver(fit).observe(vp);
  const screens = t('экраны', 'screens'), branch = t('ветка', 'branch');
  rail.setAttribute('aria-label', screens);
  $('#controls').setAttribute('aria-label', screens);
  $('#menu-open').textContent = screens;
  $('#menu-title').textContent = screens;
  $('#branch-side-title').textContent = branch;
  $('#branch-sheet-title').textContent = branch;
  $('#prev').setAttribute('aria-label', t('назад', 'previous'));
  $('#next').setAttribute('aria-label', t('вперёд', 'next'));
  document.querySelectorAll('.sheet-close').forEach(button => button.setAttribute('aria-label', t('закрыть', 'close')));
  $('#coverage summary').textContent = t('охват данных', 'data coverage');
  $('#coverage p').textContent = data.coverage.summary;
  $('#coverage ul').innerHTML = data.coverage.details.map(detail => `<li>${esc(detail)}</li>`).join('');
  if (!PNG) wire();
  const screen = Math.trunc(Number(Q.get('s'))) || 1;
  const last = STILL ? els.length - 1 : progress.limit();
  go(Math.max(0, Math.min(last, screen - 1)), false);
  document.fonts.ready.then(() => { window.wrappedReady = true; });
}

boot();

/* Снег и след из исходной деки. Кольцо рисует системный курсор. */
(function cursorSnow() {
  const fine = matchMedia('(hover:hover) and (pointer:fine)');
  if (STILL || PNG || REDUCED.matches || !fine.matches) return;
  const canvas = document.createElement('canvas');
  canvas.className = 'snow-layer'; canvas.setAttribute('aria-hidden', 'true');
  document.body.append(canvas);
  /* W29 · K5: кольцо курсора рисует система (wrapped.css, cursor/*.png), тут только след и снег */
  document.documentElement.classList.add('custom-cursor');
  const accent = data.accent;
  const rgb = [1, 3, 5].map(i => parseInt(accent.slice(i, i + 2), 16)).join(',');
  /* W28 · J7: модальный лист живёт в верхнем слое, снег переезжает внутрь открытого листа */
  const rehome = () => {
    const sheet = [...document.querySelectorAll('dialog[open]')].find(d => d.matches(':modal'));
    const host = sheet || document.body;
    if (canvas.parentNode !== host) { host.append(canvas); start(); }
  };
  new MutationObserver(rehome).observe(document.body, { subtree: true, attributes: true, attributeFilter: ['open'] });
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const GLYPHS = ['*', '·', '+', '*', '.', '×'];
  let w = 0, h = 0, dpr = 1, x = -99, y = -99, lastX = 0, lastY = 0, idle = 0, running = false, inside = false;
  const flakes = [], trail = [];
  function size() {
    dpr = Math.min(2, devicePixelRatio || 1); w = innerWidth; h = innerHeight;
    canvas.width = w * dpr; canvas.height = h * dpr;
  }
  function spawn(px, py, n, burst = 0) {
    for (let i = 0; i < n && flakes.length < 180; i++) flakes.push({
      x: px + (Math.random() - .5) * 10, y: py + (Math.random() - .5) * 6,
      vx: (Math.random() - .5) * (0.6 + burst), vy: 0.35 + Math.random() * 0.9 - burst * 0.6,
      life: 1, decay: 0.006 + Math.random() * 0.01, size: 9 + Math.random() * 7,
      glyph: GLYPHS[(Math.random() * GLYPHS.length) | 0], red: Math.random() < .12, phase: Math.random() * 6.28
    });
  }
  function frame(t) {
    /* v0.6.2: холст внутри въезжающего листа смещён на время анимации – рисуем в координатах окна с поправкой */
    const box = canvas.getBoundingClientRect();
    ctx.setTransform(dpr, 0, 0, dpr, -box.left * dpr, -box.top * dpr);
    ctx.clearRect(box.left, box.top, w, h);
    if (inside) trail.push({ x, y }); else trail.shift();
    if (trail.length > 14) trail.shift();
    ctx.lineCap = 'round';
    for (let i = 1; i < trail.length; i++) {
      ctx.strokeStyle = `rgba(${rgb},${(i / trail.length) * 0.5})`; ctx.lineWidth = 1 + i / 5;
      ctx.beginPath(); ctx.moveTo(trail[i - 1].x, trail[i - 1].y); ctx.lineTo(trail[i].x, trail[i].y); ctx.stroke();
    }
    if (inside && Math.hypot(x - lastX, y - lastY) > 7) { spawn(x, y, 2); lastX = x; lastY = y; idle = 0; }
    else if (inside && ++idle < 150 && idle % 9 === 0) spawn(x, y, 1);
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    for (let i = flakes.length - 1; i >= 0; i--) {
      const f = flakes[i];
      f.vy = Math.min(f.vy + 0.012, 1.6); f.x += f.vx + Math.sin(t / 700 + f.phase) * 0.35; f.y += f.vy; f.life -= f.decay;
      if (f.life <= 0 || f.y > h + 20) { flakes.splice(i, 1); continue; }
      ctx.globalAlpha = Math.max(0, Math.min(1, f.life * 1.4));
      ctx.fillStyle = f.red ? accent : '#f0efe9';
      ctx.shadowColor = 'rgba(7,7,7,.55)'; ctx.shadowBlur = 3;
      ctx.font = `700 ${f.size}px "JetBrains Mono", monospace`;
      ctx.fillText(f.glyph, f.x, f.y);
    }
    ctx.globalAlpha = 1; ctx.shadowBlur = 0;
    if (!document.hidden && (flakes.length || trail.length > 1 && Math.hypot(trail[0].x - x, trail[0].y - y) > .5 || inside && idle < 150)) requestAnimationFrame(frame);
    else running = false;
  }
  function start() { if (!running) { running = true; requestAnimationFrame(frame); } }
  addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse') return;
    x = e.clientX; y = e.clientY; inside = true;
    start();
  }, { passive: true });
  addEventListener('pointerdown', e => { if (e.pointerType === 'mouse') { spawn(e.clientX, e.clientY, 14, 1.8); start(); } }, { passive: true });
  /* мышь ушла из фрейма (в шапку сайта): след гаснет, снег не сыплется у края */
  document.documentElement.addEventListener('pointerleave', () => { inside = false; start(); });
  addEventListener('blur', () => { inside = false; start(); });
  addEventListener('resize', size); size();
})();
