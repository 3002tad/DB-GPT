import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { StreamArtifact } from './ArtifactCards';
import { resolveImageUrl } from './image-url';

/** Display published PNGs independently of the model's Markdown formatting. */
export default function PublishedImageGallery({ artifacts, embeddedMarkdown = '', onPreview }: {
  artifacts: StreamArtifact[];
  embeddedMarkdown?: string;
  onPreview?: (artifact: StreamArtifact) => void;
}) {
  const { i18n } = useTranslation();
  const [failed, setFailed] = useState<Record<string, boolean>>({});
  const vi = i18n?.language?.startsWith('vi');
  const markdown = embeddedMarkdown.replace(/```[\s\S]*?```|~~~[\s\S]*?~~~/g, '');
  const embedded = new Set([...markdown.matchAll(/!\[[^\]]*\]\(<?([^\s)>]+)>?(?:\s+[^)]*)?\)/g)].map(m => m[1]));
  const seen = new Set<string>();
  const images = artifacts.filter(a => {
    // /images URLs are only emitted after successful publication. Workspace
    // file locators from failed or partial executions must not become results.
    const url = typeof a.content === 'string' ? a.content : '';
    if (a.type !== 'image' || !/^\/images\/[\p{L}\p{N}_ .%\-]+\.(?:png|jpe?g|gif|webp|svg)$/iu.test(url)) return false;
    if (seen.has(url) || embedded.has(url) || embedded.has(resolveImageUrl(url))) return false;
    seen.add(url);
    return true;
  });
  if (!images.length) return null;
  return <div className='my-3 grid min-w-0 grid-cols-1 gap-3' data-testid='published-image-gallery'>
    {images.map(image => {
      const url = String(image.content);
      return <figure key={url} className='min-w-0 overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-900'>
        <button type='button' className='block w-full text-left' onClick={() => onPreview?.(image)} aria-label={`${vi ? 'Xem biểu đồ' : 'View chart'}: ${image.name}`}>
          {!failed[url] && <img src={resolveImageUrl(url)} alt={image.name} loading='lazy' className='block h-auto max-h-[640px] w-full object-contain' onError={() => setFailed(current => ({ ...current, [url]: true }))} />}
          {failed[url] && <span className='block p-4 text-sm text-slate-500'>{vi ? 'Chưa tải được ảnh. Mở liên kết để thử lại.' : 'Image could not load. Open the link to retry.'}</span>}
        </button>
        <figcaption className='flex min-w-0 items-center justify-between gap-3 border-t border-slate-100 px-3 py-2 text-xs dark:border-slate-800'>
          <span className='truncate' title={image.name}>{image.name}</span>
          <a className='shrink-0 text-blue-600' href={resolveImageUrl(url)} target='_blank' rel='noopener noreferrer'>{vi ? 'Mở ảnh' : 'Open image'}</a>
        </figcaption>
      </figure>;
    })}
  </div>;
}
