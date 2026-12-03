# Autoscaling Ceilings, K8s Bin-Packing & Commitments

## Bounded Scaling & Queue Safety

- **Hard Upper Bounds Always:** Every ASG (`max_size`), Managed Node Group (`max_size`), ECS AutoScaling target (`max_capacity`), Serverless reserved/max concurrency, and Kubernetes HPA (`spec.maxReplicas`) must carry an explicit cap sized to budget + downstream DB connection limits.
- **Anti-Flapping Stabilization:** Configure Kubernetes HPA `behavior.scaleDown.stabilizationWindowSeconds` (`>= 300s`) so transient metric dips don't thrash pods and image pulls.
- **Scale-to-Zero Non-Prod:** Dev/staging clusters, preview environments, and GPU dev sandboxes should enforce scheduled shutdown or TTL expiry (`auto_destroy_at` tag + sweep job).

## Kubernetes Right-Sizing & ResourceQuota

- Over-requested `resources.requests.memory` / `cpu` forces cluster autoscalers to spin up extra nodes while actual node utilization sits at `15%`.
- Pair container `requests` (based on observed p95 baseline) + `limits` with namespace `ResourceQuota` + `LimitRange` defaults so runaway workloads fail fast rather than exhausting cluster budget.

## Commitment Sizing Rules (Savings Plans / RIs / CUDs)

1. Never buy 1-year or 3-year commitments from peak capacity—size **only to steady 24/7 floor utilization** (`60–75%` of minimum p10 baseline over 60 days).
2. Cover predictable baseline with Compute Savings Plans / CUDs (flexible across instance families/regions), handle variable daytime peaks via on-demand, and push fault-tolerant batch/CI workloads onto Spot/Preemptible capacity with graceful drain (`SIGTERM` interruption handlers).
