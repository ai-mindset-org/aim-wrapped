/* Силуэт из строк с фазовым сдвигом, как на обложке деки AI Mindset. */
function personalArt(slide) {
  const width = slide.art[0]?.length || 47;
  const initials = slide.name.trim().split(/\s+/).slice(0, 3).map(word => Array.from(word)[0]).join('').toUpperCase();
  const signature = '[ ' + initials + ' · ' + slide.artKey.toUpperCase() + ' ]';
  const center = text => ' '.repeat(Math.max(0, Math.floor((width - text.length) / 2))) + text;
  return [...slide.art, '', center(signature)];
}

function rollingRows(rows) {
  return rows.map((row, i) => '<div style="--phase:' + (i * -.035) + 's"><span>' + (esc(row) || ' ') + '</span></div>').join('');
}
