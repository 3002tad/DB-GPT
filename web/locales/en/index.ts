import { ChatEn } from './chat';
import { CommonEn } from './common';
import FinancialEn from './financial';
import { FlowEn } from './flow';
import KsEn from './knowledgeSource';
import { ObservabilityEn } from './observability';
import { PluginsEn } from './plugins';
import { SemanticCenterEn } from './semanticCenter';
import { SemanticProvenanceEn } from './semanticProvenance';
import { TaskflowEn } from './taskflow';
import WikiEn from './wiki';

const en: Record<string, unknown> = {
  popup_invalid_headers: 'Headers must contain valid JSON.',
  popup_invalid_mapping: 'Response mapping must contain valid JSON.',
  popup_evaluation_failed: 'Could not load evaluations.',
  popup_schedule_failed: 'Scheduled task operation failed.',
  popup_timeout: 'Request timed out. Your content is retained; check task history or try again later.',
  popup_service_failed: 'DB-GPT is unavailable (HTTP {{status}}). Please try again later.',
  popup_offline: 'You are offline. Reconnect and try again.',
  popup_connection_failed: 'Could not connect to DB-GPT. Check the service and proxy connection.',
  popup_connection_title: 'Connection error',
  popup_request_failed: 'Request failed. Please try again.',
  ...FinancialEn,
  ...ChatEn,
  ...FlowEn,
  ...CommonEn,
  ...ObservabilityEn,
  ...SemanticCenterEn,
  ...SemanticProvenanceEn,
  ...TaskflowEn,
  ...WikiEn,
  ...KsEn,
  ...PluginsEn,
};

export default en;
