# Clock Skew, N+1 Waterfalls & Retry Storms

- **Clock Skew:** `child.start < parent.start` or `child.end > parent.end` across different hosts means wall-clock timestamps cannot be subtracted reliably without NTP/monotonic correction.
- **N+1 Waterfall:** `>= 5` sibling spans calling the same `service:operation` sequentially (`next.start >= prev.end`) multiplies round-trip latency linearly — replace with batch lookup or bounded parallel fan-out.
- **Retry Storm:** `>= 3` sibling spans sharing the same `service:operation` with `status == "ERROR"` indicates amplification that worsens downstream saturation.
