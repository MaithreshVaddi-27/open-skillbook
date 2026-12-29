# AWS IAM Multi-Hop Blast Radius & Condition Bypasses

## 1. Classic 2-Hop Privilege Escalations

| Primitive A | Primitive B | Resulting Privilege |
| :--- | :--- | :--- |
| `iam:PassRole` (`*` or admin role) | `lambda:CreateFunction` (+ `InvokeFunction`) | Executes arbitrary code under the passed admin role |
| `iam:PassRole` | `ec2:RunInstances` / `ec2:RequestSpotInstances` | Launches instance with privileged instance profile (IMDS creds) |
| `iam:PassRole` | `ecs:RegisterTaskDefinition` / `glue:CreateJob` / `sagemaker:CreateNotebookInstance` / `codebuild:CreateProject` | Arbitrary code execution with target IAM role |
| `iam:PutRolePolicy` / `iam:AttachRolePolicy` / `iam:CreatePolicyVersion` / `iam:SetDefaultPolicyVersion` | *(single-hop)* | Direct self-elevation to `AdministratorAccess` |
| `iam:UpdateAssumeRolePolicy` | `sts:AssumeRole` | Rewrites trust policy on a privileged role to trust caller |

## 2. Explicit `Deny`, SCPs & Scope Precision

- **Evaluation order:** AWS evaluates **Explicit `Deny`** > SCP / permissions boundary intersection > Explicit `Allow` > implicit deny. Unconditional `Deny` on `iam:PassRole` blocks the 2-hop chain; conditional `Deny` may still have bypass paths if missing condition keys (`Null` check / `aws:PrincipalArn` nuances).
- **Wildcard ARNs:** `arn:aws:iam::123456789012:role/*` or `role/app-*` is effectively wildcard escalation if any privileged role matches the pattern.
- **Trust policy `Principal: "*"`:** Allows *any* AWS account or caller to assume the role unless constrained by `Condition` (`aws:SourceAccount`, `aws:SourceArn`, or exact OIDC `sub` — never wildcard `token.actions.githubusercontent.com:sub` without branch/repo pin!).

## 3. Minimal Remediation Pattern

1. Restrict `iam:PassRole` `Resource` to exact non-admin role ARNs.
2. Add `Condition: {"StringEquals": {"iam:PassedToService": "lambda.amazonaws.com"}}`.
3. Attach **IAM permissions boundaries** on every role that CI/developers can create or attach policies to.
4. Note what static single-policy JSON cannot prove: cross-account trusts, SCPs, session policies, and resource policies on KMS/S3/Secrets Manager must be verified separately (`UNVERIFIED`).
