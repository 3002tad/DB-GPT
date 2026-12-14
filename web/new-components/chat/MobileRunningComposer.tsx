import { ReactNode, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

/** Keep the draft and resource controls mounted while giving streaming content room. */
export default function MobileRunningComposer({ running, onStop, children }: {
  running: boolean;
  onStop: () => void;
  children: ReactNode;
}) {
  const [expanded, setExpanded] = useState(false);
  const { t, i18n } = useTranslation();
  useEffect(() => { setExpanded(false); }, [running]);
  const vi = i18n.language.startsWith('vi');
  const zh = i18n.language.startsWith('zh');
  return <div className='min-w-0'>
    {running && <div className='md:hidden flex items-center justify-between gap-2 min-h-11'>
      <button type='button' aria-expanded={expanded} onClick={() => setExpanded(value => !value)}
        className='min-h-11 min-w-0 flex-1 text-left text-sm text-blue-600 dark:text-blue-400'>
        {expanded ? (vi ? 'Thu gọn ô nhập' : zh ? '收起输入框' : 'Collapse composer')
          : (vi ? 'Đang xử lý · Mở ô nhập' : zh ? '处理中 · 打开输入框' : 'Working · Open composer')}
      </button>
      <button type='button' onClick={onStop} className='min-h-11 shrink-0 rounded-lg border px-3 text-sm'>
        {t('stop_generating')}
      </button>
    </div>}
    <div data-testid='mobile-composer-details'
      className={`mobile-composer-details ${running && !expanded ? 'hidden md:block' : 'block'}`}>
      {children}
    </div>
  </div>;
}
