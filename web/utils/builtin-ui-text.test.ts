import i18n from '@/app/i18n';
import { describe, expect, it } from 'vitest';
import { builtinUiCopy, builtinUiText } from './builtin-ui-text';

describe('built-in UI copy', () => {
  it('provides Vietnamese and English without Chinese leakage in mapped messages', async () => {
    for (const locale of ['vi', 'en']) {
      await i18n.changeLanguage(locale);
      for (const source of Object.keys(builtinUiCopy)) {
        expect(builtinUiText(source)).not.toMatch(/\p{Script=Han}/u);
      }
    }
    await i18n.changeLanguage('vi');
  });
  it('preserves unknown diagnostics, identifiers and Chinese selected explicitly', async () => {
    expect(builtinUiText('SQLSTATE 22012: division by zero')).toBe('SQLSTATE 22012: division by zero');
    await i18n.changeLanguage('zh');
    expect(builtinUiText('已删除')).toBe('已删除');
    await i18n.changeLanguage('vi');
  });
});
