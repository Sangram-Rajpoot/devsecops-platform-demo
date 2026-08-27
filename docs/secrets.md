# Repository variables and secrets

Configure these under **Settings → Secrets and variables → Actions**.

## Variables

| Name | Example | Purpose |
|---|---|---|
| `ENABLE_SONAR` | `false` | Set to `true` after Sonar is configured |
| `ENABLE_SNYK` | `false` | Set to `true` after Snyk is configured |
| `ENABLE_TRIVY` | `true` | Filesystem/IaC scan toggle |
| `DAST_TARGET_URL` | *(empty)* | Optional deployed URL; empty uses the local container |
| `DEPLOY_APP` | `false` | Enables the provider-specific `scripts/deploy.sh` hook |
| `PAGES_BRANCH` | `main` | Branch allowed to publish the Pages dashboard |

## Secrets

| Name | Required when | Purpose |
|---|---|---|
| `SONAR_TOKEN` | `ENABLE_SONAR=true` | SonarQube/SonarCloud token |
| `SONAR_HOST_URL` | self-hosted SonarQube | SonarQube server URL; omit for SonarCloud |
| `SNYK_TOKEN` | `ENABLE_SNYK=true` | Snyk CLI authentication token |
| Provider credentials | `DEPLOY_APP=true` | Added only for the selected Azure/GCP/Kubernetes target |

Never put these values in `go.mod`, `site/data`, a report file, or a workflow input.

## Permissions

The main workflow requests the minimum permissions needed by its jobs:

- `contents: read`
- `security-events: write` for SARIF uploads
- `packages: write` only when publishing to GHCR
- `pages: write` and `id-token: write` for the Pages deployment job

If the repository is in an organisation that restricts Actions, an administrator may
also need to allow the referenced actions and enable Pages with **GitHub Actions** as
the publishing source.
