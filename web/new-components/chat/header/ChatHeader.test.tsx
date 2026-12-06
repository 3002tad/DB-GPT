import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { ChatContentContext } from '@/pages/chat';
import ChatHeader from './ChatHeader';

vi.mock('@/pages/chat', async () => ({ ChatContentContext: (await import('react')).createContext({}) }));
vi.mock('@/client/api', () => ({ apiInterceptors: vi.fn(), collectApp: vi.fn(), unCollectApp: vi.fn() }));
vi.mock('@/hooks/use-ui-text', () => ({ useUiText: () => (_: string, english: string) => english }));
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key }) }));
vi.mock('../../common/AppDefaultIcon', () => ({ default: () => <span>icon</span> }));
afterEach(cleanup);

it.each([true, false])('retains long app titles with a CSS constrained header, sticky=%s', sticky => {
  const name = 'Funnelmetry Commerce Team '.repeat(12).trim();
  const description = 'Phối hợp truy vấn SQL và tính toán Python. '.repeat(20).trim();
  render(<ChatContentContext.Provider value={{ appInfo: {
    app_name: name, app_describe: description, team_mode: 'auto_plan',
  } } as any}><ChatHeader isScrollToTop={sticky} /></ChatContentContext.Provider>);
  const title = screen.getByTitle(name);
  expect(title.textContent).toBe(name);
  expect(title.classList.contains('truncate')).toBe(true);
  expect(title.parentElement?.classList.contains('min-w-0')).toBe(true);
  if (!sticky) expect(screen.getByTitle(description).textContent).toBe(description);
  expect(screen.getByText('auto_plan')).toBeTruthy();
});
