# AWS IAM Multi-Hop Blast Radius

## 1. Classic 2-Hop Escalations
- **`iam:PassRole` + `lambda:CreateFunction` (+ `InvokeFunction`):** creates a Lambda running as an admin role and invokes it.
- **`iam:PassRole` + `ec2:RunInstances` / `ecs:RegisterTaskDefinition`:** boots compute holding an admin instance profile/task role.
- **`iam:PutRolePolicy` / `iam:AttachRolePolicy` / `iam:CreatePolicyVersion`:** directly attaches `AdministratorAccess`.
- **Trust Policy `Principal: "*"` on `sts:AssumeRole`:** allows external takeover unless restricted by strict `Condition` (`aws:SourceAccount`, `token.actions.githubusercontent.com:sub`).

## 2. Remediation
- Pair `iam:PassRole` with exact `Resource` ARNs and `Condition: {"StringEquals": {"iam:PassedToService": "..."}}`.
- Attach AWS IAM **permissions boundaries** to developer/CI-creatable roles.
