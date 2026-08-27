#!/usr/bin/env bash
set -Eeuo pipefail

: "${GH_REPO:?Set GH_REPO to OWNER/REPOSITORY before running this script}"

required_checks=(
  "Build / build"
  "Tests / unit-tests"
  "Security / security-gate"
  "DAST / zap-baseline"
)

contexts_json=$(printf '%s\n' "${required_checks[@]}" | python3 -c 'import json,sys; print(json.dumps([line.rstrip("\n") for line in sys.stdin]))')

payload=$(python3 - "$contexts_json" <<'PY'
import json
import sys

contexts = json.loads(sys.argv[1])
print(json.dumps({
    "required_status_checks": {"strict": True, "contexts": contexts},
    "enforce_admins": False,
    "required_pull_request_reviews": {
        "dismiss_stale_reviews": True,
        "require_code_owner_reviews": False,
        "required_approving_review_count": 1,
    },
    "restrictions": None,
    "required_linear_history": True,
    "allow_force_pushes": False,
    "allow_deletions": False,
}))
PY
)

gh api --method PUT "repos/${GH_REPO}/branches/main/protection" \
  -H 'Accept: application/vnd.github+json' \
  -H 'X-GitHub-Api-Version: 2022-11-28' \
  --input <(printf '%s' "$payload")

echo "Branch protection applied to ${GH_REPO}:main"
