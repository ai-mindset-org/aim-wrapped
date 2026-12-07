function columns(values, glyph, height = 13) {
  const peak = Math.max(1, ...values.filter(value => value != null));
  const levels = values.map(value => value > 0 ? Math.max(1, Math.round(height * value / peak)) : 0);
  return values.map((value, i) => Array.from({ length: height }, (_, row) => {
    if (row === height - 1 && value == null) return ' · ';
    if (row === height - 1 && value === 0) return ' _ ';
    return height - row <= levels[i] ? glyph : '   ';
  }));
}
