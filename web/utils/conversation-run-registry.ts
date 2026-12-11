/** Browser-owned runs outlive the selected conversation, not the browser tab. */
export class ConversationRunRegistry {
  private runs = new Map<
    string,
    {
      controller: AbortController;
      question?: any;
      approvals: any[];
      progress?: any;
      replay?: any;
      resourceKey?: string;
    }
  >();
  start(id: string, controller: AbortController, replay?: any, resourceKey?: string) {
    this.runs.set(id, { controller, approvals: [], replay, resourceKey });
  }
  get(id: string | null) {
    return id ? this.runs.get(id) : undefined;
  }
  stop(id: string | null) {
    this.get(id)?.controller.abort();
  }
  stopAll() {
    for (const run of this.runs.values()) run.controller.abort();
    this.runs.clear();
  }
  finish(id: string, controller: AbortController) {
    if (this.get(id)?.controller === controller) this.runs.delete(id);
  }
  event(id: string, event: any, controller?: AbortController) {
    const run = this.get(id);
    if (!run || (controller && run.controller !== controller)) return;
    if (event.type === 'question.asked') run.question = event;
    if (['question.replied', 'question.rejected'].includes(event.type) && run.question?.request_id === event.request_id)
      run.question = undefined;
    if (event.type === 'model.progress' && Number.isInteger(event.calls) && event.calls >= 0) {
      run.progress = {
        calls: event.calls,
        estimatedCalls:
          Number.isInteger(event.estimated_calls) && event.estimated_calls > 0 ? event.estimated_calls : null,
      };
    }
    if (event.type === 'approval.requested' && !run.approvals.some(a => a.approval_id === event.approval_id))
      run.approvals.push(event);
    if (event.type === 'approval.resolved')
      run.approvals = run.approvals.filter(a => a.approval_id !== event.approval_id);
  }
}
