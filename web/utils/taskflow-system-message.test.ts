import { describe, expect, it } from 'vitest';
import { taskflowSystemMessage } from './taskflow-presentation';

describe('workflow system language', () => {
  it('translates system options without altering bindings or custom text', () => {
    expect(taskflowSystemMessage('按以上方案继续', 'vi')).toBe('Tiếp tục theo phương án này');
    expect(taskflowSystemMessage('按以上方案继续', 'en')).toBe('Continue with this plan');
    expect(taskflowSystemMessage('SQL：请选择datasources', 'vi')).toBe('SQL: hãy chọn nguồn dữ liệu');
    expect(taskflowSystemMessage('funnelmetry_handoff', 'vi')).toBe('funnelmetry_handoff');
    expect(taskflowSystemMessage('用户自己的内容', 'vi')).toBe('用户自己的内容');
  });
});
