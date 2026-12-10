/** Numeric measures remain selectable; default to ordinary measures when the
 * result also includes percentage/denominator helper columns. */
export function numericMeasures(rows: Record<string, unknown>[]): string[] {
  const keys = Array.from(new Set(rows.flatMap(row => Object.keys(row))));
  return keys.filter(key => {
    const values = rows.map(row => row[key]).filter(value => value !== null && value !== undefined);
    return values.length > 0 && values.every(value => typeof value === 'number' && Number.isFinite(value));
  });
}

export function defaultMeasures(fields: string[]): string[] {
  const ordinary = fields.filter(field => !/(^|_)(total|pct|percent|percentage|share|ratio|rate)(_|$)/i.test(field));
  return ordinary.length ? ordinary : fields;
}
