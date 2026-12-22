/** Presentation-only glossary for mixed Vietnamese analytical narration.
 * Source quotations, identifiers, code and destinations must stay byte-identical.
 * Unknown words remain visible rather than being deleted or guessed.
 */
const glossary: Record<string, string> = {
  梯度: 'mức biến thiên', 覆盖: 'bao phủ', 粒度: 'mức chi tiết',
  同比: 'so với cùng kỳ', 环比: 'so với kỳ trước',
  分母: 'mẫu số', 分子: 'tử số', 占比: 'tỷ trọng',
  趋势: 'xu hướng', 增长: 'tăng trưởng', 下降: 'giảm',
};

export function analyticalProse(text: string, language = 'en'): string {
  if (!language.startsWith('vi') || !/[\u4e00-\u9fff]/.test(text)) return text;
  let fenced = false;
  return text.split(/(\r?\n)/).map(line => {
    if (/^\s*(?:```|~~~)/.test(line)) { fenced = !fenced; return line; }
    // Indented code and quoted evidence are deliberately untouched.
    if (fenced || /^(?: {4}|\t|\s*>)/.test(line)) return line;
    const protectedParts = /(`+[^`]*`+|!?(?:\[[^\]]*\])\([^)]*\)|https?:\/\/\S+|\/(?:images|api)\/\S+|"[^"\n]*"|'[^'\n]*'|“[^”\n]*”|「[^」\n]*」|<[^>]*>)/g;
    return line.split(protectedParts).map((part, index) => {
      if (index % 2) return part;
      return part.replace(/[\u4e00-\u9fff]+/g, (word, offset: number) => {
        // Translate only complete known glossary words, never parts of a name.
        const replacement = glossary[word];
        if (!replacement) return word;
        const before = part[offset - 1] || '';
        const after = part[offset + word.length] || '';
        if (/[_.$/@]/.test(before) || /[_.$/@]/.test(after)) return word;
        return `${/[\p{L}\p{N}]/u.test(before) ? ' ' : ''}${replacement}${/[\p{L}\p{N}]/u.test(after) ? ' ' : ''}`;
      });
    }).join('');
  }).join('');
}
