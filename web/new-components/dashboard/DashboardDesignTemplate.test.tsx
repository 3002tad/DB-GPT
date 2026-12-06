import { fireEvent, render, screen } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import i18n from '@/app/i18n';

const state = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock('next/router', () => ({ useRouter: () => ({ push: state.push }) }));
vi.mock('@/new-components/skills/SkillPreview', () => ({ default: () => null }));

import DashboardDesignTemplate from './DashboardDesignTemplate';

it('opens the dashboard creation flow with the selected design', async () => {
  await i18n.changeLanguage('vi');
  render(<DashboardDesignTemplate name='pawspa-viz-design' favorite={false} onFavorite={() => {}} />);
  fireEvent.click(screen.getByRole('button', { name: /Sử dụng mẫu/i }));
  expect(state.push).toHaveBeenCalledWith({
    pathname: '/',
    query: { creation_mode: 'dashboard', skill: 'pawspa-viz-design' },
  });
});
