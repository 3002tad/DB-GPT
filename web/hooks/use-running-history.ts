import { useEffect, useRef } from 'react';

/** Observe a restored server checkpoint, never start/replay an LLM request. */
export function useRunningHistory(id: string | null, pending: boolean, refresh: () => Promise<void>) {
  const latest = useRef(refresh);
  latest.current = refresh;
  useEffect(() => {
    if (!id || !pending) return;
    let disposed = false;
    let timer: ReturnType<typeof setTimeout>;
    let busy = false;
    const poll = async () => {
      if (disposed || busy) return;
      busy = true;
      try { if (document.visibilityState !== 'hidden') await latest.current(); }
      catch { /* The caller retains the saved checkpoint on transient errors. */ }
      finally { busy = false; if (!disposed) timer = setTimeout(poll, 5000); }
    };
    timer = setTimeout(poll, 5000);
    const focus = () => { clearTimeout(timer); void poll(); };
    window.addEventListener('focus', focus);
    return () => { disposed = true; clearTimeout(timer); window.removeEventListener('focus', focus); };
  }, [id, pending]);
}

export function hasRunningHistory(messages: { role: string; context: string }[]): boolean {
  const last = [...messages].reverse().find(item => item.role === 'view');
  if (!last) return false;
  try { return JSON.parse(last.context).execution_status === 'running'; } catch { return false; }
}
