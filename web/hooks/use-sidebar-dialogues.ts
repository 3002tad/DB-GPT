import { apiInterceptors } from '@/client/api/tools/interceptors';
import { getDialogueList } from '@/client/api/request';
import type { IChatDialogueSchema } from '@/types/chat';
import { useCallback, useEffect, useRef, useState } from 'react';

/** Refresh external/API-created chats on return, without flashing the list. */
export function useSidebarDialogues(enabled: boolean, version: number) {
  const [dialogueList, setDialogueList] = useState<IChatDialogueSchema[]>([]);
  const [loadingDialogues, setLoadingDialogues] = useState(false);
  const generation = useRef(0);
  const deleted = useRef(new Set<string>());
  const refreshRef = useRef<(force?: boolean) => void>(() => {});

  useEffect(() => {
    const epoch = ++generation.current;
    if (!enabled) {
      setDialogueList([]);
      setLoadingDialogues(false);
      refreshRef.current = () => {};
      return;
    }
    let loaded = false;
    let inFlight = false;
    let queued = false;
    let lastAttempt: number | null = null;
    const refresh = async (force = false) => {
      if (generation.current !== epoch) return;
      if (inFlight) {
        if (force) queued = true;
        return;
      }
      if (!force && lastAttempt !== null && Date.now() - lastAttempt < 60_000) return;
      inFlight = true;
      lastAttempt = Date.now();
      if (!loaded) setLoadingDialogues(true);
      try {
        const [error, data] = await apiInterceptors(getDialogueList('workspace'));
        if (generation.current === epoch && !error && Array.isArray(data)) {
          loaded = true;
          setDialogueList(data.filter(item => !deleted.current.has(item.conv_uid) &&
            (item.chat_mode === 'chat_react_agent' || item.chat_mode === 'chat_flow')));
        }
      } catch (error) {
        console.error('Failed to fetch dialogue list', error);
      } finally {
        inFlight = false;
        if (generation.current === epoch) {
          setLoadingDialogues(false);
          if (queued) {
            queued = false;
            void refresh(true);
          }
        }
      }
    };
    refreshRef.current = force => { void refresh(force); };
    const onReturn = () => {
      if (document.visibilityState === 'visible') void refresh();
    };
    window.addEventListener('focus', onReturn);
    document.addEventListener('visibilitychange', onReturn);
    return () => {
      generation.current++;
      window.removeEventListener('focus', onReturn);
      document.removeEventListener('visibilitychange', onReturn);
    };
  }, [enabled]);

  useEffect(() => { refreshRef.current(true); }, [enabled, version]);
  const removeDialogue = useCallback((id: string) => {
    deleted.current.add(id);
    setDialogueList(previous => previous.filter(item => item.conv_uid !== id));
  }, []);
  return { dialogueList, setDialogueList, removeDialogue, loadingDialogues,
    refreshDialogues: useCallback(() => refreshRef.current(true), []) };
}
