import type { ChatReplayPayload } from '@/types/scheduled-task';

/** Server-persisted execution references, not current composer choices. */
export function replayFromHistory(messages: { role: string; context: string }[]): ChatReplayPayload | null {
  let input = '';
  let replay: ChatReplayPayload | null = null;
  for (const row of messages) {
    if (row.role === 'human') {
      input = row.context;
      replay = null;
    }
    if (row.role !== 'view') continue;
    try {
      const payload = JSON.parse(row.context);
      const ext = payload.resource_context?.replay_ext_info;
      if (payload.type !== 'react-agent' || !ext || typeof ext !== 'object' || Array.isArray(ext)) continue;
      replay = {
        version: Array.isArray(ext.file_ids) && ext.file_ids.length ? 2 : 1,
        user_input: input,
        chat_mode: 'chat_react_agent',
        model_name: payload.model_name,
        select_param: '',
        ext_info: ext,
      };
    } catch {
      /* No exact replay metadata: require an explicit fresh send. */
    }
  }
  return replay;
}
