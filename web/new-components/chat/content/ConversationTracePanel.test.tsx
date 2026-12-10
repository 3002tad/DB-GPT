import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import ConversationTracePanel from './ConversationTracePanel';

const api = vi.hoisted(() => ({ list: vi.fn(), tree: vi.fn(), usage: vi.fn() }));
vi.mock('@/client/api', () => ({
  apiInterceptors: async (request: Promise<unknown>) => [null, await request],
  searchObservabilityTraces: api.list,
  getObservabilityTrace: api.tree,
  getConversationUsage: api.usage,
}));
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'vi' } }) }));
vi.mock('@/hooks/use-ui-text', () => ({ useUiText: () => (_zh: string, en: string) => en }));

it('does not restore the previous conversation trace list after switching conversations', async () => {
  let finishOld: (value: unknown) => void = () => {};
  api.list.mockImplementation(({ conversation_id }: { conversation_id: string }) =>
    conversation_id === 'old'
      ? new Promise(resolve => {
          finishOld = resolve;
        })
      : Promise.resolve([{ trace_id: 'new', root_operation_name: 'New trace' }]),
  );
  api.tree.mockResolvedValue(null);
  api.usage.mockResolvedValue(null);
  const view = render(<ConversationTracePanel conversationId='old' />);
  view.rerender(<ConversationTracePanel conversationId='new' />);
  await waitFor(() => expect(api.tree).toHaveBeenCalledWith('new', 'new'));
  await act(async () => finishOld([{ trace_id: 'old', root_operation_name: 'Old trace' }]));
  expect(api.tree).not.toHaveBeenCalledWith('old', 'new');
});

it('clears the previous tree while loading a newly selected trace', async () => {
  api.list.mockResolvedValue([
    { trace_id: 'a', root_operation_name: 'Trace A' },
    { trace_id: 'b', root_operation_name: 'Trace B' },
  ]);
  api.tree.mockImplementation((id: string) =>
    id === 'a'
      ? Promise.resolve({
          root: {
            span_id: 'a',
            operation_name: 'agent.generate_reply',
            metadata: { received_message: { content: 'old-question' } },
          },
        })
      : new Promise(() => {}),
  );
  api.usage.mockResolvedValue(null);
  render(<ConversationTracePanel conversationId='chat' />);
  await screen.findByText('old-question');
  fireEvent.change(screen.getByRole('combobox'), { target: { value: 'b' } });
  await waitFor(() => expect(screen.queryByText('old-question')).toBeNull());
});
