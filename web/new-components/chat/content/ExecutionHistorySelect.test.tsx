import { fireEvent, render, screen } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import ExecutionHistorySelect from './ExecutionHistorySelect';
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key }) }));

it('allows returning from the final todo update to any persisted execution step', () => {
  const onSelect = vi.fn();
  const steps = [
    { id: 'sql-1', title: 'Query sessions' },
    { id: 'sql-2', title: 'Query orders' },
    { id: 'todo', title: 'TODO::done:4/4' },
  ];
  const view = render(<ExecutionHistorySelect steps={steps} activeId='todo' onSelect={onSelect} />);
  expect((screen.getByRole('combobox') as HTMLSelectElement).value).toBe('todo');
  fireEvent.change(screen.getByRole('combobox'), { target: { value: 'sql-1' } });
  expect(onSelect).toHaveBeenCalledWith('sql-1');
  view.rerender(<ExecutionHistorySelect steps={steps} activeId='sql-1' onSelect={onSelect} />);
  expect((screen.getByRole('combobox') as HTMLSelectElement).value).toBe('sql-1');
  expect(screen.getAllByRole('option')).toHaveLength(3);
});
