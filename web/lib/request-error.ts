import i18next from 'i18next';
import { notification } from 'antd';
import axios from 'axios';

export function connectionFailureMessage(error: unknown): string | null {
  const text = error instanceof Error ? error.message : String(error || '');
  const status = axios.isAxiosError(error) ? error.response?.status : undefined;
  const code = axios.isAxiosError(error) ? error.code : undefined;
  if (code === 'ERR_CANCELED' || (error instanceof Error && error.name === 'AbortError')) return null;
  if (code === 'ECONNABORTED' || code === 'ETIMEDOUT' || /timeout|timed out/i.test(text)) {
    return i18next.t('popup_timeout');
  }
  if (status && [502, 503, 504].includes(status))
    return i18next.t('popup_service_failed', { status });
  if (code === 'ERR_NETWORK' || /network error|failed to fetch|load failed|network request failed/i.test(text)) {
    if (typeof navigator !== 'undefined' && navigator.onLine === false) return i18next.t('popup_offline');
    return i18next.t('popup_connection_failed');
  }
  return null;
}

let lastFailure = { key: '', at: 0 };
export function notifyRequestError(error: unknown, fallback = i18next.t('popup_request_failed')) {
  const connection = connectionFailureMessage(error);
  const description = connection || (error instanceof Error ? error.message : fallback);
  const key = connection ? 'dbgpt-connection-failure' : `dbgpt-request-${description}`;
  const now = Date.now();
  if (lastFailure.key === key && now - lastFailure.at < 5000) return;
  lastFailure = { key, at: now };
  notification.error({ key, message: i18next.t(connection ? 'popup_connection_title' : 'ui_request_error'), description, duration: 6 });
}
