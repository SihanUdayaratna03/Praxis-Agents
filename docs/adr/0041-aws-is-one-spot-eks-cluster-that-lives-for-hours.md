---
id: ADR-0041
status: proposed
date: 2026-11-30
decision_maker: Sihan Udayaratna
impact: medium
supersedes: null
superseded_by: null
---

# 0041 — AWS is one Spot EKS cluster that lives for hours, in its own VPC

## Chosen

Terraform in `deploy/aws/terraform/` creates a new VPC with two public subnets,
an EKS cluster whose Kubernetes API is open only to the address the user
supplies, one managed node group on Spot capacity, the EBS CSI driver through Pod
Identity, two immutable-tag ECR repositories, a GitHub Actions role reached by
OIDC, and a monthly budget alarm. Nothing is applied by CI. The user runs
`terraform apply`, and `scripts/teardown-aws.sh` removes load balancers and
volumes first and then destroys the stack.

## Rejected

| Option | Why not |
| ------ | ------- |
| The existing k3s on EC2 | It is not Kubernetes 1.34 or newer with a LoadBalancer and a default StorageClass, which the OpenChoreo install guide asks for. It is also the user's other project. |
| Private subnets plus a NAT gateway | A NAT gateway bills by the hour for nothing a few-hour demo needs. |
| Community EKS and VPC modules | Each would add a version this repository cannot check offline. Plain resources are longer and fully readable. |
| An S3 bucket for store snapshots | Nothing in Praxis writes snapshots yet, so the bucket would be dead weight. It is in BACKLOG. |
| Static access keys for CI | OIDC gives short-lived credentials and leaves nothing to leak. |

## What was known at the time

The EKS control plane is listed at $0.10 per cluster per hour on the standard
version, and worker nodes bill separately (AWS EKS pricing page, read
2026-11-30). The EKS version page lists 1.34 to 1.37. The OpenChoreo install guide
needs 1.34 or newer. Not known: the Spot price of the chosen types today, whether
the default StorageClass on a fresh cluster works with the EBS driver, and the
real memory the four OpenChoreo planes need.

## Assumptions

| # | Assumption | Predicate | Expiry condition |
| - | ---------- | --------- | ---------------- |
| 1 | The cluster runs for at most one working day per apply | `cluster_hours_per_apply <= 24` | `when(clusters_left_running > 0)` |
| 2 | Three Spot nodes of four vCPUs fit the four OpenChoreo planes | `pods_pending_after_install == 0` | `on_event("the first AWS apply")` |
| 3 | No credential or account identifier is committed | `identifiers_in_repo == 0` | `when(terraform_variables_with_defaults_for_identity > 0)` |

## Consequences

**Accepted costs.** Public nodes face the internet behind security groups. A
reclaimed Spot node causes a reschedule and, for the single Praxis replica, a
restart that resets the demo store.

**Reversal cost.** Low. It is one directory and one script, and destroying the
stack leaves nothing else behind.
