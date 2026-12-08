import { dashboardUserDisplayText } from './dashboard-user-message';

/** Display only. Never use this value to reconstruct an execution request. */
export function conversationQuestion(input: unknown): string {
  let text = '';
  if (typeof input === 'string') text = input;
  else if (input && typeof input === 'object' && 'content' in input && Array.isArray(input.content)) {
    text = input.content
      .filter(part => part?.type === 'text' && typeof part.text === 'string')
      .map(part => part.text)
      .join(' ');
  }
  text = text.trim();
  // Only transport tags at the beginning are stripped; prose/body tags remain.
  for (let i = 0; i < 32; i++) {
    const next = text.replace(/^\[(?:Database|Knowledge|Skill|Tool):[^\]\r\n]{1,512}\]\s*/i, '');
    if (next === text) break;
    text = next;
  }
  // The composer serializes the selected skill as a leading /command. Paths
  // with further slashes and ordinary prose are not skill selectors.
  return text.replace(/^\/[a-zA-Z][\w.-]*(?=\s|$)\s*/, '').trim();
}

export function conversationTitle(
  input: unknown,
  fallback: string,
  labels?: { confirm: string; revise: string },
): string {
  const question = conversationQuestion(input);
  return (labels ? dashboardUserDisplayText(question, labels) : question) || fallback;
}
