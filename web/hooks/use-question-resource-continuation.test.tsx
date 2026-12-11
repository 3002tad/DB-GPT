import { act, renderHook } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { resourceSelectionKey as key, useQuestionResourceContinuation } from './use-question-resource-continuation';

const question = { request_id: 'Q', conv_id: 'chat', questions: [{ question: 'Continue?' }] };
function setup(selection = key({ database: null })) {
  const options = { loading: true, conversationId: 'chat' as string | null, selectionKey: selection,
    abort: vi.fn(), clearQuestion: vi.fn(), onContinue: vi.fn().mockResolvedValue(undefined), onError: vi.fn() };
  const hook = renderHook(props => useQuestionResourceContinuation(props), { initialProps: options });
  hook.result.current.capture(selection, 'Phân tích tháng 10');
  return { ...hook, options };
}

describe('resource changes at question continuation', () => {
  it.each(['database', 'knowledge', 'skill', 'connectors', 'files', 'model', 'flow', 'suite', 'legacyFile'])(
    'rebinds %s in a new turn only after the old reader finishes', async field => {
      const h = setup(key({ [field]: null }));
      const send = vi.fn();
      h.rerender({ ...h.options, selectionKey: key({ [field]: ['new'] }) });
      await act(async () => { await h.result.current.reply(question, [['Đã chọn']], send); });
      expect(send).not.toHaveBeenCalled();
      expect(h.options.abort).toHaveBeenCalledTimes(1);
      expect(h.options.onContinue).not.toHaveBeenCalled();
      // A duplicate click while cancellation is settling must not queue twice.
      await act(async () => { await h.result.current.reply(question, [['Đã chọn']], send); });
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
    await act(async () => { await h.result.current.reply(question, [['yes']], vi.fn()); });
    if (action === 'cancel') h.result.current.cancel();
    h.rerender({ ...h.options, loading: false, conversationId: action === 'navigate' ? 'other' : 'chat' });
    expect(h.options.onContinue).not.toHaveBeenCalled();
  });
  it('does not treat set ordering as a resource change', () => {
    expect(key({ files: ['b', 'a'], database: undefined })).toBe(key({ database: null, files: ['a', 'b'] }));
  });
  it('rejects a question belonging to a different chat', async () => {
    const h = setup();
    await expect(h.result.current.reply({ ...question, conv_id: 'other' }, [['yes']], vi.fn())).rejects.toThrow('another conversation');
  });
});
