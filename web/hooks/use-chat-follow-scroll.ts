import { RefObject, useEffect } from 'react';

/** Follow the chat as it grows while the reader stays near the latest message. */
export function useChatFollowScroll(
  container: RefObject<HTMLElement | null>,
  content: RefObject<HTMLElement | null>,
  hasMessages: boolean,
  conversationId: string | null,
  latestUserMessageId?: string,
) {
  useEffect(() => {
    const scroller = container.current;
    const messages = content.current;
    if (!hasMessages || !scroller || !messages) return;

    let following = true;
    let lastScrollTop = scroller.scrollTop;
    const mark = () => {
      const top = scroller.scrollTop;
      const nearBottom = scroller.scrollHeight - top - scroller.clientHeight <= 32;
      if (nearBottom) following = true;
      else if (top < lastScrollTop - 1) following = false;
      // A queued event after our own scroll can arrive after a stream chunk
      // grows the DOM. A larger gap alone is not a user scroll away.
      lastScrollTop = top;
    };
    const follow = () => {
      if (!following) return;
      scroller.scrollTop = Math.max(0, scroller.scrollHeight - scroller.clientHeight);
      lastScrollTop = scroller.scrollTop;
    };
    const onWheel = (event: WheelEvent) => {
      if (event.deltaY < 0 && scroller.scrollTop > 0) following = false;
    };
    scroller.addEventListener('scroll', mark, { passive: true });
    scroller.addEventListener('wheel', onWheel, { passive: true });
    const observer = new ResizeObserver(follow);
    observer.observe(messages);
    observer.observe(scroller);
    follow();
    return () => {
      observer.disconnect();
      scroller.removeEventListener('scroll', mark);
      scroller.removeEventListener('wheel', onWheel);
    };
  }, [container, content, hasMessages, conversationId, latestUserMessageId]);
}
