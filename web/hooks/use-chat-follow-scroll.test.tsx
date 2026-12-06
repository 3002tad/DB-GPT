import { act, renderHook } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { useChatFollowScroll } from './use-chat-follow-scroll';

afterEach(() => { vi.unstubAllGlobals(); document.body.innerHTML = ''; });
it('follows content growth, pauses when reading above, and resumes at the bottom', () => {
  let resized = () => {};
  vi.stubGlobal('ResizeObserver', class {
    constructor(callback: () => void) { resized = callback; }
    observe() {}
    disconnect() {}
  });
  const container = document.createElement('div');
  const content = document.createElement('div');
  container.append(content);
  document.body.append(container);
  let height = 1000;
  Object.defineProperties(container, {
    scrollHeight: { get: () => height }, clientHeight: { value: 300 },
    scrollTop: { value: 0, writable: true },
  });
  const containerRef = { current: container };
  const contentRef = { current: content };
  renderHook(() => useChatFollowScroll(containerRef, contentRef, true, 'chat'));
  expect(container.scrollTop).toBe(700);
  height = 1200;
  act(resized);
  expect(container.scrollTop).toBe(900);
  // The event queued by our own scroll arrives after another chunk grows the
  // page. It must not be mistaken for the reader leaving the bottom.
  height = 1250;
  act(() => { container.dispatchEvent(new Event('scroll')); });
  act(resized);
  expect(container.scrollTop).toBe(950);
  container.scrollTop = 500;
  act(() => { container.dispatchEvent(new Event('scroll')); });
  height = 1300;
  act(resized);
  expect(container.scrollTop).toBe(500);
  container.scrollTop = 1000;
  act(() => { container.dispatchEvent(new Event('scroll')); });
  height = 1400;
  act(resized);
  expect(container.scrollTop).toBe(1100);
});
