import { serverDate } from '@/utils/server-time';
import { ChatContext } from '@/app/chat-context';
import { useFunnelmetryIdentity } from '@/app/funnelmetry-identity';
import { getHarnessEngines, saveHarnessEngine } from '@/client/api/chat';
import { delDialogue, getDialogueList } from '@/client/api/request';
import { apiInterceptors } from '@/client/api/tools/interceptors';
import { DarkSvg, ModelSvg, PanelLeft, SunnySvg } from '@/components/icons';
import { useStartNewTask } from '@/modules/new-task';
import type { IChatDialogueSchema } from '@/types/chat';
import { STORAGE_LANG_KEY, STORAGE_THEME_KEY } from '@/utils/constants/index';
import { conversationTitle } from '@/utils/conversation-title';
import { dashboardText } from '@/new-components/dashboard/dashboard-i18n';
import Icon, {
  ApiOutlined,
  AppstoreOutlined,
  BlockOutlined,
  BuildOutlined,
  BookOutlined,
  CheckOutlined,
  ClockCircleOutlined,
  DashboardOutlined,
  DatabaseOutlined,
  DeleteOutlined,
  DeploymentUnitOutlined,
  FormOutlined,
  GlobalOutlined,
  HomeOutlined,
  ForkOutlined,
  LineChartOutlined,
  LoadingOutlined,
  MessageOutlined,
  RightOutlined,
  SafetyCertificateOutlined,
  SettingOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons';
import { Popover, Skeleton, Tooltip, message } from 'antd';
import cls from 'classnames';
import moment from 'moment';
import 'moment/locale/zh-cn';
import 'moment/locale/vi';
import Image from 'next/image';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import UnviewedResultDot from './unviewed-result-dot';

type RouteItem = {
  key: string;
  name: string;
  path: string;
  isActive?: boolean;
  /** Monochrome outline icon (AntWork-style sidebar language). */
  IconComponent: React.ComponentType<{ className?: string }>;
};

function smallMenuItemStyle(active?: boolean) {
  return `flex items-center justify-center mx-auto rounded-[10px] w-12 h-12 text-[17px] hover:bg-[#efefeb] dark:hover:bg-white/[.06] transition-colors cursor-pointer ${
    active
      ? 'bg-[#ececea] text-[#1c1c1a] dark:bg-white/[.10] dark:text-[#e6e4df]'
      : 'text-[#55554f] dark:text-[#a8a59e]'
  }`;
}

function SideBar() {
  const {
    isMenuExpand,
    setIsMenuExpand,
    mode,
    setMode,
    runningConvIds,
    optimisticConvs,
    dialogueListVersion,
    unviewedResults,
    clearConvAttention,
  } = useContext(ChatContext);
  const router = useRouter();
  const { pathname } = router;
  const { integrated, role, uiOrigin } = useFunnelmetryIdentity();
  const [embedded, setEmbedded] = useState(false);
  useEffect(() => { setEmbedded(integrated && window.self !== window.top); }, [integrated]);
  const canAnalyze = !integrated || role === 'analyst' || role === 'super_admin';
  const canManage = !integrated || role === 'super_admin';
  const isSettingsActive =
    pathname.startsWith('/construct/app') ||
    pathname.startsWith('/construct/prompt') ||
    pathname.startsWith('/construct/dbgpts') ||
    pathname.startsWith('/construct/models') ||
    pathname === '/models_evaluation' ||
    pathname.startsWith('/observability');
  const { t, i18n } = useTranslation();
  const startNewTask = useStartNewTask();
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [dialogueList, setDialogueList] = useState<IChatDialogueSchema[]>([]);
  const [loadingDialogues, setLoadingDialogues] = useState(false);
  const [harnessEngine, setHarnessEngine] = useState<string>('dbgpt');
  const [harnessEngines, setHarnessEngines] = useState<
    { engine: string; name: string; available: boolean; detail: string }[]
  >([]);

  const handleStartNewTask = useCallback(() => {
    void startNewTask().catch(error => {
      console.error('Failed to start a new task', error);
      message.error(t('ui_new_task_failed'));
    });
  }, [startNewTask, t]);

  const mergedDialogues = useMemo(() => {
    const pending = optimisticConvs.filter(
      (o: any) => !dialogueList.some(d => d.conv_uid === o.conv_uid),
    ) as IChatDialogueSchema[];
    return [...pending, ...dialogueList];
  }, [optimisticConvs, dialogueList]);

  const fetchDialogueList = useCallback(async () => {
    setLoadingDialogues(true);
    try {
      const [, data] = await apiInterceptors(getDialogueList('workspace'));
      if (data && Array.isArray(data)) {
        setDialogueList(data.filter(item => item.chat_mode === 'chat_react_agent' || item.chat_mode === 'chat_flow'));
      }
    } catch (e) {
      console.error('Failed to fetch dialogue list', e);
    } finally {
      setLoadingDialogues(false);
    }
  }, []);

  const handleDeleteDialogue = useCallback(
    async (e: React.MouseEvent, convUid: string) => {
      e.stopPropagation();
      e.preventDefault();
      try {
        const [err] = await apiInterceptors(delDialogue(convUid));
        if (!err) {
          clearConvAttention(convUid);
          setDialogueList(prev => prev.filter(d => d.conv_uid !== convUid));
          message.success('已删除');
        }
      } catch (error) {
        console.error('Failed to delete dialogue', error);
      }
    },
    [clearConvAttention],
  );

  const formatRelativeTime = useCallback((dateStr?: string) => {
    if (!dateStr) return '';
    const date = serverDate(dateStr);
    if (!Number.isFinite(date.getTime())) return '';
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);
    const locale = i18n.resolvedLanguage || i18n.language || 'en';
    const relative = new Intl.RelativeTimeFormat(locale, { numeric: 'auto' });
    if (diffMins < 1) return relative.format(0, 'minute');
    if (diffMins < 60) return relative.format(-diffMins, 'minute');
    if (diffHours < 24) return relative.format(-diffHours, 'hour');
    if (diffDays < 7) return relative.format(-diffDays, 'day');
    return date.toLocaleDateString(locale, { month: 'short', day: 'numeric' });
  }, [i18n.language, i18n.resolvedLanguage]);

  const handleToggleMenu = useCallback(() => {
    setIsMenuExpand(!isMenuExpand);
  }, [isMenuExpand, setIsMenuExpand]);

  const loadHarnessEngines = useCallback(async () => {
    try {
      const [, data] = await apiInterceptors(getHarnessEngines());
      if (data && Array.isArray(data.engines)) {
        setHarnessEngines(data.engines);
        setHarnessEngine(data.current || 'dbgpt');
      }
    } catch (e) {
      console.warn('Failed to fetch harness engines', e);
    }
  }, []);

  const handleSelectHarnessEngine = useCallback(
    (engine: string, available: boolean) => {
      if (!available) {
        message.warning(
          i18n.language === 'en'
            ? `${engine} engine is unavailable on this deployment`
            : `引擎 ${engine} 在当前部署上不可用`,
        );
        return;
      }
      // The server persists the preference; the next
      // turn (any tab/page) picks it up server-side.
      apiInterceptors(saveHarnessEngine(engine)).then(([err]) => {
        if (err) return;
        setHarnessEngine(engine);
        message.success(
          engine === 'dbgpt'
            ? i18n.language === 'en'
              ? 'Harness: DB-GPT (built-in)'
              : 'Harness：DB-GPT（内置）'
            : i18n.language === 'en'
              ? `Harness: ${engine}`
              : `Harness：${engine}`,
        );
      });
    },
    [i18n.language],
  );

  const handleToggleTheme = useCallback(() => {
    const theme = mode === 'light' ? 'dark' : 'light';
    setMode(theme);
    localStorage.setItem(STORAGE_THEME_KEY, theme);
    const parentOrigin = uiOrigin || process.env.NEXT_PUBLIC_FUNNELMETRY_UI_ORIGIN;
    if (embedded && parentOrigin) {
      window.parent.postMessage({ type: 'funnelmetry:ai-theme-change', theme }, parentOrigin);
    }
  }, [mode, setMode, embedded, uiOrigin]);

  const returnToPipeline = useCallback(() => {
    const parentOrigin = uiOrigin || process.env.NEXT_PUBLIC_FUNNELMETRY_UI_ORIGIN;
    if (embedded && parentOrigin) {
      window.parent.postMessage({ type: 'funnelmetry:ai-back' }, parentOrigin);
    } else {
      message.error('Chưa có cấu hình kết nối về Funnelmetry. Hãy mở lại Trợ lý AI từ Pipeline.');
    }
  }, [embedded, uiOrigin]);

  const handleChangeLang = useCallback((language: 'vi' | 'en' | 'zh') => {
    i18n.changeLanguage(language);
    moment.locale(language === 'zh' ? 'zh-cn' : language);
    localStorage.setItem(STORAGE_LANG_KEY, language);
  }, [i18n]);

  const nav = useMemo(() => {
    const main: RouteItem[] = [
      {
        key: 'apps',
        name: t('my_apps'),
        isActive: pathname.startsWith('/construct/app'),
        IconComponent: props => <AppstoreOutlined {...props} />,
        path: '/construct/app',
      },
      {
        key: 'awel',
        name: t('awel_workflow'),
        isActive: pathname.startsWith('/construct/taskflow') || pathname.startsWith('/construct/flow') || pathname.startsWith('/taskflow/editor'),
        IconComponent: props => <ForkOutlined {...props} />,
        path: '/construct/taskflow',
      },
      {
        key: 'dashboards',
        name: dashboardText('数据看板'),
        isActive: pathname.startsWith('/dashboards'),
        IconComponent: DashboardOutlined,
        path: '/dashboards',
      },
      {
        key: 'datasources',
        name: t('datasources'),
        isActive: pathname.startsWith('/construct/database'),
        IconComponent: DatabaseOutlined,
        path: '/construct/database',
      },
      {
        key: 'knowledge',
        name: t('knowledge'),
        isActive: pathname.startsWith('/construct/knowledge'),
        IconComponent: BookOutlined,
        path: '/construct/knowledge',
      },
      {
        key: 'semantic',
        name: t('semantic_center.title'),
        isActive: pathname.startsWith('/construct/semantic'),
        IconComponent: DeploymentUnitOutlined,
        path: '/construct/semantic',
      },
    ];
    // AntWork-style "extensions" cluster: capability add-ons sit under a
    // labeled header as indented, rule-lined entries.
    const extensions: RouteItem[] = [
      {
        key: 'suites',
        name: t('suites'),
        isActive: pathname.startsWith('/construct/suites'),
        IconComponent: BlockOutlined,
        path: '/construct/suites',
      },
      {
        key: 'skills',
        name: t('skills'),
        isActive: pathname.startsWith('/construct/skills'),
        IconComponent: ThunderboltOutlined,
        path: '/construct/skills',
      },
      {
        key: 'connectors',
        name: t('connectors'),
        isActive: pathname.startsWith('/construct/connectors'),
        IconComponent: ApiOutlined,
        path: '/construct/connectors',
      },
    ];
    const tail: RouteItem[] = [
      {
        key: 'scheduled-tasks',
        name: t('scheduled_tasks'),
        isActive: pathname.startsWith('/construct/scheduled-tasks'),
        IconComponent: ClockCircleOutlined,
        path: '/construct/scheduled-tasks',
      },
    ];
    const permitted = (item: { key: string }) => !integrated ||
      (item.key === 'datasources' ? canManage : canAnalyze);
    return { main: main.filter(permitted), extensions: extensions.filter(permitted), tail: tail.filter(permitted), all: [...extensions, ...main, ...tail].filter(permitted) };
  }, [t, pathname, i18n.language, integrated, canManage, canAnalyze]);

  const navRow = (item: RouteItem) => (
    <Link
      href={item.path}
      className={cls(
        'flex items-center w-full h-9 shrink-0 px-3 rounded-[10px] cursor-pointer text-[14px] font-medium',
        'text-[#1c1c1a] dark:text-[#e6e4df] hover:bg-[#efefeb] dark:hover:bg-white/[.06] transition-colors',
        {
          'bg-[#ececea] dark:bg-white/[.10]': item.isActive,
        },
      )}
      key={item.key}
    >
      <div className='mr-3 w-6 flex justify-center text-[17px] text-[#3f3f3a] dark:text-[#a8a59e]'>
        <item.IconComponent />
      </div>
      <span className='truncate'>{item.name}</span>
    </Link>
  );

  const settingsContent = (
    <div className='w-56 py-1'>
      <div className='px-3 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wider'>{t('management')}</div>
      <div
        onClick={() => {
          router.push('/construct/models-config');
          setSettingsOpen(false);
        }}
        className={cls(
          'flex items-center gap-3 px-3 py-2.5 text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 cursor-pointer transition-colors',
          {
            'bg-blue-50 text-blue-600 dark:bg-blue-900/20 dark:text-blue-400':
              pathname.startsWith('/construct/models-config'),
          },
        )}
      >
        <Icon component={ModelSvg} className='text-cyan-500' />
        <span>{t('model_provider_config')}</span>
      </div>
      <div
        onClick={() => {
          router.push('/models_evaluation');
          setSettingsOpen(false);
        }}
        className={cls(
          'flex items-center gap-3 px-3 py-2.5 text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 cursor-pointer transition-colors',
          {
            'bg-blue-50 text-blue-600 dark:bg-blue-900/20 dark:text-blue-400': pathname === '/models_evaluation',
          },
        )}
      >
        <LineChartOutlined className='text-red-500' />
        <span>{t('models_evaluation')}</span>
      </div>
      <div
        onClick={() => {
          router.push('/observability');
          setSettingsOpen(false);
        }}
        className={cls(
          'flex items-center gap-3 px-3 py-2.5 text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 cursor-pointer transition-colors',
          {
            'bg-blue-50 text-blue-600 dark:bg-blue-900/20 dark:text-blue-400': pathname.startsWith('/observability'),
          },
        )}
      >
        <DashboardOutlined className='text-indigo-500' />
        <span>{t('observability')}</span>
      </div>
      <div
        onClick={() => {
          router.push('/approval-settings');
          setSettingsOpen(false);
        }}
        className={cls(
          'flex items-center gap-3 px-3 py-2.5 text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 cursor-pointer transition-colors',
          {
            'bg-blue-50 text-blue-600 dark:bg-blue-900/20 dark:text-blue-400': pathname === '/approval-settings',
          },
        )}
      >
        <SafetyCertificateOutlined className='text-orange-500' />
        <span>{t('tool_approval')}</span>
      </div>
      {/* Agent engine (harness) */}
      <div className='px-3 pt-3 pb-1 text-xs font-semibold text-gray-400 uppercase tracking-wider'>
        {t('agent_engine')}
      </div>
      <div className='px-1 pb-2'>
        {(harnessEngines.length > 0
          ? harnessEngines
          : [{ engine: 'dbgpt', name: 'DB-GPT', available: true, detail: '' }]
        ).map(engine => {
          const selected = harnessEngine === engine.engine;
          return (
            <div
              key={engine.engine}
              onClick={() => handleSelectHarnessEngine(engine.engine, engine.available)}
              className={cls(
                'flex items-center justify-between px-3 py-2 text-sm rounded-lg cursor-pointer transition-colors',
                {
                  'bg-blue-50 text-blue-600 dark:bg-blue-900/20 dark:text-blue-400': selected,
                  'text-gray-400 dark:text-gray-600 cursor-not-allowed': !engine.available,
                  'hover:bg-gray-100 dark:hover:bg-gray-800': engine.available && !selected,
                },
              )}
            >
              <div className='flex items-center gap-2 min-w-0'>
                <span className='truncate'>
                  {engine.name}
                  {!engine.available && engine.detail ? (
                    <span className='ml-2 text-[11px] text-gray-400'>{engine.detail}</span>
                  ) : null}
                </span>
                {!engine.available && !engine.detail ? (
                  <span className='text-[11px] text-gray-400'>{t('agent_engine_unavailable')}</span>
                ) : null}
              </div>
              {selected && <CheckOutlined className='text-blue-500 flex-shrink-0' />}
            </div>
          );
        })}
        <div className='px-3 pt-1 text-[11px] text-gray-400 leading-4'>{t('agent_engine_hint')}</div>
      </div>
    </div>
  );

  useEffect(() => {
    const language = i18n.language;
    if (language === 'zh') moment.locale('zh-cn');
    if (language === 'en') moment.locale('en');
    if (language === 'vi') moment.locale('vi');
  }, [i18n.language]);


  useEffect(() => {
    if (canAnalyze) fetchDialogueList();
  }, [fetchDialogueList, dialogueListVersion, canAnalyze]);

  useEffect(() => {
    if (!canAnalyze) return;
    // API-created conversations may arrive while this tab is in the background.
    const refresh = () => {
      if (document.visibilityState === 'visible') void fetchDialogueList();
    };
    window.addEventListener('focus', refresh);
    document.addEventListener('visibilitychange', refresh);
    return () => {
      window.removeEventListener('focus', refresh);
      document.removeEventListener('visibilitychange', refresh);
    };
  }, [canAnalyze, fetchDialogueList]);

  useEffect(() => {
    if (settingsOpen) {
      loadHarnessEngines();
    }
  }, [settingsOpen, loadHarnessEngines]);

  // ============ COLLAPSED SIDEBAR ============
  if (!isMenuExpand) {
    return (
      <div className='flex flex-col min-h-0 overflow-hidden pt-2 h-screen bg-[#f7f7f5] dark:bg-[#232734] animate-fade animate-duration-300'>
        <div className='flex-1 min-h-0 overflow-y-auto overscroll-contain scrollbar-default'>
          <div className='flex flex-col items-center pb-2'>
            <Tooltip title={t('Show_Sidebar')} placement='right'>
              <div
                onClick={handleToggleMenu}
                className='flex items-center justify-center w-7 h-7 rounded-md text-gray-400 hover:text-gray-600 hover:bg-gray-200 dark:hover:bg-gray-700 dark:hover:text-gray-300 cursor-pointer transition-colors'
              >
                <PanelLeft style={{ fontSize: 16 }} />
              </div>
            </Tooltip>
          </div>
          <div className='flex flex-col gap-1 items-center'>
            {embedded && <Tooltip title='Về Funnelmetry' placement='right'>
              <button type='button' onClick={returnToPipeline} aria-label='Về Funnelmetry' className={smallMenuItemStyle()}>
                <HomeOutlined />
              </button>
            </Tooltip>}
            {nav.all.map(item => (
              <Link key={item.key} className='h-12 flex items-center' href={item.path}>
                <Tooltip title={item.name} placement='right'>
                  <div className={smallMenuItemStyle(item.isActive)}>
                    <item.IconComponent />
                  </div>
                </Tooltip>
              </Link>
            ))}
          </div>
        </div>
        <div className='shrink-0 py-2'>
          {/* Settings */}
          {canManage && <Popover
            content={settingsContent}
            trigger='click'
            placement='rightTop'
            open={settingsOpen}
            onOpenChange={setSettingsOpen}
            arrow={false}
            overlayInnerStyle={{ padding: 0, borderRadius: 12, overflow: 'hidden' }}
          >
            <Tooltip title={t('Setting')} placement='right'>
              <div className={cls(smallMenuItemStyle(isSettingsActive), 'mb-2')}>
                <SettingOutlined />
              </div>
            </Tooltip>
          </Popover>}
          <Tooltip title={t(isMenuExpand ? 'Close_Sidebar' : 'Show_Sidebar')} placement='right'>
            <div className={smallMenuItemStyle()} onClick={handleToggleMenu}>
              <PanelLeft />
            </div>
          </Tooltip>
        </div>
      </div>
    );
  }

  // ============ EXPANDED SIDEBAR ============
  return (
    <div className='flex flex-col h-screen min-h-0 overflow-hidden w-[240px] min-w-[240px] px-3 pt-2 bg-bar dark:bg-[#232734] animate-fade animate-duration-300'>
      {/* Collapse Toggle */}
      <div className='flex shrink-0 items-center justify-between h-9 mb-1 px-2'>
        {embedded ? <button type='button' onClick={returnToPipeline} aria-label='Về Funnelmetry'
          className='flex items-center gap-2 rounded-md py-1 text-xs text-blue-600 hover:text-blue-800 dark:text-blue-400'>
          <HomeOutlined /> Về Funnelmetry
        </button> : <span />}
        <Tooltip title={t('Close_Sidebar')}>
          <div
            onClick={handleToggleMenu}
            className='flex items-center justify-center w-7 h-7 rounded-md text-gray-400 hover:text-gray-600 hover:bg-gray-200 dark:hover:bg-gray-700 dark:hover:text-gray-300 cursor-pointer transition-colors'
          >
            <PanelLeft style={{ fontSize: 16 }} />
          </div>
        </Tooltip>
      </div>

      {/* New Task Button */}
      {canAnalyze && <button
        type='button'
        onClick={handleStartNewTask}
        className='flex shrink-0 items-center gap-3 w-full h-9 px-3 mb-1 rounded-[10px] text-[14px] font-medium text-[#1c1c1a] dark:text-[#e6e4df] hover:bg-[#efefeb] dark:hover:bg-white/[.06] transition-colors cursor-pointer'
      >
        <FormOutlined className='text-[17px] text-[#3f3f3a] dark:text-[#a8a59e]' />
        <span>{t('new_task')}</span>
      </button>}

      <nav aria-label={t('sidebar_extensions')} className='min-h-0 max-h-[55%] shrink overflow-y-auto overscroll-contain scrollbar-default'>
      {/* Extensions cluster (AntWork-style labeled group) */}
      <div role='group' aria-label={t('sidebar_extensions')} className='flex flex-col'>
        <div className='flex items-center h-8 px-3 text-[13px] font-medium text-[#1c1c1a] dark:text-[#e6e4df]'>
          <div className='mr-3 w-6 flex justify-center text-[17px] text-[#3f3f3a] dark:text-[#a8a59e]'>
            <BuildOutlined />
          </div>
          <span>{t('sidebar_extensions')}</span>
        </div>
        <div className='ml-[27px] pl-2 border-l-2 border-[#d6d8df] dark:border-white/[.15] flex flex-col gap-0.5'>
          {nav.extensions.map(item => (
            <Link
              href={item.path}
              aria-current={item.isActive ? 'page' : undefined}
              className={cls(
                'flex items-center gap-2 w-full h-8 px-3 rounded-[8px] cursor-pointer text-[13px] font-medium',
                'text-[#3f3f3a] dark:text-[#d4d2cc] hover:bg-[#efefeb] dark:hover:bg-white/[.06] transition-colors',
                {
                  'bg-[#ececea] text-[#1c1c1a] dark:bg-white/[.10] dark:text-[#e6e4df]': item.isActive,
                },
              )}
              key={item.key}
            >
              <span aria-hidden='true' className='flex w-4 shrink-0 justify-center text-[15px]'>
                <item.IconComponent />
              </span>
              <span className='truncate'>{item.name}</span>
            </Link>
          ))}
        </div>
      </div>

      {/* Functions */}
      <div className='flex flex-col'>{nav.main.map(item => navRow(item))}</div>

      <div className='flex flex-col'>{nav.tail.map(item => navRow(item))}</div>
      </nav>

      {/* All Tasks Section */}
      {canAnalyze && <div className='shrink-0 mt-2 mb-1 border-t border-gray-300/50 pt-2 px-2 dark:border-white/10'>
        <div className='flex items-center justify-between'>
          <span className='text-xs font-medium text-[#8b8b84] dark:text-[#7c7972]'>{t('all_tasks')}</span>
          <Link href='/conversations' aria-label={t('view_all')} className='inline-flex items-center'>
            <Tooltip title={t('view_all')}>
              <RightOutlined className='text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 cursor-pointer transition-colors text-xs leading-none' />
            </Tooltip>
          </Link>
        </div>
      </div>}
      <div aria-label={t('all_tasks')} role='region' className='flex-1 overflow-y-auto min-h-0 overscroll-contain scrollbar-default'>
        {canAnalyze && (loadingDialogues ? (
          <div className='px-2 pt-2'>
            <Skeleton active title={false} paragraph={{ rows: 4, width: '100%' }} />
          </div>
        ) : mergedDialogues.length > 0 ? (
          <div className='space-y-0.5'>
            {mergedDialogues.map(conv => (
              <Link
                key={conv.conv_uid}
                href={`/?id=${conv.conv_uid}`}
                aria-current={pathname === '/' && router.query.id === conv.conv_uid ? 'page' : undefined}
                className={cls(
                  'flex items-start gap-3 px-3 py-2.5 rounded-[10px] cursor-pointer text-sm transition-colors group',
                  pathname === '/' && router.query.id === conv.conv_uid
                    ? 'bg-blue-100/80 dark:bg-blue-500/20 ring-1 ring-inset ring-blue-300 dark:ring-blue-500/40'
                    : 'hover:bg-[#efefeb] dark:hover:bg-white/[.06]',
                )}
              >
                {runningConvIds.includes(conv.conv_uid) ? (
                  <span className='w-5 h-5 rounded-md bg-[#f0f0ec] dark:bg-white/10 border border-[#e6e6e2] dark:border-white/10 flex items-center justify-center flex-shrink-0 mt-0.5'>
                    <LoadingOutlined className='text-[11px] text-emerald-500' />
                  </span>
                ) : (
                  <MessageOutlined className='text-[#8b8b84] flex-shrink-0 text-xs mt-1' />
                )}
                <div className='flex-1 min-w-0'>
                  <div
                    className='font-medium truncate leading-5 text-[#3f3f3a] dark:text-[#d4d2cc]'
                    title={conversationTitle(conv.user_input, `${t('new_task')} · ${conv.conv_uid.slice(0, 8)}`, {
                      confirm: t('dashboard_chat_confirm'), revise: t('dashboard_chat_revise'),
                    })}
                  >
                    {conversationTitle(conv.user_input, `${t('new_task')} · ${conv.conv_uid.slice(0, 8)}`, {
                      confirm: t('dashboard_chat_confirm'), revise: t('dashboard_chat_revise'),
                    })}
                  </div>
                  {conv.gmt_created && (
                    <div className='text-[11px] text-gray-400 mt-0.5'>{formatRelativeTime(conv.gmt_created)}</div>
                  )}
                </div>
                <UnviewedResultDot
                  visible={!!unviewedResults[conv.conv_uid] && !runningConvIds.includes(conv.conv_uid)}
                />
                {!conv.read_only && <Tooltip title={t('ui_delete')}>
                  <DeleteOutlined
                    onClick={e => handleDeleteDialogue(e, conv.conv_uid)}
                    className='text-gray-300 hover:text-red-500 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0 mt-1'
                  />
                </Tooltip>}
              </Link>
            ))}
          </div>
        ) : (
          <div className='px-3 py-8 text-center'>
            <div className='text-gray-300 dark:text-gray-600 mb-2'>
              <MessageOutlined style={{ fontSize: 24 }} />
            </div>
            <p className='text-xs text-gray-400'>{t('no_tasks')}</p>
          </div>
        ))}
      </div>

      {/* Bottom: Settings + toggles */}
      <div className='shrink-0 pt-1 pb-1'>
        {/* Settings */}
        {canManage && <Popover
          content={settingsContent}
          trigger='click'
          placement='rightTop'
          open={settingsOpen}
          onOpenChange={setSettingsOpen}
          arrow={false}
          overlayInnerStyle={{ padding: 0, borderRadius: 12, overflow: 'hidden' }}
        >
          <div
            className={cls(
              'flex items-center w-full h-8 px-3 rounded-[10px] cursor-pointer text-[14px] font-medium',
              'text-[#1c1c1a] dark:text-[#e6e4df] hover:bg-[#efefeb] dark:hover:bg-white/[.06] transition-colors',
              { 'bg-[#ececea] dark:bg-white/[.10]': isSettingsActive },
            )}
          >
            <div className='mr-3 w-6 flex justify-center text-[17px] text-[#3f3f3a] dark:text-[#a8a59e]'>
              <SettingOutlined />
            </div>
            <span>{t('Setting')}</span>
          </div>
        </Popover>}
        <div className='flex items-center justify-around py-2 border-t border-dashed border-gray-200 dark:border-gray-700'>
          <Popover content={mode === 'dark' ? 'Light' : 'Dark'}>
            <div
              className='flex-1 flex items-center justify-center cursor-pointer text-[17px] text-[#8b8b84] hover:text-[#1c1c1a] dark:hover:text-[#e6e4df] transition-colors'
              onClick={handleToggleTheme}
            >
              {mode === 'dark' ? <Icon component={DarkSvg} /> : <Icon component={SunnySvg} />}
            </div>
          </Popover>
          <Popover trigger='click' content={
            <div className='flex flex-col gap-1' role='group' aria-label={t('language')}>
              {([['vi', 'Tiếng Việt'], ['en', 'English'], ['zh', '中文']] as const).map(([code, label]) => (
                <button key={code} type='button' className='rounded px-3 py-1 text-left hover:bg-gray-100 dark:hover:bg-gray-700' aria-pressed={i18n.language === code} onClick={() => handleChangeLang(code)}>{label}</button>
              ))}
            </div>
          }>
            <button type='button' className='flex-1 flex items-center justify-center cursor-pointer text-xl' aria-label={t('language')}>
              <GlobalOutlined />
            </button>
          </Popover>
          <Popover content={t(isMenuExpand ? 'Close_Sidebar' : 'Show_Sidebar')}>
            <div
              className='flex-1 flex items-center justify-center cursor-pointer text-[17px] text-[#8b8b84] hover:text-[#1c1c1a] dark:hover:text-[#e6e4df] transition-colors'
              onClick={handleToggleMenu}
            >
              <PanelLeft />
            </div>
          </Popover>
        </div>
      </div>
    </div>
  );
}

export default SideBar;
