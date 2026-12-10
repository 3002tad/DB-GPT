import { uiText } from '@/hooks/use-ui-text';
import type { ITaskflowRef } from '@/types/taskflow';

const phases: Record<string, string> = {
  理解需求: 'Understanding requirements',
  构建流程: 'Building workflow',
  修正生成结果: 'Revising generated workflow',
  校验流程: 'Validating workflow',
  完成: 'Completed',
};

/** System-authored messages only; never translate resource names or user prose. */
const workflowMessages: Record<string, [string, string]> = {
  按以上方案继续: ['Tiếp tục theo phương án này', 'Continue with this plan'],
  我要调整分析目标: ['Điều chỉnh mục tiêu phân tích', 'Revise the analysis objectives'],
  按以上目标创建: ['Tạo theo mục tiêu trên', 'Create with these objectives'],
  我要补充目标与输出: ['Bổ sung mục tiêu và đầu ra', 'Clarify objectives and outputs'],
  只使用用户提供的数据: ['Chỉ dùng dữ liệu tôi cung cấp', 'Use only user-provided data'],
  执行顺序: ['Thứ tự thực thi', 'Execution order'],
  'Execution order': ['Thứ tự thực thi', 'Execution order'],
  请补齐资源配置: ['Hãy bổ sung cấu hình tài nguyên còn thiếu.', 'Complete the missing resource configuration.'],
  请选择已启用的生成模型: ['Hãy chọn mô hình đang bật.', 'Select an enabled generation model.'],
  '候选尚未应用，请先处理候选': [
    'Hãy áp dụng hoặc bỏ phương án đang chờ trước.',
    'Apply or discard the pending candidate first.',
  ],
  '请先对当前版本成功试运行，再发布': [
    'Hãy chạy thử thành công phiên bản hiện tại trước khi công bố.',
    'Run the current revision successfully before publishing.',
  ],
  '需要先确认分析目标，当前画布保持不变。': [
    'Hãy xác nhận mục tiêu phân tích; sơ đồ được giữ nguyên.',
    'Confirm the analysis objectives; the canvas is unchanged.',
  ],
  '请先确认具体目标，当前画布保持不变。': [
    'Hãy xác nhận mục tiêu cụ thể; sơ đồ được giữ nguyên.',
    'Confirm the specific objectives; the canvas is unchanged.',
  ],
};

export function taskflowSystemMessage(value: string, language: string): string {
  if (language.startsWith('zh')) return value;
  const translation = workflowMessages[value];
  if (translation) return translation[language.startsWith('vi') ? 0 : 1];
  const resourceSummary = value.match(/^需要先确认(数据源|知识库)，当前画布保持不变。$/);
  const resourceQuestion = value.match(/^要使用哪个(数据源|知识库)？也可以说明只使用用户提供的数据。$/);
  const resource = resourceSummary?.[1] || resourceQuestion?.[1];
  if (resource) {
    const label = language.startsWith('vi')
      ? resource === '数据源'
        ? 'nguồn dữ liệu'
        : 'kho tri thức'
      : resource === '数据源'
        ? 'data source'
        : 'knowledge base';
    return resourceSummary
      ? language.startsWith('vi')
        ? `Hãy xác nhận ${label}; sơ đồ được giữ nguyên.`
        : `Confirm the ${label}; the canvas is unchanged.`
      : language.startsWith('vi')
        ? `Bạn muốn dùng ${label} nào? Có thể chỉ dùng dữ liệu do bạn cung cấp.`
        : `Which ${label} should be used? You may use only user-provided data.`;
  }
  const gap = value.match(/^(.*?)(?:：请选择|: select )(datasources|knowledge)$/);
  if (gap)
    return `${gap[1]}: ${
      language.startsWith('vi')
        ? gap[2] === 'datasources'
          ? 'hãy chọn nguồn dữ liệu'
          : 'hãy chọn kho tri thức'
        : `select ${gap[2] === 'datasources' ? 'a data source' : 'a knowledge base'}`
    }`;
  return value;
}

const templateVi: Record<string, [string, string]> = {
  taskflow_db_analysis_template: [
    'Phân tích cơ sở dữ liệu',
    'Xác định định nghĩa và kế hoạch → phân tích xu hướng và chất lượng song song → rà soát → báo cáo HTML.',
  ],
  taskflow_db_fetch_template: [
    'Truy vấn dữ liệu',
    'Câu hỏi nghiệp vụ → đối chiếu định nghĩa → truy vấn SQL chỉ đọc → kiểm tra và ghi chú phạm vi.',
  ],
  taskflow_db_qa_template: [
    'Hỏi đáp schema và tài liệu',
    'Kiểm tra cấu trúc bảng và định nghĩa nghiệp vụ trước khi tổng hợp câu trả lời có nguồn dẫn.',
  ],
};

export function taskflowTemplateText(item: ITaskflowRef, language: string) {
  const vi = language.startsWith('vi') && item.isTemplate ? templateVi[item.name] : undefined;
  return { label: vi?.[0] || item.label, description: vi?.[1] || item.description };
}

/** Translate known runtime phase labels, never arbitrary Agent messages. */
export function taskflowPhase(phase: string | undefined, language: string) {
  return phase && phases[phase] ? uiText(language, phase, phases[phase]) : phase || '';
}

const placeholderEnglish: Record<string, string> = {
  '明确本节点要完成什么、输出什么': "Describe this node's objective and expected output",
  'sse:https://mcp.example.com/sse(每行一个)': 'sse:https://mcp.example.com/sse (one per line)',
  '关注趋势变化与同比 / 环比，识别异常波动并给出可能原因。':
    'Describe trends, period comparisons and anomalies to investigate.',
  '请确认分析结论口径，确认后生成报告': 'Confirm the interpretation of the analysis before generating the report',
};

export function taskflowPlaceholder(value: string | null | undefined, language: string) {
  return value && placeholderEnglish[value] ? uiText(language, value, placeholderEnglish[value]) : value || undefined;
}
