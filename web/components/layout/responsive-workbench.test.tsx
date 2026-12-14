import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { expect, it } from 'vitest';
import ResponsiveWorkbench from './responsive-workbench';

const panes = [
  { key: 'canvas', label: 'Canvas', content: <div>Workflow canvas</div> },
  { key: 'conversation', label: 'Conversation', content: <textarea aria-label='Draft prompt' /> },
  { key: 'properties', label: 'Properties', content: <input aria-label='Node name' defaultValue='SQL' /> },
];
it('switches panes without losing the draft or unmounting editor state', () => {
  const { container } = render(<ResponsiveWorkbench panes={panes} defaultPane='canvas' label='Editor pane' />);
  const select = screen.getByRole('combobox', { name: 'Editor pane' });
  fireEvent.change(select, { target: { value: 'conversation' } });
  fireEvent.change(screen.getByLabelText('Draft prompt'), { target: { value: 'Analyze October sessions' } });
  fireEvent.change(select, { target: { value: 'properties' } });
  fireEvent.change(select, { target: { value: 'conversation' } });
  expect((screen.getByLabelText('Draft prompt') as HTMLTextAreaElement).value).toBe('Analyze October sessions');
  expect(container.querySelectorAll('[data-workbench-pane]')).toHaveLength(3);
  expect(container.querySelector('[data-workbench-pane="properties"]')?.className).toContain('md:contents');
});
it('returns to the canvas if an optional pane is removed', async () => {
  const palette = { key: 'palette', label: 'Palette', content: <div>Available nodes</div> };
  const { rerender } = render(
    <ResponsiveWorkbench panes={[...panes, palette]} defaultPane='canvas' label='Editor pane' />,
  );
  fireEvent.change(screen.getByRole('combobox'), { target: { value: 'palette' } });
  rerender(<ResponsiveWorkbench panes={panes} defaultPane='canvas' label='Editor pane' />);
  await waitFor(() => expect((screen.getByRole('combobox') as HTMLSelectElement).value).toBe('canvas'));
});
