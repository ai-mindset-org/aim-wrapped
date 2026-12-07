/* Offline card export. ZIP uses stored entries and CRC-32. */
(() => {
  const dialog = $('#list-dialog'), list = $('#list-items'), status = $('#export-status');
  const checked = () => [...list.querySelectorAll('input:checked')].map(n => Number(n.value));
  const name = i => `aim-wrapped-${nn(i + 1)}.png`;
  function download(blob, filename) {
    const url = URL.createObjectURL(blob), a = document.createElement('a');
    a.href = url; a.download = filename; document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  }
  async function png(i, includePrivate) {
    const raw = data.slides[i];
    const slide = includePrivate ? raw : (raw.share || raw);
    const holder = document.createElement('div');
    holder.innerHTML = slideHTML(slide, i, data.slides.length);
    const card = holder.firstElementChild;
    card.classList.add('cur', 'on');
    card.querySelectorAll('[data-count]').forEach(n => n.textContent = fmt(+n.dataset.count, n.dataset.fmt));
    card.querySelectorAll('[data-type]').forEach(n => n.textContent = n.dataset.type);
    card.querySelectorAll('[data-t]').forEach(n => n.classList.add('go'));
    const css = [...document.querySelectorAll('style')].map(n => n.textContent).join('\n');
    const content = new XMLSerializer().serializeToString(card);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 450 800"><foreignObject width="450" height="800"><div xmlns="http://www.w3.org/1999/xhtml" class="app still" style="width:450px;height:800px;position:relative;padding:0;display:block;font-family:var(--mono)"><style>${css.replace(/&/g, '&amp;').replace(/</g, '&lt;')} .slide{visibility:visible!important}.slide,.slide *{animation:none!important;transition:none!important}</style>${content}</div></foreignObject></svg>`;
    const img = new Image();
    await new Promise((resolve, reject) => {
      img.onload = resolve;
      img.onerror = reject;
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    });
    const canvas = document.createElement('canvas');
    canvas.width = 1080;
    canvas.height = 1920;
    canvas.getContext('2d').drawImage(img, 0, 0, 1080, 1920);
    return await new Promise((resolve, reject) =>
      canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('PNG')), 'image/png'));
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
  async function run(indices, asZip, statusEl = status) {
    const includePrivate = $('#private-names').checked;
    if (!indices.length) { statusEl.textContent = L.empty; return; }
    statusEl.textContent = L.busy;
    try {
      await document.fonts.ready;
      const files = [];
      for (const i of indices) files.push([name(i), await png(i, includePrivate)]);
      if (asZip) download(await zip(files), 'aim-wrapped.zip'); else download(files[0][1], files[0][0]);
      statusEl.textContent = L.done;
    } catch (e) { console.error(e); statusEl.textContent = L.failed; }
  }
  let feedbackTimer;
  window.exportCards = { one: async i => {
    const feedback = $('#share-status');
    clearTimeout(feedbackTimer);
    await run([i], false, feedback);
    feedbackTimer = setTimeout(() => { feedback.textContent = ''; }, 4500);
  } };
  $('#list-open').onclick = () => {
    $('#list-title').textContent = L.title; $('#list-hint').textContent = L.hint;
    $('#privacy-label').textContent = L.private; $('#select-all').textContent = L.all; $('#download-zip').textContent = L.zip;
    $('#list-close').setAttribute('aria-label', L.close);
    list.innerHTML = data.slides.map((s, i) => `<div class="list-row"><label><input type="checkbox" value="${i}" checked> ${nn(i+1)} · ${esc(s.title || s.id)}</label><button type="button" data-png="${i}">${L.png}</button></div>`).join('');
    status.textContent = ''; dialog.showModal();
  };
  $('#list-close').onclick = () => dialog.close();
  $('#select-all').onclick = () => list.querySelectorAll('input').forEach(n => n.checked = true);
  $('#download-zip').onclick = () => run(checked(), true);
  list.onclick = e => { const button = e.target.closest('[data-png]'); if (button) run([+button.dataset.png], false); };
})();
