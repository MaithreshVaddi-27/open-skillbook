# Handoff Contracts & Parallel Write Isolation

## 1. Graph JSON Schema (`audit_agent_graph.py`)
```json
{
  "max_hops": 12,
  "nodes": [
    {"id": "coder_a", "retries": 2, "fanout": 1, "timeout_s": 60, "writes": ["src/a.py"], "side_effect": false}
  ],
  "edges": [["plan", "coder_a"]],
  "parallel_groups": [["coder_a", "coder_b"]]
}
```

## 2. Write Isolation
- Give concurrent file-editing workers disjoint file globs **or** separate git worktrees/branches merged by one single integrator step.
- Never silently truncate failed branch outputs during fan-in — preserve explicit `errors[]` alongside partial `results[]`.
