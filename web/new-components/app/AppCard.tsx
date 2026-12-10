import { ChatContext } from '@/app/chat-context';
import i18n from '@/app/i18n';
import { apiInterceptors, newDialogue } from '@/client/api';
import { IApp } from '@/types/app';
import { Card, Tag, Tooltip, Typography } from 'antd';
import Image from 'next/image';
import { useRouter } from 'next/router';
import React, { useContext } from 'react';

const languageMap = {
  en: 'English',
  zh: '中文',
  vi: 'Tiếng Việt',
};

const AppCard: React.FC<{ data: IApp }> = ({ data }) => {
  const { setAgent: setAgentToChat, model, setCurrentDialogInfo } = useContext(ChatContext);
  const router = useRouter();
  return (
    <Card
      className='flex h-full flex-col bg-white rounded-lg dark:bg-[#232734] dark:text-white'
      hoverable
      bordered={false}
      onClick={async () => {
        const chatMode = data.team_mode === 'native_app' ? data.team_context.chat_scene || '' : 'chat_agent';
        const [, res] = await apiInterceptors(newDialogue({ chat_mode: chatMode, app_code: data.app_code }));
        if (res) {
          const binding = { chat_scene: chatMode, app_code: data.app_code };
          setCurrentDialogInfo?.(binding);
          localStorage.setItem('cur_dialog_info', JSON.stringify(binding));
          // 原生应用跳转
          if (data.team_mode === 'native_app') {
            const { chat_scene = '' } = data.team_context;
            router.push(`/chat?scene=${chat_scene}&id=${res.conv_uid}${model ? `&model=${model}` : ''}`);
          } else {
            setAgentToChat?.(data.app_code);
            // Agent teams own their model strategy; the global chat default
            // must not impersonate the team's effective model in the URL.
            router.push(`/chat/?scene=chat_agent&id=${res.conv_uid}`);
          }
        }
      }}
    >
      {/* title & functions */}
      <div className='flex items-center justify-between'>
        <div className='flex items-center '>
          <Image
            src={'/icons/node/vis.png'}
            width={44}
            height={44}
            alt={data.app_name}
            className='w-11 h-11 rounded-full mr-4 object-contain bg-white'
          />
          <div className='flex flex-col'>
            <Tooltip title={data?.app_name}>
              <span className='font-medium text-[16px] mb-1 line-clamp-1'>{data?.app_name}</span>
            </Tooltip>
            <div>
              <Tag color='default' className='text-xs'>
                {data.language === 'zh' && !i18n.language.startsWith('zh') ? 'Chinese' : languageMap[data.language]}
              </Tag>
              <Tag color='default' className='text-xs'>
                {data?.team_mode}
              </Tag>
            </div>
          </div>
        </div>
      </div>
      {/* content */}
      <Typography.Paragraph
        ellipsis={{
          rows: 2,
          tooltip: true,
        }}
        className='mt-4 text-sm text-gray-500 font-normal h-10'
      >
        {data?.app_describe}
      </Typography.Paragraph>
    </Card>
  );
};

export default AppCard;
