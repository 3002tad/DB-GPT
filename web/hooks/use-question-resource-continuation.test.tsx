import { act, renderHook } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { resourceSelectionKey as key, useQuestionResourceContinuation } from './use-question-resource-continuation';

const question = { request_id: 'Q', conv_id: 'chat', questions: [{ question: 'Continue?' }] };
function setup(selection = key({ database: null })) {
  const options = {
    loading: true,
    conversationId: 'chat' as string | null,
    selectionKey: selection,
    abort: vi.fn(),
    clearQuestion: vi.fn(),
    onContinue: vi.fn().mockResolvedValue(undefined),
    onError: vi.fn(),
  };
  const hook = renderHook(props => useQuestionResourceContinuation(props), { initialProps: options });
  hook.result.current.capture(selection, 'Phân tích tháng 10');
  return { ...hook, options };
}

describe('resource changes at question continuation', () => {
  it('does not revive a continuation cancelled while awaiting backend stop', async () => {
    const h = setup();
    let acknowledge!: () => void;
    const abort = vi.fn(() => new Promise<void>(resolve => { acknowledge = resolve; }));
    h.rerender({ ...h.options, selectionKey: 'new', abort });
    let reply!: Promise<void>;
    await act(async () => { reply = h.result.current.reply(question, [['yes']], vi.fn()); });
    act(() => h.result.current.cancel());
    await act(async () => { acknowledge(); await reply; });
    h.rerender({ ...h.options, selectionKey: 'new', abort, loading: false });
    expect(h.options.onContinue).not.toHaveBeenCalled();
  });
  it('waits for server stop acknowledgement before queuing a replacement', async () => {
    const h = setup();
    let acknowledge!: () => void;
    const abort = vi.fn(() => new Promise<void>(resolve => { acknowledge = resolve; }));
    h.rerender({ ...h.options, selectionKey: 'new', abort });
    let reply!: Promise<void>;
    await act(async () => { reply = h.result.current.reply(question, [['yes']], vi.fn()); });
    h.rerender({ ...h.options, selectionKey: 'new', abort, loading: false });
    expect(h.options.onContinue).not.toHaveBeenCalled();
    await act(async () => { acknowledge(); await reply; });
    expect(h.options.onContinue).toHaveBeenCalledOnce();
  });
  it('does not resurrect a failed queued send after leaving the conversation', async () => {
    const h = setup();
    let finish!: (accepted: boolean) => void;
    h.options.onContinue.mockImplementation(
      () =>
        new Promise(resolve => {
          finish = resolve;
        }),
    );
    h.rerender({ ...h.options, selectionKey: 'new' });
    await act(async () => {
      await h.result.current.reply(question, [['yes']], vi.fn());
    });
    await act(async () => {
      h.rerender({ ...h.options, selectionKey: 'new', loading: false });
    });
    await act(async () => {
      h.result.current.cancel();
      finish(false);
    });
    expect(h.result.current.blocked).toBe(false);
    await act(async () => {
      h.result.current.retry();
    });
    expect(h.options.onContinue).toHaveBeenCalledTimes(1);
  });
  it('keeps a blocked continuation for explicit retry, without an automatic loop', async () => {
    const h = setup();
    h.options.onContinue.mockResolvedValueOnce(false as any).mockResolvedValueOnce(true as any);
    h.rerender({ ...h.options, selectionKey: 'new' });
    await act(async () => {
      await h.result.current.reply(question, [['yes']], vi.fn());
    });
    await act(async () => {
      h.rerender({ ...h.options, selectionKey: 'new', loading: false });
    });
    expect(h.result.current.blocked).toBe(true);
    h.rerender({ ...h.options, selectionKey: 'new', loading: true });
    await act(async () => {
      h.rerender({ ...h.options, selectionKey: 'new', loading: false });
    });
    expect(h.options.onContinue).toHaveBeenCalledTimes(1);
    await act(async () => {
      h.result.current.retry();
    });
    expect(h.options.onContinue).toHaveBeenCalledTimes(2);
    expect(h.result.current.blocked).toBe(false);
  });
  it('waits for the send mutex, not just the SSE loading flag, before consuming continuation', async () => {
    let loading = true;
    let sendSettled = false;
    let unlock!: () => void;
    const oldSend = new Promise<void>(resolve => {
      unlock = resolve;
    });
    const continued = vi.fn();
    const options = {
      loading: true,
      conversationId: 'chat',
      selectionKey: 'before',
      abort: vi.fn(() => {
        loading = false;
      }),
      clearQuestion: vi.fn(),
      onContinue: async () => {
        if (!sendSettled) throw new Error('send lock held');
        continued();
      },
      onError: vi.fn(),
    };
    const hook = renderHook(props => useQuestionResourceContinuation(props), { initialProps: options });
    hook.result.current.capture('before', 'original question');
    hook.rerender({ ...options, selectionKey: 'after' });
    await act(async () => {
      await hook.result.current.reply(question, [['selected']], vi.fn());
    });
    hook.rerender({ ...options, selectionKey: 'after', loading: loading || !sendSettled });
    expect(continued).not.toHaveBeenCalled();
    await act(async () => {
      unlock();
      await oldSend;
      sendSettled = true;
    });
    hook.rerender({ ...options, selectionKey: 'after', loading: loading || !sendSettled });
    expect(continued).toHaveBeenCalledTimes(1);
    expect(options.onError).not.toHaveBeenCalled();
  });
  it.each(['database', 'knowledge', 'skill', 'connectors', 'files', 'model', 'flow', 'suite', 'legacyFile'])(
    'rebinds %s in a new turn only after the old reader finishes',
    async field => {
      const h = setup(key({ [field]: null }));
      const send = vi.fn();
      h.rerender({ ...h.options, selectionKey: key({ [field]: ['new'] }) });
      await act(async () => {
        await h.result.current.reply(question, [['Đã chọn']], send);
      });
      expect(send).not.toHaveBeenCalled();
      expect(h.options.abort).toHaveBeenCalledTimes(1);
      expect(h.options.onContinue).not.toHaveBeenCalled();
      // A duplicate click while cancellation is settling must not queue twice.
      await act(async () => {
        await h.result.current.reply(question, [['Đã chọn']], send);
      });
      h.rerender({ ...h.options, selectionKey: key({ [field]: ['new'] }), loading: false });
      expect(h.options.onContinue).toHaveBeenCalledTimes(1);
      expect(h.options.onContinue.mock.calls[0][0]).toContain('Phân tích tháng 10');
      expect(h.options.onContinue.mock.calls[0][0]).toContain('Đã chọn');
    },
  );
  it('keeps ordinary replies on the same run and propagates API failure', async () => {
    const h = setup();
    const send = vi.fn().mockRejectedValue(new Error('HTTP 403'));
    await expect(h.result.current.reply(question, [['yes']], send)).rejects.toThrow('HTTP 403');
    expect(h.options.abort).not.toHaveBeenCalled();
    expect(h.options.clearQuestion).not.toHaveBeenCalled();
  });
  it.each(['navigate', 'cancel'])('does not start an old queued turn after %s', async action => {
    const h = setup();
    h.rerender({ ...h.options, selectionKey: key({ database: 'new' }) });
    await act(async () => {
      await h.result.current.reply(question, [['yes']], vi.fn());
    });
    if (action === 'cancel') h.result.current.cancel();
    h.rerender({ ...h.options, loading: false, conversationId: action === 'navigate' ? 'other' : 'chat' });
    expect(h.options.onContinue).not.toHaveBeenCalled();
  });
  it('does not treat set ordering as a resource change', () => {
    expect(key({ files: ['b', 'a'], database: undefined })).toBe(key({ database: null, files: ['a', 'b'] }));
  });
  it('rejects a question belonging to a different chat', async () => {
    const h = setup();
    await expect(h.result.current.reply({ ...question, conv_id: 'other' }, [['yes']], vi.fn())).rejects.toThrow(
      'another conversation',
    );
  });
});
