import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import ChatSider from './ChatSider';

const state = vi.hoisted(() => ({ push: vi.fn(), id: 'draft-12345' }));
vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: state.push }),
  useSearchParams: () => new URLSearchParams({ id: state.id, scene: 'chat_agent' }),
}));
vi.mock('@/app/chat-context', async () => ({ ChatContext: (await import('react')).createContext({ mode: 'light', setCurrentDialogInfo: vi.fn() }) }));
vi.mock('@/client/api', () => ({ apiInterceptors: vi.fn(), delDialogue: vi.fn() }));
vi.mock('next/image', () => ({ default: () => <span>icon</span> }));
vi.mock('../../common/AppDefaultIcon', () => ({ default: () => <span>icon</span> }));
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key === 'new_chat' ? 'Hội thoại mới' : key }) }));
afterEach(() => { cleanup(); state.push.mockClear(); });

function show(rows: unknown[]) {
  return render(<ChatSider dialogueList={[null, rows]} refresh={vi.fn()} historyLoading={false} listLoading={false} order={{ current: 0 }} />);
}

it('keeps drafts visible and selectable before the first message', () => {
  show([{ conv_uid: 'draft-12345', chat_mode: 'chat_agent', user_input: '   ', select_param: null }]);
  const row = screen.getByText('Hội thoại mới · draft-12').closest('.group\\/item')!;
  expect(row.getAttribute('aria-current')).toBe('page');
  fireEvent.click(row);
  expect(state.push).toHaveBeenCalledWith('?scene=chat_agent&id=draft-12345');
});

it('names historical native chats from the original question instead of resources', () => {
  const input='[Database: db] [Knowledge: kb] /analysis Phân tích nguồn checkout';
  show([{conv_uid:'prefix-chat',chat_mode:'chat_agent',user_input:input}]);
  expect(screen.getByText('Phân tích nguồn checkout')).toBeTruthy();
  expect(document.body.textContent).not.toContain('[Database:');
  expect(input).toContain('/analysis');
});

it('supports multimodal text, null inputs and long titles without rendering objects', () => {
  const long = 'Phân tích dữ liệu '.repeat(50);
  show([
    { conv_uid: 'empty-12345', chat_mode: 'chat_agent', user_input: null },
    { conv_uid: 'malformed-123', chat_mode: 'chat_agent', user_input: { content: 'unexpected shape' }, select_param: {} },
    { conv_uid: 'rich', chat_mode: 'chat_agent', user_input: { role: 'user', content: [{ type: 'image_url', image_url: {} }, { type: 'text', text: 'Phân tích ảnh' }] } },
    { conv_uid: 'long', chat_mode: 'chat_agent', user_input: long },
  ]);
  expect(screen.getByText('Hội thoại mới · empty-12')).toBeTruthy();
  expect(screen.getByText('Hội thoại mới · malforme')).toBeTruthy();
  expect(screen.getByText('Phân tích ảnh')).toBeTruthy();
  const row = document.querySelector(`[title="${long.trim()}"]`)!;
  expect(row.textContent).toContain(long.trim());
  expect(document.body.textContent).not.toContain('[object Object]');
});

it('replaces draft labels when the refreshed list contains a question', () => {
  const row = { conv_uid: 'draft-12345', chat_mode: 'chat_agent', user_input: '' };
  const view = show([row]);
  view.rerender(<ChatSider dialogueList={[null, [{ ...row, user_input: 'Phân tích tháng 10' }]]} refresh={vi.fn()} historyLoading={false} listLoading={false} order={{ current: 0 }} />);
  expect(screen.queryByText('Hội thoại mới · draft-12')).toBeNull();
  expect(screen.getByText('Phân tích tháng 10')).toBeTruthy();
});

it('admin can inspect foreign history without delete or share mutation controls', () => {
  show([{ conv_uid: 'foreign', chat_mode: 'chat_agent', user_input: 'Hội thoại của Analyst', read_only: true }]);
  expect(screen.getByText('Hội thoại của Analyst')).toBeTruthy();
  expect(document.querySelector('[aria-label="delete"]')).toBeNull();
  expect(document.querySelector('[aria-label="share-alt"]')).toBeNull();
});
