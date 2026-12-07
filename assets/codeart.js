function columns(values, glyph, height = 13) {
  const peak = Math.max(1, ...values.filter(value => value != null));
  const levels = values.map(value => value > 0 ? Math.max(1, Math.round(height * value / peak)) : 0);
  return values.map((value, i) => Array.from({ length: height }, (_, row) => {
    if (row === height - 1 && value == null) return ' · ';
    if (row === height - 1 && value === 0) return ' _ ';
    return height - row <= levels[i] ? glyph : '   ';
  }));
}

const entryNumbers = entries => entries.map(row => parseFloat(row.value.replace(/\s/g, '')) || 0);
const numberSeries = {
  big: slide => [...String(slide.number)].map(Number),
  metrics: slide => slide.values,
  heat: slide => slide.heat[0].map((_, i) => slide.heat.reduce((sum, row) => sum + row[i], 0)),
  results: slide => entryNumbers(slide.entries),
  groups: slide => slide.groups.flatMap(([, rows]) => entryNumbers(rows)),
  quarters: slide => slide.rows.flatMap(row => row.stats.map(([value]) => value)),
};

function numberBackdrop(slide) {
  const values = numberSeries[slide.type]?.(slide);
  if (!values) return '';
  const rowCount = 15, colCount = 36;
  const series = values.length ? values : [0];
  const peak = Math.max(1, ...series.filter(Number.isFinite));
  const salt = [...slide.id].reduce((sum, char) => sum + char.charCodeAt(0), 0);
  const levels = Array.from({length: colCount}, (_, x) => {
    const index = x / (colCount - 1) * (series.length - 1);
    const left = series[Math.floor(index)] || 0, right = series[Math.ceil(index)] || 0;
    const fraction = index % 1;
    return 2 + 9 * (left + (right - left) * fraction) / peak;
  });
  const rows = Array.from({length: rowCount}, (_, y) => levels.map((level, x) => {
    const distance = Math.abs(rowCount - y - level);
    if (distance < .8) return '+';
    if (distance < 3.5 && (x + y + salt) % 3 === 0) return '=';
    return x % 4 === 0 && y % 2 === 0 ? '·' : ' ';
  }).join(''));
  return `<pre class="number-backdrop" aria-hidden="true">${rows.join('\n')}</pre>`;
}
