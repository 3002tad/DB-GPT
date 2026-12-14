import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import MobileRunningComposer from './MobileRunningComposer';

vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'vi' } }) }));

it('keeps drafts mounted, allows opening controls and stopping the actual run', () => {
  const stop = vi.fn();
  render(<MobileRunningComposer running onStop={stop}><textarea aria-label='Draft' defaultValue='Follow-up' /></MobileRunningComposer>);
  expect(screen.getByTestId('mobile-composer-details').className).toContain('hidden md:block');
  fireEvent.click(screen.getByRole('button', { name: 'Đang xử lý · Mở ô nhập' }));
  expect(screen.getByTestId('mobile-composer-details').className).not.toContain('hidden');
  expect((screen.getByLabelText('Draft') as HTMLTextAreaElement).value).toBe('Follow-up');
  fireEvent.click(screen.getByRole('button', { name: 'stop_generating' }));
  expect(stop).toHaveBeenCalledOnce();
});

it('restores the composer when not running and collapses on a new run', async () => {
  const { rerender } = render(<MobileRunningComposer running onStop={() => {}}>Controls</MobileRunningComposer>);
  fireEvent.click(screen.getByRole('button', { name: 'Đang xử lý · Mở ô nhập' }));
  rerender(<MobileRunningComposer running={false} onStop={() => {}}>Controls</MobileRunningComposer>);
  expect(screen.queryByRole('button')).toBeNull();
  expect(screen.getByTestId('mobile-composer-details').className).not.toContain('hidden');
  rerender(<MobileRunningComposer running onStop={() => {}}>Controls</MobileRunningComposer>);
  await waitFor(() => expect(screen.getByTestId('mobile-composer-details').className).toContain('hidden md:block'));
});
