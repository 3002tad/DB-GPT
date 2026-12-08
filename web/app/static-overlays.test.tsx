import { Modal } from 'antd';
import viVN from 'antd/locale/vi_VN';
import enUS from 'antd/locale/en_US';
import { act, cleanup, screen } from '@testing-library/react';
import { afterEach, expect, it } from 'vitest';
import { configureStaticOverlays } from './static-overlays';
import i18n from './i18n';
import { connectionFailureMessage } from '@/lib/request-error';

afterEach(async () => {
  await act(async () => { Modal.destroyAll(); });
  cleanup();
});

it('static confirmations use the current locale for their buttons', async () => {
  for (const locale of [viVN, enUS]) {
    const reset = configureStaticOverlays(locale, {});
    await act(async () => { Modal.confirm({ title: 'Confirm deletion' }); });
    expect(await screen.findByRole('button', { name: locale.Modal!.cancelText! })).toBeTruthy();
    expect(await screen.findByRole('button', { name: locale.Modal!.okText! })).toBeTruthy();
    await act(async () => { Modal.destroyAll(); });
    reset();
  }
});

it('network errors follow locale and retain cancellation behavior', async () => {
  await i18n.changeLanguage('vi');
  expect(connectionFailureMessage(new Error('timeout'))).toContain('thời gian chờ');
  expect(connectionFailureMessage(new Error('failed to fetch'))).toContain('Không thể kết nối');
  const cancelled = new Error();
  cancelled.name = 'AbortError';
  expect(connectionFailureMessage(cancelled)).toBeNull();
  await i18n.changeLanguage('en');
  expect(connectionFailureMessage(new Error('timeout'))).toContain('timed out');
  await i18n.changeLanguage('vi');
});
