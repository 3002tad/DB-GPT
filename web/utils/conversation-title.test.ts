import { describe, expect, it } from 'vitest';
import { conversationQuestion, conversationTitle } from './conversation-title';

describe('conversation display titles', () => {
  it('uses the original question without mutating the request', () => {
    const input =
      '[Database: funnelmetry_handoff] [Knowledge: kb-v2] /funnelmetry-ecommerce-analysis Trong tháng 10/2026, nguồn nào cần ưu tiên?';
    expect(conversationQuestion(input)).toBe('Trong tháng 10/2026, nguồn nào cần ưu tiên?');
    expect(input).toContain('[Database: funnelmetry_handoff]');
  });
  it('handles resource order, tool tags, whitespace and API prompts', () => {
    expect(
      conversationQuestion(' [Tool: sql_query]\n[Skill: analysis] [Knowledge: kb]\n[Database: db] Câu hỏi gốc'),
    ).toBe('Câu hỏi gốc');
    expect(conversationQuestion('/agent-browser Kiểm tra báo cáo')).toBe('Kiểm tra báo cáo');
  });
  it('keeps body annotations, URLs, paths and unknown leading tags', () => {
    for (const text of [
      'So sánh [Database: a] với b',
      'https://example.test/report',
      '/api/v1/orders báo lỗi',
      '[October] Phân tích',
      'SELECT * FROM x',
    ]) {
      expect(conversationQuestion(text)).toBe(text);
    }
  });
  it('supports multimodal questions and safe empty fallbacks', () => {
    const value = {
      content: [
        { type: 'image_url', image_url: {} },
        { type: 'text', text: '[Database: db] /analysis Phân tích ảnh' },
      ],
    };
    expect(conversationTitle(value, 'New task')).toBe('Phân tích ảnh');
    for (const input of [null, {}, { content: 'bad' }, '[Database: db] /analysis', ''])
      expect(conversationTitle(input, 'New task')).toBe('New task');
  });
  it('preserves dashboard control labels and full-length titles', () => {
    expect(
      conversationTitle('[Database: db] [[confirm-dashboard-plan:123]]', 'New', {
        confirm: 'Xác nhận',
        revise: 'Chỉnh sửa',
      }),
    ).toBe('Xác nhận');
    const question = 'Phân tích '.repeat(30).trim();
    expect(conversationTitle('[Database: db] ' + question, 'New')).toBe(question);
  });
});
