import { defaultMeasures, numericMeasures } from '@/components/chart/autoChart/measure-selection';
import { describe, expect, it } from 'vitest';

describe('chart measures', () => {
  it('separates helper totals and percentages without dropping selectable fields', () => {
    const fields = numericMeasures([{ source: 'facebook', sessions: 20, total_sessions: 100, share_pct: 20 }]);
    expect(fields).toEqual(['sessions', 'total_sessions', 'share_pct']);
    expect(defaultMeasures(fields)).toEqual(['sessions']);
  });
  it('keeps a result consisting of ratios usable, and does not coerce categories or nulls', () => {
    expect(defaultMeasures(['share_pct', 'conversion_rate'])).toEqual(['share_pct', 'conversion_rate']);
    expect(
      numericMeasures([
        { id: '001', count: null, amount: 3 },
        { id: '002', count: null, amount: 4 },
      ]),
    ).toEqual(['amount']);
  });
});
