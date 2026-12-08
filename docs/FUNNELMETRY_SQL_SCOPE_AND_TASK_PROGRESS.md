# SQL evidence and task progress

SQL evidence is descriptive metadata attached to executed results. It does not
alter analytical rows, certify a metric, or change query permissions.

`sql_result_scope` supports SELECT and set queries (UNION/UNION ALL, INTERSECT,
EXCEPT), including parenthesized queries. Set operations retain separate branch
projections/predicates and operator paths. CTE predicates, time expressions and
aggregate/window definitions remain attached to their query blocks. A branch's
dataset filter is never promoted to the entire combined result, and returned
rows are not assumed to belong to a specific branch. Bounded metadata indicates
partial extraction; captured SQL remains the full source. Session evidence
inventory retains the `set_operation` metadata for follow-up use.

Create a todo plan, then patch changed items by their returned stable IDs:

```json
{
  "update_mode": "merge",
  "todos": "[{\"id\":\"task-returned-id\",\"status\":\"completed\",\"evidence_ids\":[\"sql-artifact-id\"]}]"
}
```

Independent items may be `in_progress` simultaneously. Update a task when its
objective has been checked, without waiting for unrelated work. Successful tool
execution alone does not establish task completion. No additional model calls
are required by the mechanism.

Patches retain unspecified fields and unrelated tasks. Validation and commit
are serialized within a tool instance; invalid/duplicate-ID patches do not
partially mutate the plan. `replace` deliberately replaces a plan. The default
`auto` accepts legacy full snapshots without IDs and merges ID-based updates;
new callers should explicitly use `merge` after creation. Intentional replacement
can still remove work; it is not a concurrent patch operation.

The live UI receives committed snapshots as updates occur. The action-result
path uses the current committed plan instead of an older tool-result snapshot.
Task cards show concurrent work when collapsed. Timeline labels distinguish
recorded steps from currently active blocks; neither count equals the number
of business tasks. An active block may represent reasoning or grouped tools,
so its count is not an exact count of concurrently running network requests.

These implementation changes require a rebuilt deployment to affect live chat.
Persisted historical answers and analytical data are unchanged.
