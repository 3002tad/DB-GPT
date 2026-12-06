import { RefObject, useEffect } from 'react';

/** Follow the chat as it grows while the reader stays near the latest message. */
export function useChatFollowScroll(
  container: RefObject<HTMLElement | null>,
  content: RefObject<HTMLElement | null>,
  hasMessages: boolean,
  conversationId: string | null,
) {
  useEffect(() => {
    const scroller = container.current;
    const messages = content.current;
    if (!hasMessages || !scroller || !messages) return;

    let following = true;
    const mark = () => {
      following = scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight <= 32;
    };
    const follow = () => {
      if (following) scroller.scrollTop = scroller.scrollHeight - scroller.clientHeight;
    };
    scroller.addEventListener('scroll', mark, { passive: true });
    const observer = new ResizeObserver(follow);
    observer.observe(messages);
    observer.observe(scroller);
    follow();
    return () => {
      observer.disconnect();
      scroller.removeEventListener('scroll', mark);
    };
  }, [container, content, hasMessages, conversationId]);
}
