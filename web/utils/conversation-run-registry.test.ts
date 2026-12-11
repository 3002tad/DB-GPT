import { expect, it } from 'vitest';
import { replayFromHistory } from './conversation-replay';
import { ConversationRunRegistry } from './conversation-run-registry';

it('retains A question/Stop while B runs and ignores late closure of another question', () => {
  const registry = new ConversationRunRegistry();
  const a = new AbortController(),
    b = new AbortController();
  registry.start('A', a);
  registry.start('B', b);
  registry.event('A', { type: 'question.asked', request_id: 'one' });
  registry.event('A', { type: 'question.asked', request_id: 'two' });
  registry.event('A', { type: 'question.replied', request_id: 'one' });
  registry.event('A', { type: 'model.progress', calls: 7 });
  expect(registry.get('A')?.question.request_id).toBe('two');
  expect(registry.get('B')?.question).toBeUndefined();
  expect(registry.get('B')?.progress).toBeUndefined();
  expect(registry.get('A')?.progress).toEqual({ calls: 7, estimatedCalls: null });
  registry.stop('A');
  expect(a.signal.aborted).toBe(true);
  expect(b.signal.aborted).toBe(false);
  registry.finish('A', b);
  expect(registry.get('A')).toBeDefined();
  registry.finish('A', a);
  expect(registry.get('A')).toBeUndefined();
  registry.stopAll();
  expect(b.signal.aborted).toBe(true);
});

it('does not apply delayed events from the stream replaced during resource rebinding', () => {
  const registry = new ConversationRunRegistry();
  const old = new AbortController(),
    current = new AbortController();
  registry.start('chat', old);
  registry.start('chat', current, { user_input: 'original' }, 'bound-resources');
  registry.event('chat', { type: 'question.asked', request_id: 'old' }, old);
  registry.event('chat', { type: 'model.progress', calls: 99 }, old);
  registry.finish('chat', old);
  expect(registry.get('chat')?.question).toBeUndefined();
  expect(registry.get('chat')?.progress).toBeUndefined();
  expect(registry.get('chat')?.resourceKey).toBe('bound-resources');
  registry.event('chat', { type: 'model.progress', calls: 2, estimated_calls: 10 }, current);
  expect(registry.get('chat')?.progress).toEqual({ calls: 2, estimatedCalls: 10 });
});

it('retains a background question while a live reader waits, then waits for abort cleanup', async () => {
  const registry = new ConversationRunRegistry();
  const a = new AbortController(),
    b = new AbortController();
  registry.start('A', a);
  registry.start('B', b);
  let source!: ReadableStreamDefaultController<any>;
  const reader = new ReadableStream({
    start(controller) {
      source = controller;
    },
  }).getReader();
  let cleanup!: () => void;
  const settling = new Promise<void>(resolve => {
    cleanup = resolve;
  });
  a.signal.addEventListener('abort', () => {
    void reader.cancel();
  });
  const finished = (async () => {
    try {
      for (;;) {
        const result = await reader.read();
        if (result.done) break;
        registry.event('A', result.value, a);
      }
    } finally {
      await settling;
      registry.finish('A', a);
    }
  })();
  source.enqueue({ type: 'question.asked', request_id: 'background' });
  await Promise.resolve();
  expect(registry.get('A')?.question.request_id).toBe('background');
  expect(registry.get('B')?.question).toBeUndefined();
  registry.stop('A');
  await Promise.resolve();
  expect(registry.get('A')).toBeDefined(); // cancellation has not settled yet
  expect(b.signal.aborted).toBe(false);
  cleanup();
  await finished;
  expect(registry.get('A')).toBeUndefined();
  expect(registry.get('B')).toBeDefined();
});

it('replays the exact persisted file and connector bindings, never a previous turn', () => {
  const ext = { database_name: 'demo', file_ids: ['file-1'], connector_ids: ['connector-1'] };
  const history = [
    { role: 'human', context: 'Analyze this' },
    {
      role: 'view',
      context: JSON.stringify({
        type: 'react-agent',
        model_name: 'fixture',
        resource_context: { replay_ext_info: ext },
      }),
    },
  ];
  expect(replayFromHistory(history)).toMatchObject({ version: 2, user_input: 'Analyze this', ext_info: ext });
  expect(replayFromHistory([...history, { role: 'human', context: 'Another task' }])).toBeNull();
  expect(replayFromHistory([{ role: 'view', context: 'old plain answer' }])).toBeNull();
});
