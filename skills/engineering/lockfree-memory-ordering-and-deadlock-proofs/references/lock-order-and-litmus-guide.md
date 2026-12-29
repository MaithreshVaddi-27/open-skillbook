# Lock-Order Graphs & Litmus Test Schemas

## 1. `locks` Mode Schema
```json
{
  "events": [
    {"thread": "T1", "holds": ["A"], "acquires": "B"},
    {"thread": "T2", "holds": ["B"], "acquires": "C"},
    {"thread": "T3", "holds": ["C"], "acquires": "A"}
  ]
}
```
Or explicit edges: `{"edges": [["A", "B"], ["B", "C"], ["C", "A"]]}`.

## 2. `orderings` Mode Schema
```json
{
  "pattern": "publish",
  "operations": [
    {"thread": "P", "op": "store", "var": "ready", "ordering": "relaxed", "non_atomic_payload": true},
    {"thread": "C", "op": "load", "var": "ready", "ordering": "relaxed", "non_atomic_payload": true}
  ]
}
```
Also supports `"pattern": "store-buffer"` (checks both threads use `seq_cst`) and `"op": "cas"` with `"aba_protected": false`.
