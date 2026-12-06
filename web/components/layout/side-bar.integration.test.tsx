import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { FunnelmetryIdentityContext } from '@/app/funnelmetry-identity';
import { ChatContext } from '@/app/chat-context';
import SideBar from './side-bar';

vi.mock('next/router', () => ({ useRouter: () => ({ pathname: '/', query: {}, push: vi.fn() }) }));
vi.mock('next/link', () => ({ default: ({ children, href, ...props }: any) => <a href={href} {...props}>{children}</a> }));
vi.mock('next/image', () => ({ default: () => null }));
vi.mock('@/app/chat-context', async () => ({ ChatContext: (await import('react')).createContext({}) }));
vi.mock('@/modules/new-task', () => ({ useStartNewTask: () => vi.fn() }));
vi.mock('@/client/api/chat', () => ({ getHarnessEngines: vi.fn(), saveHarnessEngine: vi.fn() }));
vi.mock('@/client/api/request', () => ({ getDialogueList: vi.fn(), delDialogue: vi.fn() }));
vi.mock('@/client/api/tools/interceptors', () => ({ apiInterceptors: async () => [null, []] }));
vi.mock('@/utils/dashboard-user-message', () => ({ dashboardUserDisplayText: (s: string) => s }));
vi.mock('@/new-components/dashboard/dashboard-i18n', () => ({ dashboardText: (s: string) => s }));
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (s: string) => s, i18n: { language: 'vi' } }) }));

afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals(); vi.unstubAllEnvs(); });

it.each([true, false])('back button works with runtime identity and expanded=%s, without a build origin', expanded => {
  vi.stubEnv('NEXT_PUBLIC_FUNNELMETRY_UI_ORIGIN', '');
  const postMessage = vi.fn();
  vi.stubGlobal('top', {});
  vi.stubGlobal('parent', { postMessage });
  render(
    <FunnelmetryIdentityContext.Provider value={{ integrated: true, role: 'analyst', uiOrigin: 'https://pipeline.example.test' }}>
      <ChatContext.Provider value={{ isMenuExpand: expanded, runningConvIds: [], optimisticConvs: [], unviewedResults: {}, mode: 'light' } as any}>
        <SideBar />
      </ChatContext.Provider>
    </FunnelmetryIdentityContext.Provider>,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Về Funnelmetry' }));
  expect(postMessage).toHaveBeenCalledWith({ type: 'funnelmetry:ai-back' }, 'https://pipeline.example.test');
  expect(postMessage).not.toHaveBeenCalledWith(expect.anything(), '*');
});
