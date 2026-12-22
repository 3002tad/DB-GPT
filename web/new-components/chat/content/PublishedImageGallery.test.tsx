import { fireEvent, render, screen, within } from '@testing-library/react';
import { expect, test, vi } from 'vitest';
import ArtifactCards, { type StreamArtifact } from './ArtifactCards';

vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'vi' } }) }));

const image = (id: string, url = '/images/hash_growth.png'): StreamArtifact => ({
  id, type: 'image', name: 'Tăng trưởng tháng 10', content: url, tier: 'process',
});

test('shows both published charts beside the consolidated files card and opens preview', () => {
  const preview = vi.fn();
  render(<ArtifactCards consolidate artifacts={[image('first'), image('duplicate'), image('second', '/images/hash_search.png')]} onPreview={preview} />);
  const gallery = within(screen.getByTestId('published-image-gallery'));
  expect(gallery.getAllByRole('img')).toHaveLength(2);
  fireEvent.click(screen.getAllByRole('button', { name: /Xem biểu đồ/ })[0]);
  expect(preview).toHaveBeenCalledWith(expect.objectContaining({ id: 'first' }));
  fireEvent.error(gallery.getAllByRole('img')[0]);
  expect(screen.getByText(/Chưa tải được ảnh/)).toBeTruthy();
  expect(screen.getAllByRole('link', { name: 'Mở ảnh' })).toHaveLength(2);
});

test('avoids duplicate Markdown images and never promotes failed workspace files or arbitrary URLs', () => {
  render(<ArtifactCards consolidate embeddedMarkdown='![Đã nhúng](/images/hash_growth.png)' artifacts={[
    image('embedded'), image('unicode', '/images/hash_xu_hướng.png'),
    image('external', 'https://example.com/image.png'),
    image('workspace', '/api/v1/chat/harness/artifact-file?path=failed.png'),
  ]} />);
  const gallery = within(screen.getByTestId('published-image-gallery'));
  expect(gallery.getAllByRole('img')).toHaveLength(1);
  expect(gallery.getByRole('img').getAttribute('src')).toBe('/images/hash_xu_hướng.png');
});
