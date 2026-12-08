/* Offline PNG and ZIP export using the same slide renderer as the deck. */
(() => {
  const dialog = $('#list-dialog'), list = $('#list-items'), status = $('#export-status');
  const name = (i, format) => `aim-wrapped-${nn(i + 1)}-${format === 'square' ? '1x1' : '9x16'}.png`;
  const css = $('style').textContent.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const checked = () => [...list.querySelectorAll('input:checked')].map(node => Number(node.value));
  let prepared, sharing = false, exporting = false;

  function download(blob, filename) {
    const url = URL.createObjectURL(blob), link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  }

  function exportSlide(raw, includeNames) {
    if (raw.id === 'decision' || raw.type === 'register') {
      return {...raw, ...raw.share, hiddenDetails: true};
    }
    let slide = includeNames ? raw : {...raw, ...raw.share};
    if (!includeNames && raw.id === 'memory') slide = {...raw, cards: []};
    if (!includeNames && ['models', 'tools'].includes(raw.id) && raw.entries.length) {
      slide = {...raw, entries: [], hiddenDetails: true, note: ''};
    }
    if (!includeNames && raw.id === 'files') slide = {...slide, groups: []};
    return slide;
  }

  async function cardImage(index, format, includeNames = false) {
    await document.fonts.ready;
    const slide = exportSlide(data.slides[index], includeNames);
    const holder = document.createElement('div');
    holder.innerHTML = slideHTML(slide, index, data.slides.length);
    const card = holder.firstElementChild;
    const square = format === 'square';
    const height = square ? 450 : 800;
    card.classList.add('cur');
    if (square) card.classList.add('square');
    card.querySelectorAll('[data-count]').forEach(node => { node.textContent = fmt(+node.dataset.count); });
    card.querySelectorAll('button').forEach(button => button.remove());
    const content = new XMLSerializer().serializeToString(card);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="450" height="${height}" viewBox="0 0 450 ${height}"><foreignObject width="450" height="${height}"><div xmlns="http://www.w3.org/1999/xhtml" class="app exported" style="width:450px;height:${height}px;position:relative;padding:0;display:block;font-family:var(--mono)"><style>${css}</style>${content}</div></foreignObject></svg>`;
    const img = new Image();
    await new Promise((resolve, reject) => {
      img.onload = resolve;
      img.onerror = () => reject(new Error('Card image could not be decoded'));
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    });
    return img;
  }

  function encodePNG(canvas) {
    return new Promise((resolve, reject) =>
      canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('PNG encoding failed')), 'image/png'));
  }

  async function png(index, format, includeNames = false) {
    const img = await cardImage(index, format, includeNames);
    const canvas = document.createElement('canvas');
    canvas.width = 1080;
    canvas.height = format === 'square' ? 1080 : 1920;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    if (!ctx.getImageData(0, 0, 1, 1).data[3]) throw new Error('Empty card image');
    return encodePNG(canvas);
  }

  function fillBackground(canvas) {
    const ctx = canvas.getContext('2d');
    const style = getComputedStyle(document.body);
    ctx.fillStyle = style.getPropertyValue('--export-bg') || style.getPropertyValue('--ui');
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = style.getPropertyValue('--export-ink') || style.getPropertyValue('--ui-ink');
    return ctx;
  }

  async function downloadBoard() {
    if (exporting) return;
    exporting = true;
    status.textContent = L.busy;
    try {
      const canvas = document.createElement('canvas');
      canvas.width = 2400;
      canvas.height = 1350;
      const ctx = fillBackground(canvas);
      const columns = Math.min(7, data.slides.length), gap = 20;
      const rows = Math.ceil(data.slides.length / columns);
      const width = Math.min((canvas.width - 80 - (columns - 1) * gap) / columns,
        (canvas.height - 80 - (rows - 1) * gap) / rows * 9 / 16);
      const height = width * 16 / 9;
      const left = (canvas.width - columns * width - (columns - 1) * gap) / 2;
      const top = (canvas.height - rows * height - (rows - 1) * gap) / 2;
      for (let i = 0; i < data.slides.length; i++) {
        const img = await cardImage(i, 'story');
        ctx.drawImage(img, left + i % columns * (width + gap),
          top + Math.floor(i / columns) * (height + gap), width, height);
      }
      download(await encodePNG(canvas), 'aim-wrapped-board.png');
      status.textContent = L.done;
    } catch {
      status.textContent = L.failed;
    } finally {
      exporting = false;
    }
  }

  const crcTable = Array.from({length:256}, (_, n) => { for (let k=0;k<8;k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
  function crc32(bytes) { let c = 0xffffffff; for (const b of bytes) c = crcTable[(c ^ b) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
  function header(size, fields) { const b = new Uint8Array(size), v = new DataView(b.buffer); for (const [at, n, len] of fields) len === 2 ? v.setUint16(at,n,true) : v.setUint32(at,n,true); return b; }
  async function zip(files) {
    const chunks = [], directory = []; let offset = 0, dirSize = 0;
    for (const [filename, blob] of files) {
      const fn = new TextEncoder().encode(filename), bytes = new Uint8Array(await blob.arrayBuffer()), crc = crc32(bytes), len = bytes.length;
      const local = header(30, [[0,0x04034b50,4],[4,20,2],[6,0x800,2],[12,0x21,2],[14,crc,4],[18,len,4],[22,len,4],[26,fn.length,2]]);
      const central = header(46, [[0,0x02014b50,4],[4,20,2],[6,20,2],[8,0x800,2],[14,0x21,2],[16,crc,4],[20,len,4],[24,len,4],[28,fn.length,2],[42,offset,4]]);
      chunks.push(local,fn,bytes); directory.push(central,fn); offset += local.length + fn.length + len; dirSize += central.length + fn.length;
    }
    const end = header(22, [[0,0x06054b50,4],[8,files.length,2],[10,files.length,2],[12,dirSize,4],[16,offset,4]]);
    return new Blob([...chunks,...directory,end], {type:'application/zip'});
  }

  function prepare(index) {
    if (!navigator.share || !navigator.canShare || prepared?.index === index || PNG) return undefined;
    const entry = {index, file: null};
    entry.pending = png(index, 'story').then(blob => {
      entry.file = new File([blob], name(index, 'story'), {type: 'image/png'});
    }).catch(() => { prepared = prepared === entry ? undefined : prepared; });
    prepared = entry;
    return entry;
  }

  async function one(index) {
    if (sharing) return;
    if (prepared?.index !== index) prepare(index);
    const entry = prepared?.index === index ? prepared : null;
    if (entry && !entry.file) {
      showStatus(L.busy);
      await entry.pending;
      if (entry.file) {
        if (cur === index) showStatus(L.ready);
        return;
      }
    }
    const filename = name(index, 'story');
    sharing = true;
    try {
      if (entry?.file) {
        try {
          const files = [entry.file];
          if (navigator.canShare({files})) {
            await navigator.share({files});
            return;
          }
        } catch (error) {
          if (error.name === 'AbortError') return;
          showStatus(L.shareFailed);
        }
        download(entry.file, filename);
      } else {
        showStatus(L.busy);
        download(await png(index, 'story'), filename);
        showStatus(L.done);
      }
    } catch {
      showStatus(L.failed);
    } finally {
      sharing = false;
    }
  }

  async function run(indices, asZip) {
    if (exporting) return;
    if (!indices.length) { status.textContent = L.empty; return; }
    const chosen = $('input[name="format"]:checked', dialog).value;
    const formats = chosen === 'both' ? ['story', 'square'] : [chosen];
    const includeNames = $('#private-names').checked;
    exporting = true;
    status.textContent = L.busy;
    try {
      const files = [];
      for (const index of indices) {
        for (const format of formats) files.push([name(index, format), await png(index, format, includeNames)]);
      }
      if (asZip || files.length > 1) download(await zip(files), 'aim-wrapped.zip');
      else download(files[0][1], files[0][0]);
      status.textContent = L.done;
    } catch {
      status.textContent = L.failed;
    } finally {
      exporting = false;
    }
  }

  const defaults = ['share', 'cover', 'surprise', 'persona'].map(id => data.slides.findIndex(s => s.id === id));
  const selected = [...new Set([...defaults.filter(i => i >= 0), ...data.slides.keys()])].slice(0, 4);
  let bundle;
  function prepareBundle() {
    const indices = [...selected];
    const entry = {};
    bundle = entry;
    entry.pending = (async () => {
      const cards = [];
      for (const index of indices) cards.push(file(await png(index, 'story'), name(index, 'story')));
      entry.files = [file(await collage(cards), 'aim-wrapped-set.png'), ...cards];
      return entry.files;
    })().catch(() => {
      if (bundle === entry) bundle = null;
      return null;
    });
    return entry;
  }
  const caption = data.caption;
  async function collage(cards) {
    const canvas = document.createElement('canvas'); canvas.width = 1080; canvas.height = 1350;
    const ctx = fillBackground(canvas);
    await document.fonts.ready;
    const height = 1238, gap = 18, largeWidth = height * 9 / 16;
    const smallHeight = (height - gap * 2) / 3, smallWidth = smallHeight * 9 / 16;
    const left = (canvas.width - largeWidth - 20 - smallWidth) / 2;
    const smallTop = 56 + (height - (cards.length - 1) * smallHeight - (cards.length - 2) * gap) / 2;
    for (const [i, card] of cards.entries()) {
      const url = URL.createObjectURL(card), img = new Image();
      try { await new Promise((resolve,reject) => { img.onload=resolve; img.onerror=reject; img.src=url; });
        if (i === 0) ctx.drawImage(img, left, 56, largeWidth, height);
        else ctx.drawImage(img, left + largeWidth + 20, smallTop + (i - 1) * (smallHeight + gap), smallWidth, smallHeight);
      } finally { URL.revokeObjectURL(url); }
    }
    if (data.credit) {
      ctx.font = '20px "JetBrains Mono", monospace'; ctx.fillText(data.credit, left, 1325);
    }
    return encodePNG(canvas);
  }
  const file = (blob, filename) => new File([blob], filename, {type:'image/png'});
  async function setImage() {
    const files = await (bundle || prepareBundle()).pending;
    if (!files) throw new Error('Collage could not be created');
    return files[0];
  }
  async function copyImage(make, filename) {
    try {
      const pending = make();
      try {
        if (!navigator.clipboard?.write || !window.ClipboardItem) throw new Error('Clipboard unavailable');
        await navigator.clipboard.write([new ClipboardItem({'image/png': pending})]);
        status.textContent = L.copied;
        showStatus(status.textContent);
      } catch { download(await pending, filename); status.textContent = L.copyFallback; showStatus(status.textContent); }
    } catch { status.textContent = L.failed; showStatus(L.failed); }
  }
  async function setDownload() {
    status.textContent = L.busy;
    try { download(await setImage(), 'aim-wrapped-set.png'); status.textContent = L.done; }
    catch { status.textContent = L.failed; }
  }
  function setCopy() { return copyImage(setImage, 'aim-wrapped-set.png'); }
  async function shareSet() {
    status.textContent = L.busy;
    try {
      const entry = bundle || prepareBundle();
      if (!entry.files) {
        await entry.pending;
        if (bundle === entry || !bundle) status.textContent = entry.files ? L.setReady : L.failed;
        return;
      }
      const files = entry.files;
      const collageOnly = [files[0]];
      if (navigator.share && navigator.canShare?.({files: collageOnly})) {
        const supported = navigator.canShare({files}) ? files : collageOnly;
        try { await navigator.share({files: supported}); status.textContent = L.done; return; }
        catch (error) { if (error.name === 'AbortError') return; }
      }
      download(await zip(files.map(f => [f.name, f])), 'aim-wrapped-set.zip'); status.textContent = L.done;
    } catch { status.textContent = L.failed; }
  }
  window.exportCards = {one, prepare, setDownload, setCopy};
  prepare(cur);
  $('#list-title').textContent = L.title;
  $('#list-hint').textContent = L.hint;
  $('#format-label').textContent = L.format;
  $('#format-both').textContent = L.both;
  $('#privacy').hidden = !data.names;
  $('#privacy-label').textContent = L.private;
  $('#select-all').textContent = L.all;
  $('#download-zip').textContent = L.zip;
  $('#board-download').textContent = L.boardDownload;
  $('#list-close').setAttribute('aria-label', L.close);
  list.innerHTML = data.slides.map((s, i) => `<div class="list-row">
    <label><input type="checkbox" value="${i}"${s.id === 'memory' ? '' : ' checked'}> ${nn(i + 1)} · ${esc(s.title)}</label>
    <span class="row-actions"><button type="button" data-png="${i}">${L.png}</button><button type="button" data-copy="${i}">${L.setCopy}</button></span></div>`).join('');
  const slots = $('#set-slots');
  function updateSet() {
    slots.innerHTML = selected.map((index, slot) => `<label>${slot+1} <select data-slot="${slot}" aria-label="${L.slot} ${slot+1}">${data.slides.map((slide, i) => `<option value="${i}"${i === index ? ' selected' : ''}>${nn(i+1)} · ${esc(slide.title)}</option>`).join('')}</select></label>`).join('');
  }
  slots.onchange = event => {
    const slot = Number(event.target.dataset.slot), index = Number(event.target.value), old = selected.indexOf(index);
    if (old >= 0) selected[old] = selected[slot];
    selected[slot] = index; updateSet(); prepareBundle();
  };
  updateSet();
  for (const [id, label] of Object.entries({
    'set-title': L.set, 'set-privacy': L.setPrivacy, 'set-download': L.setDownload,
    'set-copy': L.setCopy, 'set-share': L.setShare, 'caption-copy': L.copyCaption,
    'comments-link': L.comments,
  })) document.getElementById(id).textContent = label;
  $('#caption-text').textContent = caption;
  $('#comments-link').href = data.shareUrl;
  $('#comments-url').textContent = data.shareUrl;
  $('#caption-copy').onclick = async () => { try { await navigator.clipboard.writeText(caption); status.textContent = L.captionCopied; } catch { status.textContent = L.captionSelect; } };
  $('#set-download').onclick = setDownload;
  $('#set-copy').onclick = setCopy;
  $('#set-share').onclick = shareSet;
  $('#list-open').onclick = () => { status.textContent = ''; dialog.showModal(); if (!bundle) prepareBundle(); };
  $('#list-close').onclick = () => dialog.close();
  $('#select-all').onclick = () => list.querySelectorAll('input').forEach(node => { node.checked = true; });
  $('#download-zip').onclick = () => run(checked(), true);
  $('#board-download').onclick = downloadBoard;
  list.onclick = event => {
    const copyButton = event.target.closest('[data-copy]');
    if (copyButton) copyImage(() => png(Number(copyButton.dataset.copy), 'story'), name(Number(copyButton.dataset.copy), 'story'));
    const button = event.target.closest('[data-png]');
    if (button) run([Number(button.dataset.png)], false);
  };
})();
