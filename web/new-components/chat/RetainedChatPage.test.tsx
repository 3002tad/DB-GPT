import { act, fireEvent, render, screen } from '@testing-library/react';
import { useEffect, useState } from 'react';
import { useRouter, type NextRouter } from 'next/router';
import { afterEach, expect, it, vi } from 'vitest';
import RetainedChatPage from './RetainedChatPage';

afterEach(() => vi.useRealTimers());
const route = (pathname = '/', id = 'chat-1') => ({ pathname, query: { id }, asPath: `${pathname}?id=${id}` }) as unknown as NextRouter;

it('does not mount chat until visited, and never substitutes a module for the retained page', () => {
  const mount = vi.fn();
  function Chat() { useEffect(mount, []); return <span>Chat</span>; }
  function Module() { return <span>Module</span>; }
  const view = render(<RetainedChatPage enabled active={false} router={route('/dashboards')} Component={Module} pageProps={{}} />);
  expect(mount).not.toHaveBeenCalled();
  view.rerender(<RetainedChatPage enabled active router={route()} Component={Chat} pageProps={{}} />);
  view.rerender(<RetainedChatPage enabled active={false} router={route('/dashboards')} Component={Module} pageProps={{}} />);
  expect(mount).toHaveBeenCalledTimes(1);
  expect(screen.queryByText('Module')).toBeNull();
});

it('keeps work and the conversation route alive while hidden; Stop and teardown still work', () => {
  vi.useFakeTimers();
  const cleanup = vi.fn();
  function Chat() {
    const router = useRouter();
    const [count, setCount] = useState(0);
    const [running, setRunning] = useState(true);
    useEffect(() => {
      if (!running) return;
      const timer = setInterval(() => setCount(n => n + 1), 100);
      return () => { clearInterval(timer); cleanup(); };
    }, [running]);
    return <><output>{router.query.id}:{count}</output><button onClick={() => setRunning(false)}>Stop</button></>;
  }
  const router = route();
  const view = render(<RetainedChatPage enabled active router={router} Component={Chat} pageProps={{}} />);
  const output = screen.getByRole('status');
  act(() => vi.advanceTimersByTime(100));
  router.query.id = 'other-module-id';
  view.rerender(<RetainedChatPage enabled active={false} router={router} Component={Chat} pageProps={{}} />);
  act(() => vi.advanceTimersByTime(200));
  expect(output.textContent).toBe('chat-1:3');
  expect(output.closest('[hidden]')).not.toBeNull();
  expect(cleanup).not.toHaveBeenCalled();
  view.rerender(<RetainedChatPage enabled active router={route()} Component={Chat} pageProps={{}} />);
  expect(screen.getByRole('status')).toBe(output);
  fireEvent.click(screen.getByRole('button', { name: 'Stop' }));
  act(() => vi.advanceTimersByTime(200));
  expect(output.textContent).toBe('chat-1:3');
  expect(cleanup).toHaveBeenCalledTimes(1);
  view.rerender(<RetainedChatPage enabled={false} active={false} router={route()} Component={Chat} pageProps={{}} />);
  expect(screen.queryByRole('status')).toBeNull();
});

it('keeps an asynchronous reader attached on navigation but tears it down when the workspace is disabled', async () => {
  let publish: (value: string) => void = () => {};
  const disconnect = vi.fn();
  function Chat() {
    const [result, setResult] = useState('waiting');
    useEffect(() => {
      let attached = true;
      const pending = new Promise<string>(resolve => { publish = resolve; });
      void pending.then(value => { if (attached) setResult(value); });
      return () => { attached = false; disconnect(); };
    }, []);
    return <output>{result}</output>;
  }
  const view = render(<RetainedChatPage enabled active router={route()} Component={Chat} pageProps={{}} />);
  view.rerender(<RetainedChatPage enabled active={false} router={route('/construct/knowledge')} Component={Chat} pageProps={{}} />);
  await act(async () => { publish('received while hidden'); });
  expect(disconnect).not.toHaveBeenCalled();
  view.rerender(<RetainedChatPage enabled active router={route()} Component={Chat} pageProps={{}} />);
  expect(screen.getByRole('status').textContent).toBe('received while hidden');
  view.rerender(<RetainedChatPage enabled={false} active={false} router={route()} Component={Chat} pageProps={{}} />);
  expect(disconnect).toHaveBeenCalledTimes(1);
});
