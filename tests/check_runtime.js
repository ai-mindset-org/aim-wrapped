/* Run the scripts embedded in the built file with a small DOM stand-in.
   Browser layout and rasterization are covered by visual acceptance. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function openPage(page, query = '', storage = new Map(), wide = true) {
  function element() {
    return {
      classList: {add() {}, remove() {}}, style: {setProperty() {}}, children: [],
      querySelector: () => element(), querySelectorAll: () => [],
      setAttribute() {}, addEventListener() {}, contains: () => false,
      showModal() { this.open = true; }, close() { this.open = false; },
      getBoundingClientRect: () => ({width:450}), textContent: '',
    };
  }
  const elements = new Map();
  function find(selector) {
    if (!elements.has(selector)) elements.set(selector, element());
    return elements.get(selector);
  }
  const deck = find('#deck');
  deck.querySelectorAll = () => [...deck.innerHTML.matchAll(/<section\b/g)].map(element);
  const storageApi = {getItem: key => storage.get(key), setItem: (key, value) => storage.set(key, value)};
  const document = {querySelector: find, querySelectorAll: () => [], addEventListener() {}, body: element(),
    documentElement: element(), fonts: {ready: Promise.resolve()}};
  document.querySelector = selector => selector === 'dialog[open]' ? null : find(selector);
  const window = {};
  const frame = vm.createContext({window, document, URLSearchParams, location:{search:query}, localStorage:storageApi,
    matchMedia: rule => ({matches:rule.includes('min-width:1100') ? wide : rule.includes('reduced-motion'),
      addEventListener() {}}), ResizeObserver: class {observe() {}}, history:{replaceState() {}},
    setTimeout, clearTimeout, addEventListener() {}});
  for (const [, js] of page.matchAll(/<script>([\s\S]*?)<\/script>/g)) vm.runInContext(js, frame);
  return {frame, find, storage, run: js => vm.runInContext(js, frame)};
}

const page = fs.readFileSync(process.argv[2], 'utf8');
const mobile = openPage(page, '?sound=0', new Map(), false);
const flags = [
  ['data-id="cover"', 'cover'],
  ['data-count=', 'animated count'],
  ['data-type=', 'typed prompt'],
  ['aria-label=', 'accessible labels'],
];
for (const [pattern, name] of flags) assert(mobile.find('#deck').innerHTML.includes(pattern), name);
assert.match(mobile.find('#position').textContent, /^01\/15$/);
assert.equal(mobile.find('#branch-toggle').hidden, false);
mobile.find('#branch-toggle').onclick();
assert.match(mobile.find('#branch-mobile').innerHTML, /branch-root/);
assert.match(mobile.find('#menu-list').innerHTML, /aria-disabled="true".*data-i|data-i="2"[\s\S]*?aria-disabled="true"/);
mobile.run('go(4)');
assert.equal(mobile.find('#position').textContent, '01/15');
mobile.find('#next').onclick();
assert.equal(mobile.find('#position').textContent, '02/15');
const desktop = openPage(page, '?s=12', mobile.storage);
assert.equal(desktop.find('#position').textContent, '03/15');
assert.equal(desktop.find('#branch-toggle').hidden, true);
assert.equal(desktop.find('#branch-side').hidden, false);
assert.equal(mobile.storage.size, 1);
const direct = openPage(page, '?s=15&still', mobile.storage);
assert.equal(direct.find('#position').textContent, '15/15');
assert.equal(mobile.storage.size, 1);
assert.equal([...mobile.storage.values()][0], '2');

const count = desktop.run('data.slides.length');
const cards = desktop.run('data.slides.map((s, i) => [s.id, slideHTML(publicSlide(s), i, data.slides.length, true)])');
assert.equal(cards.length, count);
for (const [id, markup] of cards) {
  const layout = markup.replace(/src="data:[^"]*"/g, '');
  assert(!layout.includes('undefined'), id);
  assert(!layout.includes('NaN'), id);
}
const preview = openPage(page, '?s=3&png=1x1');
assert.equal(preview.find('#position').textContent, '03/15');
assert.match(preview.find('#deck').innerHTML, /t-redacted/);
assert.doesNotMatch(preview.find('#deck').innerHTML, /data-type=|<blockquote/);
assert.match(preview.find('#deck').innerHTML, /credit-mark/);
const privateLabels = desktop.run(`data.slides.flatMap(s => [s.quote, s.label, ...((s.decisions || []).map(row => row.label)), ...((s.cards || []).map(row => row.text))]).filter(Boolean)`);
for (const label of privateLabels) {
  const escaped = desktop.run('esc')(label);
  assert(!cards.some(([, markup]) => markup.includes(escaped)), label);
}
const privateFiles = desktop.run(`data.slides.find(s => s.id === 'file-paths')?.entries.map(row => row.title) || []`);
for (const path of privateFiles.filter(s => s.includes('/'))) {
  assert(!preview.find('#deck').innerHTML.includes(path), path);
}
