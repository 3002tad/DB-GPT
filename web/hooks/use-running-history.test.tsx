import { act, renderHook } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { hasRunningHistory, useRunningHistory } from './use-running-history';
import { restoreSubAgentStates } from './use-subagent-stream';
import { executionStatus } from '@/utils/execution-status';

afterEach(() => { vi.useRealTimers(); });
it('distinguishes a running checkpoint from an incomplete terminal turn', () => {
  const rows = [{ role: 'view', context: JSON.stringify({ execution_status: 'running' }) }];
  expect(hasRunningHistory(rows)).toBe(true);
  expect(hasRunningHistory([...rows, { role: 'view', context: JSON.stringify({ execution_status: 'incomplete' }) }])).toBe(false);
  expect(executionStatus([], false, [], 'running')).toBe('running');
  const agent = [{ agent_id: 'sub', status: 'running', steps: [] }];
  expect(restoreSubAgentStates(agent, 'vi', 'running').sub.status).toBe('running');
  expect(restoreSubAgentStates(agent, 'vi', 'incomplete').sub.status).toBe('failed');
  expect(restoreSubAgentStates([{ agent_id: 'old', status: 'done', result: '**Trạng thái:** thất bại' }], 'vi', 'incomplete').old.status).toBe('failed');
});
it('polls serially, stops at terminal history and stops after navigation', async () => {
  vi.useFakeTimers();
  const refresh = vi.fn().mockResolvedValue(undefined);
  const view = renderHook(({ id, pending }) => useRunningHistory(id, pending, refresh), { initialProps: { id: 'chat', pending: true } });
  await act(async () => { await vi.advanceTimersByTimeAsync(5000); });
  expect(refresh).toHaveBeenCalledTimes(1);
  view.rerender({ id: 'chat', pending: false });
  await act(async () => { await vi.advanceTimersByTimeAsync(15000); });
  expect(refresh).toHaveBeenCalledTimes(1);
  view.rerender({ id: 'chat', pending: true });
  view.unmount();
  await act(async () => { await vi.advanceTimersByTimeAsync(15000); });
  expect(refresh).toHaveBeenCalledTimes(1);
});
