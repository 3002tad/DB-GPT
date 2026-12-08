import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import ConversationsPage from '@/pages/conversations';

const fixture = vi.hoisted(() => ({
  list: vi.fn().mockResolvedValue({ items: [
    { conv_uid: 'api-benchmark', user_input: '[Database: db] [Knowledge: kb] /analysis API benchmark', chat_mode: 'chat_react_agent', read_only: true },
    { conv_uid: 'own-workflow', user_input: 'My workflow', chat_mode: 'chat_flow', read_only: false },
  ], page: 1, total_count: 2, total_pages: 1 }),
  push: vi.fn(),
}));
vi.mock('next/router', () => ({ useRouter: () => ({ push: fixture.push }) }));
vi.mock('@/client/api', () => ({
  getDialogueListPaged: (...args: unknown[]) => fixture.list(...args),
  apiInterceptors: async (request: Promise<unknown>) => [null, await request],
  delDialogue: vi.fn(),
}));
vi.mock('ahooks', async () => {
  const React = await import('react');
  return { useRequest: (service: () => Promise<unknown>, options: { onSuccess: (data: unknown) => void }) => {
    React.useEffect(() => { void service().then(options.onSuccess); }, []);
    return { loading: false, run: vi.fn() };
  } };
});
vi.mock('@/app/chat-context', async () => ({ ChatContext: (await import('react')).createContext({
  unviewedResults: {}, runningConvIds: [], clearConvAttention: vi.fn(),
}) }));
vi.mock('@/components/layout/unviewed-result-dot', () => ({ default: () => null }));
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key }) }));

afterEach(cleanup);

it('lists API and workflow conversations and hides mutation controls on inspected chats', async () => {
  render(<ConversationsPage />);
  await screen.findByText('API benchmark');
  expect(fixture.list).toHaveBeenCalledWith({}, 1, 20);
  expect(screen.getByText('My workflow')).toBeTruthy();
  // Only the owned conversation has a delete control.
  expect(document.querySelectorAll('[aria-label="delete"]')).toHaveLength(1);
  fireEvent.click(screen.getByText('API benchmark'));
  await waitFor(() => expect(fixture.push).toHaveBeenCalledWith('/?id=api-benchmark'));
});
