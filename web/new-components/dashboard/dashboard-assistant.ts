import {
  DashboardAnnotationIntentResolution,
  DashboardAnnotationRecord,
  DashboardRecord,
  DashboardSchemaV1,
  DashboardSelectionTarget,
  DashboardSnapshot,
  DashboardWidgetResult,
} from '@/types/dashboard';

export type DashboardAnnotationIntent = 'modify' | 'explain' | 'anomaly';

export interface DashboardAnnotationDraft {
  id: string;
  target: DashboardSelectionTarget;
  intent?: DashboardAnnotationIntent;
  content: string;
}

export interface PersistedDashboardAnnotationIntent {
  annotation: DashboardAnnotationRecord;
  intent: DashboardAnnotationIntent;
}

const intentLabel: Record<DashboardAnnotationIntent, string> = {
  modify: 'Chỉnh sửa thành phần',
  explain: 'Giải thích chỉ số',
  anomaly: 'Phân tích bất thường',
};

export const hasDashboardAnnotationWorkflowMarker = (input: string): boolean =>
  /\[\[dashboard-annotation:[^\]]+\]\]/.test(input);

export const makeDashboardAnnotationDraft = (
  target: DashboardSelectionTarget,
  intent?: DashboardAnnotationIntent,
): DashboardAnnotationDraft => ({
  id: `${target.widget_id || target.filter_id || target.kind}-${Date.now().toString(36)}-${Math.random()
    .toString(36)
    .slice(2, 7)}`,
  target,
  intent,
  content:
    intent === 'explain'
      ? 'Giải thích ý nghĩa nghiệp vụ, cách tính và kết quả hiện tại của chỉ số này.'
      : intent === 'anomaly'
        ? 'Giải thích các nguyên nhân có thể dựa trên bằng chứng bất thường đã tính; đề xuất kiểm tra tiếp.'
        : '',
});

export const resolveDashboardAnnotationDrafts = (
  drafts: DashboardAnnotationDraft[],
  resolution: DashboardAnnotationIntentResolution,
): Array<DashboardAnnotationDraft & { intent: DashboardAnnotationIntent }> => {
  const ids = resolution.items.map(item => item.draft_id);
  if (ids.length !== drafts.length || new Set(ids).size !== ids.length || drafts.some(item => !ids.includes(item.id))) {
    throw new Error('Chưa nhận diện đủ các ghi chú. Vui lòng thử lại.');
  }
  for (const item of resolution.items) {
    const modes = [item.tasks.length > 0, Boolean(item.question?.trim()), Boolean(item.answered)].filter(Boolean);
    if (modes.length !== 1 || (item.answered && !resolution.reply?.trim()))
      throw new Error('Kết quả xử lý chưa đầy đủ. Vui lòng thử lại.');
  }
  return drafts.flatMap(draft =>
    resolution.items
      .find(item => item.draft_id === draft.id)!
      .tasks.map(task => ({
        ...draft,
        id: draft.id + ':' + task.intent,
        intent: task.intent,
        content: task.prompt,
      })),
  );
};

/** Keep the current view inspectable without sending entire result tables. */
export const buildDashboardAssistantContext = (
  schema: DashboardSchemaV1,
  filters: Record<string, unknown>,
  snapshot: DashboardSnapshot | null,
): Record<string, unknown> => {
  // Share a finite payload budget across widgets, rather than silently losing
  // the tail of small result sets or duplicating large tables in every turn.
  let remaining = 32000;
  return {
    dashboard: schema.dashboard,
    filters: schema.filters,
    filter_values: filters,
    refreshed_at: snapshot?.refreshed_at,
    result_note:
      'Use completeness metadata per widget. Partial previews cannot establish totals, comparisons or causes. Read the source when more evidence is needed.',
    widget_count: schema.widgets.length,
    widgets: schema.widgets.slice(0, 40).map(widget => {
      const result = snapshot?.widgets[widget.id];
      const rows: Record<string, unknown>[] = [];
      let valuesTruncated = false;
      for (const row of result?.rows.slice(0, 100) || []) {
        const entries = Object.entries(row);
        const bounded = Object.fromEntries(
          entries.slice(0, 16).map(([key, value]) => {
            if (typeof value === 'string' && value.length > 500) valuesTruncated = true;
            return [key, typeof value === 'string' ? value.slice(0, 500) : value];
          }),
        );
        const size = JSON.stringify(bounded).length;
        if (size > remaining) break;
        valuesTruncated ||= entries.length > 16;
        remaining -= size;
        rows.push(bounded);
      }
      return {
        id: widget.id,
        title: widget.title,
        type: widget.type,
        description: widget.description,
        query: { ...widget.query, sql: widget.query.sql?.slice(0, 4000) },
        encoding: widget.encoding,
        presentation: widget.presentation,
        style: widget.style,
        layout: schema.layouts.desktop.find(item => item.widget_id === widget.id),
        result: result
          ? {
              columns: result.columns.slice(0, 16),
              row_count: result.row_count,
              truncated: result.truncated,
              error: result.error,
              anomalies: result.anomalies,
              rows_sample: rows,
              included_row_count: rows.length,
              preview_complete:
                !result.truncated &&
                !valuesTruncated &&
                !result.error &&
                rows.length === result.rows.length &&
                rows.length === result.row_count,
              values_truncated: valuesTruncated,
            }
          : null,
      };
    }),
  };
};

export const buildDashboardAssistantPrompt = (
  record: DashboardRecord,
  items: PersistedDashboardAnnotationIntent[],
  widgetResults: Record<string, DashboardWidgetResult> = {},
): string => {
  const lines = items.flatMap(({ annotation, intent }, index) => {
    const anomalyEvidence = annotation.target.widget_id
      ? widgetResults[annotation.target.widget_id]?.anomalies || []
      : [];
    return [
      `${index + 1}. [[dashboard-annotation:${record.id}:${annotation.id}]] [${intentLabel[intent]}] ${annotation.target.label}`,
      `   Yêu cầu: ${annotation.prompt}`,
      `   Ngữ cảnh đã chọn: ${JSON.stringify(annotation.target)}`,
      ...(intent === 'anomaly' ? [`   Bằng chứng bất thường (chỉ đọc): ${JSON.stringify(anomalyEvidence)}`] : []),
    ];
  });
  const modificationIds = items.filter(item => item.intent === 'modify').map(item => item.annotation.id);
  return [
    `Tiếp tục xử lý bảng tổng quan ${record.id}; không tạo bản trùng.`,
    `Gọi load_dashboard_draft trước, dashboard_id phải là ${record.id}.`,
    'Xử lý lần lượt các ghi chú cùng đợt sau; nêu kết quả theo số thứ tự:',
    'Dùng ID ổn định cho đường dẫn sửa, ví dụ /widgets/by-id/{widget_id}/title; không dùng /widgets/{widget_id} hoặc chỉ số mảng. Tạo đủ đề xuất trước khi kết thúc.',
    ...(items.some(item => item.annotation.target.kind === 'filter')
      ? [
          'Khi sửa bộ lọc, cập nhật /filters/by-id/{filter_id}, /query/filter_parameters của thành phần liên quan và SQL chỉ đọc có tham số đặt tên; đổi tên hoặc tùy chọn thôi chưa đủ.',
          'Cập nhật /publication/filter_fields và truy vấn công bố. Ngày dùng start_parameter/end_parameter; chọn đơn dùng parameter. Dựa trên cấu trúc load_dashboard_draft và trường dữ liệu thật; kiểm tra trước khi đề xuất.',
          `Bộ lọc hiện tại: ${JSON.stringify(record.schema.filters)}`,
          `Liên kết thành phần: ${JSON.stringify(record.schema.widgets.map(widget => ({ id: widget.id, query: widget.query, publication: widget.publication })))}`,
        ]
      : []),
    ...lines,
    modificationIds.length
      ? `Gọi propose_dashboard_change riêng cho mỗi ghi chú sửa (annotation_id: ${modificationIds.join(
          ', ',
        )}); chỉ tạo đề xuất nhỏ, có thể kiểm tra; không lưu trực tiếp, chờ người dùng áp dụng.`
      : 'Không có yêu cầu chỉnh sửa trong đợt này; không thay đổi bảng tổng quan.',
    'Giải thích chỉ số dựa trên schema, phạm vi truy vấn và kết quả hiện có; không sửa bảng tổng quan.',
    'Phân tích bất thường chỉ giải thích bằng chứng đã được chương trình tính và lưu. Khi thiếu bằng chứng/dữ liệu hoặc mẫu số bằng không, trả lời chưa đủ dữ kiện; không suy đoán, tính lại, ghi đè kết luận của chương trình hay gọi công cụ sửa bảng tổng quan.',
  ].join('\n');
};
