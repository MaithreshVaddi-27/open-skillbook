# Orchestration Failure Patterns

## 1. Retry Amplification (`∏ r_i`)
When each nested layer retries `3×` (supervisor → planner → worker → tool), a single transient fault triggers `3 × 3 × 3 × 3 = 81` calls, blowing token budgets and causing downstream outages.
- **Fix:** Retry at **one** layer only (or pass a shared remaining retry budget header down the call graph) with jitter and exponential backoff.

## 2. Unbounded Ping-Pong Cycles
Supervisor delegates to Reviewer → Reviewer sends back to Coder → Coder returns to Supervisor indefinitely without progress.
- **Fix:** Require global `max_hops` and detect repeating state hashes (`state_seen`) to escalate cleanly to human/abort.

## 3. Non-Idempotent Checkpoint Replay
If a graph crashes after step 2 calls an external payment/PR/email API and before saving the checkpoint, replaying step 2 fires the side effect twice.
- **Fix:** Persist an idempotency key per `(run_id, node_id, input_hash)` before dispatching side effects.
