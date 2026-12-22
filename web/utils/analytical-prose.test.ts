import { expect, test } from 'vitest';
import { analyticalProse } from './analytical-prose';

test('localizes mixed analytical narration in saved and streamed Vietnamese text', () => {
  expect(analyticalProse('Đọc theo梯度; bộ gap chỉ覆盖 1–5/11.', 'vi')).toBe('Đọc theo mức biến thiên; bộ gap chỉ bao phủ 1–5/11.');
  expect(analyticalProse('覆盖', 'zh')).toBe('覆盖');
  expect(analyticalProse('覆盖', 'en')).toBe('覆盖');
});

test('preserves identifiers, quotes, destinations, code and unknown source names', () => {
  const source = '`覆盖` "梯度" [覆盖](/images/覆盖.png) https://example.com/覆盖\n> 覆盖\n```sql\nSELECT 覆盖\n```\n    覆盖\n中国商店';
  expect(analyticalProse(source, 'vi')).toBe(source);
  expect(analyticalProse('~~Covered~~ và “覆盖”', 'vi')).toBe('~~Covered~~ và “覆盖”');
  expect(analyticalProse('table_覆盖 schema.覆盖 覆盖_field /覆盖', 'vi')).toBe('table_覆盖 schema.覆盖 覆盖_field /覆盖');
});
