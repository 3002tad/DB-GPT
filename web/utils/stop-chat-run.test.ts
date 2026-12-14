import { expect, it, vi } from 'vitest';
import { stopChatRun } from './stop-chat-run';

it('only stops the captured delivery when navigation happens during the request', async () => {
  const old = new AbortController(), current = new AbortController();
  let selected = 'old';
  let acknowledge!: () => void;
  const restore = vi.fn();
  const run = stopChatRun({ conversationId: 'old', controller: old,
    stopBackend: () => new Promise<void>(resolve => { acknowledge = resolve; }),
    isCurrent: () => selected === 'old', restore });
  selected = 'new';
  acknowledge();
  await run;
  expect(old.signal.aborted).toBe(true);
  expect(current.signal.aborted).toBe(false);
  expect(restore).not.toHaveBeenCalled();
});

it('restores the current chat after acknowledged stop', async () => {
  const controller = new AbortController();
  const restore = vi.fn().mockResolvedValue(undefined);
  await stopChatRun({ conversationId: 'chat', controller, stopBackend: async () => {}, isCurrent: () => true, restore });
  expect(controller.signal.aborted).toBe(true);
  expect(restore).toHaveBeenCalledWith('chat');
});

it('keeps delivery intact when the backend refuses to acknowledge stop', async () => {
  const controller = new AbortController();
  const restore = vi.fn();
  await expect(stopChatRun({ conversationId: 'chat', controller,
    stopBackend: async () => { throw new Error('still stopping'); }, isCurrent: () => true, restore })).rejects.toThrow('still stopping');
  expect(controller.signal.aborted).toBe(false);
  expect(restore).not.toHaveBeenCalled();
});
