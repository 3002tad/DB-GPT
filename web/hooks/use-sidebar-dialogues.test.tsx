import { act, renderHook, waitFor } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { useSidebarDialogues } from './use-sidebar-dialogues';

const api = vi.hoisted(() => ({ list: vi.fn() }));
vi.mock('@/client/api/request', () => ({ getDialogueList: api.list }));
vi.mock('@/client/api/tools/interceptors', () => ({ apiInterceptors: (promise: unknown) => promise }));
const chat = { conv_uid: 'a', chat_mode: 'chat_react_agent' };
afterEach(() => { vi.restoreAllMocks(); api.list.mockReset(); });

it('does not resurrect a deleted chat from an already running refresh', async () => {
  api.list.mockResolvedValueOnce([null, [chat]]);
  const { result } = renderHook(() => useSidebarDialogues(true, 0));
  await waitFor(() => expect(result.current.dialogueList).toHaveLength(1));
  let finish!: (value: unknown) => void;
  api.list.mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
  act(() => { result.current.refreshDialogues(); });
  act(() => { result.current.removeDialogue('a'); });
  expect(result.current.dialogueList).toEqual([]);
  await act(async () => { finish([null, [chat, { ...chat, conv_uid: 'b' }]]); });
  expect(result.current.dialogueList.map(item => item.conv_uid)).toEqual(['b']);
});

it('does not fetch on unrelated renders or repeated focus/visibility events', async () => {
  api.list.mockResolvedValue([null, [chat]]);
  const { rerender } = renderHook(({ version }) => useSidebarDialogues(true, version), { initialProps: { version: 0 } });
  await waitFor(() => expect(api.list).toHaveBeenCalledTimes(1));
  rerender({ version: 0 });
  act(() => {
    window.dispatchEvent(new Event('focus'));
    document.dispatchEvent(new Event('visibilitychange'));
  });
  expect(api.list).toHaveBeenCalledTimes(1);
});

it('refreshes stale external chats quietly and coalesces return events', async () => {
  let now = 100_000;
  vi.spyOn(Date, 'now').mockImplementation(() => now);
  api.list.mockResolvedValueOnce([null, [chat]]);
  const { result } = renderHook(() => useSidebarDialogues(true, 0));
  await waitFor(() => expect(result.current.dialogueList).toHaveLength(1));
  now += 61_000;
  let finish!: (value: unknown) => void;
  api.list.mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
  act(() => {
    window.dispatchEvent(new Event('focus'));
    document.dispatchEvent(new Event('visibilitychange'));
  });
  expect(api.list).toHaveBeenCalledTimes(2);
  expect(result.current.loadingDialogues).toBe(false);
  expect(result.current.dialogueList).toHaveLength(1);
  await act(async () => { finish([null, [chat, { ...chat, conv_uid: 'b' }]]); });
  expect(result.current.dialogueList).toHaveLength(2);
});

it('queues one fresh fetch when explicit invalidations occur during a request', async () => {
  let finish!: (value: unknown) => void;
  api.list.mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }))
    .mockResolvedValue([null, [chat]]);
  const { result, rerender } = renderHook(({ version }) => useSidebarDialogues(true, version), { initialProps: { version: 0 } });
  rerender({ version: 1 });
  rerender({ version: 2 });
  expect(api.list).toHaveBeenCalledTimes(1);
  await act(async () => { finish([null, []]); });
  await waitFor(() => expect(result.current.dialogueList).toHaveLength(1));
  expect(api.list).toHaveBeenCalledTimes(2);
});

it('keeps the visible list on refresh failure and ignores results after disabling', async () => {
  api.list.mockResolvedValueOnce([null, [chat]]).mockResolvedValueOnce([new Error('offline'), null]);
  const { result, rerender } = renderHook(({ enabled, version }) => useSidebarDialogues(enabled, version), { initialProps: { enabled: true, version: 0 } });
  await waitFor(() => expect(result.current.dialogueList).toHaveLength(1));
  rerender({ enabled: true, version: 1 });
  await waitFor(() => expect(api.list).toHaveBeenCalledTimes(2));
  expect(result.current.dialogueList).toHaveLength(1);
  let finish!: (value: unknown) => void;
  api.list.mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
  rerender({ enabled: true, version: 2 });
  rerender({ enabled: false, version: 2 });
  await act(async () => { finish([null, [chat]]); });
  expect(result.current.dialogueList).toEqual([]);
});
