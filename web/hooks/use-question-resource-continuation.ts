import { useEffect, useRef, useState } from 'react';

/** Compare resource references only; never serialize credentials or file bytes. */
export function resourceSelectionKey(value: Record<string, unknown>): string {
  return JSON.stringify(Object.keys(value).sort().map(key => {
    const item = value[key];
    return [key, Array.isArray(item) ? [...item].map(String).sort() : item ?? null];
  }));
}

type Question = { request_id: string; conv_id: string; questions: { question: string }[] };
type Pending = { conv: string; text: string };

/** A run owns immutable tools. Resource changes require a fresh turn, not a
 * textual "I selected it" reply to tools still bound to the original context. */
export function useQuestionResourceContinuation(options: {
  loading: boolean; conversationId: string | null; selectionKey: string;
  abort: () => void; clearQuestion: () => void;
  onContinue: (text: string) => Promise<void>;
  onError: (error: unknown) => void;
}) {
  const current = useRef(options);
  current.current = options;
  const run = useRef<{ key: string; input: string } | null>(null);
  const queue = useRef<Pending | null>(null);
  const submitting = useRef(new Set<string>());
  const [version, wake] = useState(0);

  useEffect(() => {
    const item = queue.current;
    if (!item) return;
    if (item.conv !== options.conversationId) { queue.current = null; return; }
    if (options.loading) return;
    queue.current = null;
    void current.current.onContinue(item.text).catch(error => current.current.onError(error));
  }, [options.loading, options.conversationId, version]);

  return {
    resourcesChanged: !!run.current && run.current.key !== options.selectionKey,
    capture: (key: string, input: string) => { run.current = { key, input }; },
    cancel: () => { queue.current = null; run.current = null; },
    reply: async (question: Question, answers: string[][], sendReply: () => Promise<void>) => {
      if (submitting.current.has(question.request_id) || queue.current) return;
      if (question.conv_id !== current.current.conversationId) throw new Error('This question belongs to another conversation.');
      if (answers.length !== question.questions.length) throw new Error('Answer every question before continuing.');
      submitting.current.add(question.request_id);
      try {
        const original = run.current;
        if (!original || original.key === current.current.selectionKey) {
          await sendReply();
          return;
        }
        queue.current = {
          conv: question.conv_id,
          text: `${original.input}\n\nContinue the original task using the currently attached resources. The previous run was stopped to refresh its resource bindings. User answers:\n${question.questions.map((q, i) => `${q.question}\n${answers[i].join('; ')}`).join('\n\n')}`,
        };
        current.current.clearQuestion();
        current.current.abort();
        wake(n => n + 1);
      } finally { submitting.current.delete(question.request_id); }
    },
  };
}
