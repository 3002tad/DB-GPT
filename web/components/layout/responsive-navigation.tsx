import { MenuOutlined } from '@ant-design/icons';
import { Button, Drawer, Grid } from 'antd';
import { useRouter } from 'next/router';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import SideBar from './side-bar';

export default function ResponsiveNavigation({ expanded }: { expanded: boolean }) {
  const { md } = Grid.useBreakpoint();
  const mobile = md === false;
  const [open, setOpen] = useState(false);
  const router = useRouter();
  const { t } = useTranslation();

  useEffect(() => {
    setOpen(false);
  }, [router.asPath, mobile]);

  if (!mobile) {
    return (
      <aside className={`hidden md:block h-full shrink-0 transition-[width] ${expanded ? 'w-60' : 'w-20'}`}>
        <SideBar />
      </aside>
    );
  }

  return (
    <>
      <header className='dbgpt-mobile-header flex shrink-0 items-center gap-3 border-b border-gray-200 bg-white px-3 dark:border-gray-700 dark:bg-[#232734] dark:text-gray-100'>
        <Button
          type='text'
          icon={<MenuOutlined />}
          aria-label={t('Show_Sidebar')}
          aria-expanded={open}
          aria-controls='dbgpt-mobile-navigation'
          onClick={() => setOpen(true)}
        />
        <span className='min-w-0 truncate text-sm font-medium'>{t('home_title')}</span>
      </header>
      <Drawer
        title={t('home_title')}
        placement='left'
        width='min(288px, 90vw)'
        open={open}
        onClose={() => setOpen(false)}
        styles={{ body: { padding: 0, overflow: 'hidden' } }}
      >
        <div id='dbgpt-mobile-navigation' className='h-full [&>div]:!w-full [&>div]:!min-w-0'>
          <SideBar forceExpanded />
        </div>
      </Drawer>
    </>
  );
}
