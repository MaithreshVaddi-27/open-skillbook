# Egress, NAT Gateways & Cloud Storage Cost Traps

## High-Leverage Architecture Fixes

| Cost Trap | Why Bills Explode Silently | Deterministic Fix |
| :--- | :--- | :--- |
| **NAT Gateway routing S3/DynamoDB traffic** | NAT charges hourly fee + `$0.045/GB` data processing on every byte to AWS public endpoints | Add `aws_vpc_endpoint` (`vpc_endpoint_type = "Gateway"`) for S3 and DynamoDB associated with private route tables |
| **Incomplete S3 multipart uploads** | Failed/aborted multipart parts stay in standard billing indefinitely invisible to normal `ListObjects` | Add `abort_incomplete_multipart_upload { days_after_initiation = 7 }` inside `aws_s3_bucket_lifecycle_configuration` |
| **CloudWatch Logs "Never expire"** | High-volume JSON/debug logs accumulate forever at ~$0.50/GB ingest + ~$0.03/GB/mo retention | Enforce `retention_in_days` (e.g., `14`–`30` days dev/debug, compliance-matched prod) and sample verbose `INFO` logs |
| **Legacy `gp2` EBS / RDS volumes** | `gp2` bills higher per-GB and forces over-provisioning GB just to buy burst IOPS | Migrate to `gp3` (`IOPS` and `throughput` decoupled independently at ~20% lower baseline price) |
| **Cross-AZ chatty clusters** | Synchronous replication / high-QPS RPCs between AZs incur bidirectional per-GB transfer | Keep batch workers/caches AZ-local (`topologySpreadConstraints` / same-AZ routing) when strict cross-AZ sync isn't required |

## Safe Cleanup Discipline (Read-Only Before Delete)

1. Identify orphaned resources (`available` EBS volumes, unassociated Elastic IPs, stopped instances >30d, snapshots >90d, idle ALBs) via read-only inventory queries first.
2. Verify tag owner + backup RPO/compliance retention before scheduling snapshots or noncurrent-version S3 expiration (deletion is irreversible).
