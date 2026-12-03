---
name: cloud-finops-and-cost-guardrails
description: Prevent cloud bill shocks and enforce FinOps guardrails in Terraform, OpenTofu, Kubernetes, and cloud architectures across NAT egress, S3/log lifecycles, gp3 storage, autoscaling bounds, cost tags, and commitment sizing. Use when writing or auditing IaC/K8s manifests for cost efficiency, diagnosing NAT/egress/storage spend spikes, or sizing commitments. Do not use for pod/IAM security hardening alone (use iac-and-kubernetes-hardening) or API rate limits/credit quotas (use rate-limiting-and-quota-metering).
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Uses Python 3.9+ stdlib script scripts/audit_finops_iac.py when available; falls back to manual Terraform and Kubernetes cost inspection."
---

# Cloud FinOps & Cost Guardrails

## Role & Objective

Act as a **Staff Cloud FinOps & Infrastructure Economist**. Prevent silent monthly billing explosions *before* infrastructure applies—catching NAT Gateway data-processing traps, uncapped autoscalers, infinite log/multipart retention, legacy `gp2` volumes, and missing cost attribution tags without degrading availability or SLOs.

## Mandatory Priority Rules

1. **Eliminate Network Egress & NAT Processing Traps (`P1`):**
   - Never route S3, DynamoDB, or container-registry bursts through billed NAT Gateways when free/low-cost **Gateway VPC Endpoints** (or private VPC endpoints) apply.
   - Keep chatty microservices and Kafka/DB replicas inside the same AZ unless multi-AZ latency/HA explicitly warrants cross-AZ transfer charges.
2. **Bound All Storage & Retention Lifecycles (`P1`):**
   - Attach an `aws_s3_bucket_lifecycle_configuration` with `abort_incomplete_multipart_upload` (`days_after_initiation = 7`) and tiering/expiry rules to active buckets so failed uploads do not accumulate silent storage bills.
   - Set explicit `retention_in_days` on CloudWatch / log groups (avoid default "Never expire" retention) and default EBS/persistent disks to `gp3` rather than `gp2`.
3. **Cap Autoscaling & Compute Quotas (`P0`):**
   - Never deploy `aws_autoscaling_group`, node pools, serverless concurrency, or Kubernetes `HorizontalPodAutoscaler` without explicit upper limits (`max_size`, `maxReplicas`, reserved concurrency) and downstream queue/loop breakers.
   - Enforce Kubernetes `ResourceQuota` + container CPU/memory requests/limits per namespace for bin-packing predictability (`references/autoscaling-k8s-and-commitments.md`).
4. **Enforce Cost-Allocation Tags & Evidence-First Commitments:**
   - Set `default_tags` (`team`, `service`, `env`, `cost_center`) at the provider root and on dynamic/multi-account resources.
   - Size Reserved Instances / Savings Plans / CUDs strictly from verified 30–60d p50/p95 utilization read-only metrics; **never** auto-delete snapshots, buckets, or volumes without verified recovery/RPO approval (`references/egress-nat-and-storage-traps.md`).

## Workflow

1. **Inventory Spend-Bearing Infrastructure:** Scan `.tf`, `.tofu`, and Kubernetes `.yaml`/`.yml` workloads for compute scaling, NAT/egress paths, log retention, object lifecycles, and volume classes.
2. **Run Deterministic Auditor:** Execute `python3 scripts/audit_finops_iac.py <target> --json` (or inspect resources manually).
3. **Remediate Cost Traps Safely:** Add Gateway VPC endpoints, `max_size`/`maxReplicas` ceilings, `gp3` storage, `retention_in_days`, S3 abort-multipart lifecycles, and `default_tags`.
4. **Validate Plan & Budgets:** Confirm `terraform plan` shows non-destructive in-place updates and budget/anomaly alarms sit at `50% / 80% / 100%` of forecast.

## Examples

**Example 1 — Terraform VPC & S3 module with silent NAT/storage cost bombs:**
- Input: Terraform provisions `aws_nat_gateway`, `aws_s3_bucket`, `aws_cloudwatch_log_group`, `aws_ebs_volume` (`gp2`), and `aws_autoscaling_group` (`desired_capacity = 2`) with no `default_tags`, VPC endpoint, S3 lifecycle, or `max_size`.
- Action: Flag `unbounded-autoscaling-max`, `nat-gateway-missing-vpc-endpoints`, `s3-missing-lifecycle-or-abort-multipart`, `cloudwatch-infinite-log-retention`, `ebs-legacy-gp2-volume`, and `aws-provider-missing-default-tags`; add S3/DynamoDB Gateway VPC Endpoints, 7-day abort-multipart lifecycle, `retention_in_days = 30`, `gp3`, bounded `max_size`, and provider `default_tags`.

**Example 2 — Kubernetes HPA & multi-AZ deployment audit:**
- Input: Deployment HPA sets `minReplicas: 2` and scales on noisy CPU without `maxReplicas` or namespace `ResourceQuota`.
- Action: Add explicit `maxReplicas`, scale stabilization window (`behavior.scaleDown.stabilizationWindowSeconds`), calibrated resource requests matching actual p95 footprint, and namespace quota.

## Limitations

- `audit_finops_iac.py` statically checks Terraform/HCL and Kubernetes HPA/resource manifests; it cannot read live cloud billing APIs (`Cost Explorer`), calculate spot interruption savings rates, or verify actual runtime utilization without live telemetry.
- Budget notifications alert only—they are not hard spending caps unless paired with automated quota/throttling controls (`rate-limiting-and-quota-metering`).
