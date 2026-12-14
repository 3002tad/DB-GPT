/** Stop the captured run; navigation during the HTTP request must not stop or
 * restore a different conversation now selected by the user. */
export async function stopChatRun(options: {
  conversationId: string | null;
  controller: AbortController | null;
  stopBackend: (id: string) => Promise<void>;
  isCurrent: () => boolean;
  restore: (id: string) => Promise<void>;
}) {
  const { conversationId, controller } = options;
  if (conversationId) await options.stopBackend(conversationId);
  controller?.abort();
  if (conversationId && options.isCurrent()) await options.restore(conversationId);
}
