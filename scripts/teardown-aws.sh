#!/usr/bin/env bash
# Destroys the Praxis EKS stack in the order that avoids orphans.
# Kubernetes creates load balancers and EBS volumes that Terraform does not know
# about, so they go first. Needs: aws, kubectl, terraform (or tofu).
# Run from the repo root:  REGION=<region> CLUSTER=praxis scripts/teardown-aws.sh
set -euo pipefail

: "${REGION:?set REGION to the region you applied in}"
CLUSTER="${CLUSTER:-praxis}"
TF="${TF:-terraform}"
TFDIR="$(cd "$(dirname "$0")/.." && pwd)/deploy/aws/terraform"

echo "This deletes cluster '$CLUSTER' in $REGION and everything Kubernetes made for it."
read -r -p "Type the cluster name to continue: " answer
[ "$answer" = "$CLUSTER" ] || { echo "not confirmed"; exit 1; }

aws eks update-kubeconfig --region "$REGION" --name "$CLUSTER" >/dev/null

echo "1/4 deleting LoadBalancer services"
kubectl get svc -A --no-headers \
  -o custom-columns=NS:.metadata.namespace,NAME:.metadata.name,TYPE:.spec.type |
  awk '$3 == "LoadBalancer" {print $1, $2}' |
  while read -r ns name; do kubectl delete svc -n "$ns" "$name" --wait=true; done

echo "2/4 deleting persistent volume claims"
kubectl delete pvc -A --all --wait=true || true

echo "3/4 terraform destroy"
(cd "$TFDIR" && "$TF" destroy)

echo "4/4 checking for leftovers tagged to this cluster"
aws elbv2 describe-load-balancers --region "$REGION" \
  --query "LoadBalancers[?contains(LoadBalancerName, 'k8s')].LoadBalancerArn" --output text
aws ec2 describe-volumes --region "$REGION" \
  --filters "Name=tag-key,Values=kubernetes.io/cluster/$CLUSTER" \
  --query "Volumes[].VolumeId" --output text
echo "Anything printed above is still billing. Delete it by hand."
