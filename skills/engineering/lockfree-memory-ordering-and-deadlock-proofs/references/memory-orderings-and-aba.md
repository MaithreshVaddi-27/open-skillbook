# Memory Orderings, Happens-Before & ABA

## 1. C++20 / Rust Ordering Guarantees
- **`Relaxed`:** atomicity + per-variable modification order only. Zero cross-variable ordering — **never** use to publish non-atomic memory.
- **`Release` (store) / `Acquire` (load):** creates a `synchronizes-with` edge when the load reads the stored value (or its release sequence). All writes before `Release` become visible after `Acquire`.
- **`AcqRel` (RMW):** both `Acquire` on the read and `Release` on the write (needed on reference-count decrements before `free`/`drop`).
- **`SeqCst`:** adds a single total modification order across all `SeqCst` operations (required for Dekker/store-buffering litmus tests where two threads write distinct flags and read each other's).

## 2. ABA Problem in CAS Loops
1. Thread 1 reads `head = A` (whose `next = B`).
2. Thread 2 pops `A`, pops `B`, frees/reuses `A` (with new `next = C`), pushes `A` back.
3. Thread 1 executes `CAS(head, A, B)` — succeeds erroneously and drops `C` / corrupts freelist!
- **Fixes:** double-width tagged pointer `(ptr, epoch++)`, hazard pointers, or epoch-based reclamation (e.g., `crossbeam-epoch`).

## 3. Go Channel & Mutex Rules
- Sending on a channel happens-before the corresponding receive completes.
- Closing a channel happens-before a receive returning the zero value because the channel is closed.
- Calling `defer mu.Unlock()` inside a `for` loop leaks the lock until the enclosing function returns — extract loop body to a helper function or unlock explicitly on every exit path.
