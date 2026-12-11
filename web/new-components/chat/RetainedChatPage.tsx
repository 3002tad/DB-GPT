import type { AppProps } from 'next/app';
import type { NextRouter } from 'next/router';
import { RouterContext } from 'next/dist/shared/lib/router-context.shared-runtime';
import { useRef } from 'react';

/** Keep the one chat page (and its fetch reader) alive during module navigation.
 * Freeze its route while hidden so another module's query cannot reset a chat.
 * This is browser lifetime only: reload/closing the tab still disconnects SSE.
 */
type Props = {
  active: boolean;
  enabled: boolean;
  router: NextRouter;
  Component: AppProps['Component'];
  pageProps: AppProps['pageProps'];
};

type SavedPage = Pick<Props, 'Component' | 'pageProps' | 'router'>;

export default function RetainedChatPage({ active, enabled, router, Component, pageProps }: Props) {
  const saved = useRef<SavedPage | null>(null);
  if (!enabled) saved.current = null;
  else if (active) saved.current = { Component, pageProps, router: { ...router, query: { ...router.query } } };
  const chat = saved.current;
  if (!chat) return null;
  const Page = chat.Component;
  return (
    <div
      hidden={!active}
      aria-hidden={!active}
      style={active
        ? { display: 'flex', flex: 1, minHeight: 0, minWidth: 0, flexDirection: 'column' }
        : { display: 'none' }}
    >
      <RouterContext.Provider value={chat.router}>
        <Page {...chat.pageProps} />
      </RouterContext.Provider>
    </div>
  );
}
