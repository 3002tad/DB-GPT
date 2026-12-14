import { useEffect, useRef, useState } from 'react';

/** Compare resource references only; never serialize credentials or file bytes. */
export function resourceSelectionKey(value: Record<string, unknown>): string {
  return JSON.stringify(
    Object.keys(value)
      .sort()
      .map(key => {
        const item = value[key];
        return [key, Array.isArray(item) ? [...item].map(String).sort() : (item ?? null)];
      }),
  );
}

type Question = { request_id: string; conv_id: string; questions: { question: string }[] };
type Pending = { conv: string; text: string };

/** A run owns immutable tools. Resource changes require a fresh turn, not a
 * textual "I selected it" reply to tools still bound to the original context. */
export function useQuestionResourceContinuation(options: {
  loading: boolean;
  conversationId: string | null;
  selectionKey: string;
  abort: () => void | Promise<void>;
  clearQuestion: () => void;
  onContinue: (text: string) => Promise<boolean | void>;
  onError: (error: unknown) => void;
}) {
  const current = useRef(options);
  current.current = options;
  const run = useRef<{ key: string; input: string } | null>(null);
  const queue = useRef<Pending | null>(null);
  const submitting = useRef(new Set<string>());
  const [version, wake] = useState(0);
  const [blocked, setBlocked] = useState(false);
  const needsRetry = useRef(false);
  const generation = useRef(0);

  useEffect(() => {
    const item = queue.current;
    if (!item) return;
    if (item.conv !== options.conversationId) {
      queue.current = null;
      return;
    }
    if (options.loading || needsRetry.current) return;
    queue.current = null;
    setBlocked(false);
    const attempt = generation.current;
    void current.current
      .onContinue(item.text)
      .then(accepted => {
        if (attempt !== generation.current) return;
        if (accepted === false && current.current.conversationId === item.conv) {
          queue.current = item;
          needsRetry.current = true;
          setBlocked(true);
        }
      })
      .catch(error => {
        if (attempt !== generation.current) return;
        if (current.current.conversationId === item.conv) {
          queue.current = item;
          needsRetry.current = true;
          setBlocked(true);
        }
        current.current.onError(error);
      });
  }, [options.loading, options.conversationId, version]);

  return {
    blocked,
    retry: () => {
      needsRetry.current = false;
      setBlocked(false);
      wake(n => n + 1);
    },
    resourcesChanged: !!run.current && run.current.key !== options.selectionKey,
    capture: (key: string, input: string) => {
      run.current = { key, input };
    },
    cancel: () => {
      generation.current++;
      queue.current = null;
      run.current = null;
      needsRetry.current = false;
      setBlocked(false);
    },
    reply: async (question: Question, answers: string[][], sendReply: () => Promise<void>) => {
      if (submitting.current.has(question.request_id) || queue.current) return;
      if (question.conv_id !== current.current.conversationId)
        throw new Error('This question belongs to another conversation.');
      if (answers.length !== question.questions.length) throw new Error('Answer every question before continuing.');
      submitting.current.add(question.request_id);
      try {
        const original = run.current;
        const attempt = generation.current;
        if (!original || original.key === current.current.selectionKey) {
          await sendReply();
          return;
        }
        // Await backend cancellation and checkpoint cleanup before submitting
        // a new turn with refreshed tools into the same conversation.
        await current.current.abort();
        if (attempt !== generation.current || question.conv_id !== current.current.conversationId) return;
        queue.current = {
          conv: question.conv_id,
          text: `${original.input}\n\nContinue the original task using the currently attached resources. The previous run was stopped to refresh its resource bindings. User answers:\n${question.questions.map((q, i) => `${q.question}\n${answers[i].join('; ')}`).join('\n\n')}`,
        };
        current.current.clearQuestion();
        wake(n => n + 1);
      } finally {
        submitting.current.delete(question.request_id);
      }
    },
  };
}
