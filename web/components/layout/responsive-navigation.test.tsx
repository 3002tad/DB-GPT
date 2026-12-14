import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { Grid } from 'antd';
import { afterEach, expect, it, vi } from 'vitest';
import ResponsiveNavigation from './responsive-navigation';

const route = vi.hoisted(() => ({ asPath: '/' }));
vi.mock('next/router', () => ({ useRouter: () => route }));
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key }) }));
vi.mock('./side-bar', () => ({
  default: ({ forceExpanded }: { forceExpanded?: boolean }) => (
    <nav aria-label='Workspace modules'>{forceExpanded ? 'Expanded mobile navigation' : 'Desktop navigation'}</nav>
  ),
}));
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  route.asPath = '/';
});

it('retains the desktop navigation and collapsed width', () => {
  vi.spyOn(Grid, 'useBreakpoint').mockReturnValue({ md: true });
  const { container } = render(<ResponsiveNavigation expanded={false} />);
  expect(container.querySelector('aside')?.className).toContain('w-20');
  expect(screen.getByRole('navigation')).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Show_Sidebar' })).toBeNull();
});

it('opens an expanded mobile menu even when the desktop menu was collapsed', async () => {
  vi.spyOn(Grid, 'useBreakpoint').mockReturnValue({ md: false });
  render(<ResponsiveNavigation expanded={false} />);
  const toggle = screen.getByRole('button', { name: 'Show_Sidebar' });
  expect(toggle.getAttribute('aria-expanded')).toBe('false');
  fireEvent.click(toggle);
  expect((await screen.findByRole('navigation')).textContent).toContain('Expanded mobile navigation');
  expect(toggle.getAttribute('aria-expanded')).toBe('true');
  expect(screen.getAllByRole('navigation')).toHaveLength(1);
});

it('closes the drawer after navigation so it does not cover the selected module', async () => {
  vi.spyOn(Grid, 'useBreakpoint').mockReturnValue({ md: false });
  const { rerender } = render(<ResponsiveNavigation expanded />);
  fireEvent.click(screen.getByRole('button', { name: 'Show_Sidebar' }));
  await screen.findByRole('dialog');
  route.asPath = '/construct/knowledge';
  rerender(<ResponsiveNavigation expanded />);
  await waitFor(() =>
    expect(screen.getByRole('button', { name: 'Show_Sidebar' }).getAttribute('aria-expanded')).toBe('false'),
  );
});
