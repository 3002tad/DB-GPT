import { fireEvent, render, screen } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import TaskPlanCard, { TaskItem } from './TaskPlanCard';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string, values?: Record<string, unknown>) => `${key}:${JSON.stringify(values)}` }),
}));
vi.mock('../../financial-analysis/i18n', () => ({
  useFinancialLocale: () => undefined,
  financialText: (key: string) => key,
  financialStageTitle: (task: TaskItem) => task.content,
}));

it('shows concurrent work and keeps stable tasks when one finishes', () => {
  const tasks: TaskItem[] = [
    { id: 'a', content: 'Read definitions', status: 'in_progress', priority: 'high' },
    { id: 'b', content: 'Check coverage', status: 'in_progress', priority: 'high' },
    { id: 'c', content: 'Explain results', status: 'pending', priority: 'medium' },
  ];
  const { rerender } = render(<TaskPlanCard tasks={tasks} />);
  expect(screen.getByText(/task_plan_parallel.*2/)).toBeTruthy();
  rerender(<TaskPlanCard tasks={tasks.map(task => task.id === 'a' ? { ...task, status: 'completed' } : task)} />);
  expect(screen.queryByText(/task_plan_parallel/)).toBeNull();
  expect(screen.getByText(/task_plan_current.*Check coverage/)).toBeTruthy();
  fireEvent.click(screen.getByText(/task_plan_progress_summary/));
  expect(screen.getByText(/1\. Read definitions/)).toBeTruthy();
  expect(screen.getByText(/2\. Check coverage/)).toBeTruthy();
});
