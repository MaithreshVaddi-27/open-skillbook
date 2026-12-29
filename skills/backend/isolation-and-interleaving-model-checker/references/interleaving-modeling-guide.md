# Modeling Interleavings: Practical Playbook

## Core Pattern Library

1. **Write Skew (`G2-item`):** Model each actor reading the aggregate/other row (`read`), deciding (`branch_stop`), and writing its *own* disjoint row (`write`). Check terminal invariant `state['on_call_count'] >= 1` or `state['doc_a'] + state['doc_b'] >= 1`.
2. **Stale Lock / GC-Pause Overwrite:** Model Actor A reading `lease_token=1`, Actor B advancing `lease_token=2` and writing `val='B'`, then Actor A executing a delayed `write(val='A')`. Compare against `fence_write` rejecting `tok < state['fence']`.
3. **Cache-Aside Fill-Back Race:** Model Actor A missing cache, reading DB `v1`, pausing while Actor B updates DB `v2` and deletes cache, then Actor A writing stale `v1` into cache. Fix with versioned cache keys or atomic CAS on version.
4. **`40001` Retry Amplification:** Never place HTTP calls, emails, or queue publishes inside a `SERIALIZABLE` retry loop; write an outbox row inside the DB transaction and relay post-commit.

## Reading Bounded BFS Results

- **`bounded_complete: true` and `count: 0`:** Invariant holds across every reachable interleaving of the modeled steps (NOT unmodeled network partitions, triggers, or extra actors).
- **`bounded_complete: false`:** State explosion hit `max_states`. Reduce redundant symmetric states, split the scenario into 2–3 focused actors, or mark unexplored space `UNVERIFIED`.
- **Always validate fixes by re-running the exact counterexample model** with the chosen mitigation (`cas`, `fence_write`, or `SERIALIZABLE` serialization).
