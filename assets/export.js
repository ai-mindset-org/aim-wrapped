/* Сохранение PNG, ZIP и листа в браузере из того же шаблона, что рисует экран. */
(() => {
  if (PNG) return;
  const dialog = $('#list-dialog'), list = $('#list-items'), status = $('#export-status');
  const css = $('style').textContent.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const name = (index, format) => `aim-wrapped-${nn(index + 1)}-${format === 'square' ? '1x1' : '9x16'}.png`;
  const checked = () => [...list.querySelectorAll('input:checked')].map(node => Number(node.value));
  let exporting = false;

  function download(blob, filename) {
    const url = URL.createObjectURL(blob), link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  }

  async function cardImage(index, format) {
    await document.fonts.ready;
    const square = format === 'square';
    const height = square ? 450 : 800;
    const holder = document.createElement('div');
    holder.innerHTML = slideHTML(publicSlide(data.slides[index]), index, data.slides.length, true);
    const card = holder.firstElementChild;
    card.classList.add('cur', 'on');
    if (square) card.classList.add('square');
    card.querySelectorAll('[data-count]').forEach(node => { node.textContent = fmt(Number(node.dataset.count)); });
    card.querySelectorAll('button,.turn-hint').forEach(node => node.remove());
    const content = new XMLSerializer().serializeToString(card);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="450" height="${height}" viewBox="0 0 450 ${height}">
      <foreignObject width="450" height="${height}">
        <div xmlns="http://www.w3.org/1999/xhtml" class="still">
          <div class="app exported palette-${data.style}" style="--red:${data.accent};width:450px;height:${height}px;position:relative;padding:0;display:block">
            <style>${css}</style>${content}
          </div>
        </div>
      </foreignObject>
    </svg>`;
    const image = new Image();
    await new Promise((resolve, reject) => {
      image.onload = resolve;
      image.onerror = () => reject(new Error('Card image could not be decoded'));
      image.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    });
    return image;
  }

  function encodePNG(canvas) {
    return new Promise((resolve, reject) =>
      canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('PNG encoding failed')), 'image/png'));
  }

  async function png(index, format) {
    const image = await cardImage(index, format);
    const canvas = document.createElement('canvas');
    canvas.width = 1080;
    canvas.height = format === 'square' ? 1080 : 1920;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
    if (!ctx.getImageData(540, canvas.height / 2, 1, 1).data[3]) throw new Error('Empty card image');
    return encodePNG(canvas);
  }

  function surface(width, height) {
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = getComputedStyle(document.body).getPropertyValue('--field');
    ctx.fillRect(0, 0, width, height);
    return {canvas, ctx};
  }

  async function board(indices) {
    const {canvas, ctx} = surface(2400, 1350);
    const columns = Math.min(7, indices.length), gap = 20;
    const rows = Math.ceil(indices.length / columns);
    const width = Math.min((canvas.width - 80 - (columns - 1) * gap) / columns,
      (canvas.height - 80 - (rows - 1) * gap) / rows * 9 / 16);
    const height = width * 16 / 9;
    const left = (canvas.width - columns * width - (columns - 1) * gap) / 2;
    const top = (canvas.height - rows * height - (rows - 1) * gap) / 2;
    for (const [i, index] of indices.entries()) {
      ctx.drawImage(await cardImage(index, 'story'), left + i % columns * (width + gap),
        top + Math.floor(i / columns) * (height + gap), width, height);
    }
    return encodePNG(canvas);
  }

  async function collage(indices) {
    const {canvas, ctx} = surface(1080, 1350);
    const gap = 18, height = 1238, largeWidth = height * 9 / 16;
    const smallHeight = (height - gap * 2) / 3, smallWidth = smallHeight * 9 / 16;
    const left = (1080 - largeWidth - (indices.length > 1 ? 20 + smallWidth : 0)) / 2;
    const smallTop = 56 + (height - (indices.length - 1) * smallHeight - (indices.length - 2) * gap) / 2;
    for (const [i, index] of indices.entries()) {
      const image = await cardImage(index, 'story');
      if (i === 0) ctx.drawImage(image, left, 56, largeWidth, height);
      else ctx.drawImage(image, left + largeWidth + 20, smallTop + (i - 1) * (smallHeight + gap), smallWidth, smallHeight);
    }
    return encodePNG(canvas);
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

  async function run(task) {
    if (exporting) return;
    exporting = true;
    status.textContent = t('готовим PNG…','preparing PNG…');
    try {
      const message = await task();
      status.textContent = message || t('готово.', 'done.');
    } catch {
      status.textContent = t('картинка не сохранилась.', 'the image could not be saved.');
    } finally { exporting = false; }
  }

  function selection(action) {
    const indices = checked();
    if (!indices.length) {
      status.textContent = t('выбери хотя бы один экран.', 'select at least one screen.');
      return;
    }
    run(() => action(indices));
  }

  function save(format) {
    const index = cur;
    run(async () => download(await png(index, format), name(index, format)));
  }

  $('#save').textContent = t('сохранить', 'save');
  $('#list-title').textContent = t('сохранить картинкой', 'save image');
  $('#list-hint').textContent = t('личные тексты и названия скрываются в PNG.', 'personal text and names are hidden in PNG.');
  $('#copy-current').textContent = t('копировать PNG', 'copy PNG');
  $('#multiple-label').textContent = t('открытые экраны', 'viewed screens');
  $('#format-label').textContent = t('формат ZIP', 'ZIP format');
  $('#format-both').textContent = t('оба', 'both');
  $('#download-zip').textContent = 'ZIP';
  $('#board-download').textContent = t('борд', 'board');
  $('#collage-download').textContent = t('коллаж', 'collage');
  $('#save').onclick = () => {
    const opened = STILL ? data.slides.length - 1 : progress.opened;
    const visible = data.slides.slice(0, opened + 1);
    list.innerHTML = visible.map((s, i) => `<div class="list-row">
      <label><input type="checkbox" value="${i}"${i === cur ? ' checked' : ''}> ${nn(i + 1)} · ${esc(s.title)}</label></div>`).join('');
    status.textContent = '';
    dialog.showModal();
  };
  $('#save-story').onclick = () => save('story');
  $('#save-square').onclick = () => save('square');
  $('#copy-current').onclick = () => run(async () => {
    const filename = name(cur, 'story'), pending = png(cur, 'story');
    try {
      if (!navigator.clipboard?.write || !window.ClipboardItem) throw new Error('Clipboard unavailable');
      await navigator.clipboard.write([new ClipboardItem({'image/png': pending})]);
      return t('PNG в буфере обмена.', 'PNG copied to clipboard.');
    } catch {
      download(await pending, filename);
      return t('PNG сохранён файлом.', 'PNG saved as a file.');
    }
  });
  $('#download-zip').onclick = () => selection(async indices => {
    const chosen = $('input[name="format"]:checked', dialog).value;
    const formats = chosen === 'both' ? ['story', 'square'] : [chosen];
    const files = [];
    for (const index of indices) {
      for (const format of formats) files.push([name(index, format), await png(index, format)]);
    }
    download(await zip(files), 'aim-wrapped.zip');
  });
  $('#board-download').onclick = () => selection(async indices => {
    download(await board(indices), 'aim-wrapped-board.png');
  });
  $('#collage-download').onclick = () => selection(async indices => {
    download(await collage(indices.slice(0, 4)), 'aim-wrapped-set.png');
  });
})();
