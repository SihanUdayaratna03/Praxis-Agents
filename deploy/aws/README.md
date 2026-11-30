# Praxis on AWS (EKS, Spot)

**Written, never applied.** An EKS cluster bills by the hour. The control plane is
$0.10 per cluster per hour on the standard version, and nodes, load balancers and
disks bill on top (AWS EKS pricing page, read 2026-11-30). Plan for hours, then
tear it down.

What `terraform/` creates: a new VPC, one EKS cluster, one Spot node group, the
EBS CSI driver, two ECR repositories, a GitHub Actions role reached by OIDC, and a
monthly budget alarm. ADR 0041 has the reasons.

## Run it

You need your own AWS account, `aws`, `kubectl` and `terraform` (or `tofu`).

```
cd deploy/aws/terraform
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars`: pick a region that holds none of your other resources,
put your own address in `api_allowed_cidrs`, your e-mail for the budget alarm and
your `owner/repository`. The file is gitignored.

```
terraform init
terraform plan
terraform apply
```

Read the plan before you apply. Then `terraform output kubeconfig_command`, run
what it prints, and install OpenChoreo with its own guide for EKS. Make the
default StorageClass the EBS driver's before you install it. Not verified: what a
fresh cluster ships as default.

## Tear it down

```
REGION=<region> scripts/teardown-aws.sh
```

It deletes LoadBalancer services and volume claims first, since Terraform does
not know about them, then destroys the stack and lists any load balancer or
volume still left. On Windows run it from Git Bash.

## CI

GitHub's `terraform` job runs `fmt -check`, `init -backend=false` and `validate`.
It needs no AWS credentials. To let a workflow push images, put the
`github_ci_role_arn` output in a repository variable. No workflow does that yet.
