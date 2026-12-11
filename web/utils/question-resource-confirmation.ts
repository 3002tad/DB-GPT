/** Only execution-prerequisite questions can be answered by resource selection.
 * Recognize the two exact legacy server prefixes while old runs still exist. */
export function resourceConfirmations(questions: { question: string; required_resource?: string }[], selection: {
  database?: string; knowledge?: string; filesReady?: boolean;
}): Record<number, string> {
  const result: Record<number, string> = {};
  questions.forEach((q, i) => {
    const resource = q.required_resource || (
      /^(Lượt này chưa có nguồn dữ liệu\.|No datasource is attached to this run\.)/.test(q.question) ? 'database' :
      /^(Lượt này chưa có kho tri thức\.|No knowledge base is attached\.)/.test(q.question) ? 'knowledge' : '');
    if (resource === 'database' && (selection.database || selection.filesReady)) {
      result[i] = selection.database ? `Datasource: ${selection.database}` : 'Use the attached files.';
    } else if (resource === 'knowledge' && selection.knowledge) result[i] = `Knowledge base: ${selection.knowledge}`;
  });
  return result;
}
