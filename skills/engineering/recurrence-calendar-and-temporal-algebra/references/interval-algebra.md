# Half-Open Interval Algebra

Represent every span as `[start, end)` (start inclusive, end exclusive):
- Two sorted intervals `(s1, e1)` and `(s2, e2)` **overlap** iff `s2 < e1`.
- They are **contiguous** iff `s2 == e1`.
- There is a **gap** iff `s2 > e1`.
- Always reject invalid intervals where `end <= start`.
