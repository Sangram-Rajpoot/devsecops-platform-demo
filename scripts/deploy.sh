#!/usr/bin/env bash
set -Eeuo pipefail

echo "No provider-specific deployment is configured yet."
echo "Add the approved Azure/GCP/Kubernetes deployment command to this file."
echo "The reusable deployment workflow calls this hook only when DEPLOY_APP=true."
