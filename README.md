# DevSecOps Control Center

A reference implementation for a GitHub-first DevSecOps delivery flow.

The repository demonstrates one clear path from pull request to release:

1. GitHub is the source-of-truth for code and pull requests.
2. Reusable GitHub Actions workflows build and test the application.
3. SonarQube, Snyk, Trivy, and OWASP ZAP produce security evidence.
4. Machine-readable findings are normalised into readable HTML reports.
5. GitHub Actions artifacts retain the complete report bundle as a ZIP.
6. A static dashboard is deployed to GitHub Pages with links to each report and run.
7. Branch protection makes review and required checks part of the merge contract.

In GitHub terminology, the downloadable ZIP is an **Actions artifact** (not a
separate JFrog Artifactory repository). The dashboard links to the workflow run,
where an authenticated user can download that artifact. GitHub does not provide a
stable public, unauthenticated artifact URL; the Pages site is used for the readable
HTML view and the Actions run is used for the complete evidence bundle.

This repository is intentionally opinionated. It uses a tiny Go HTTP service as the
reference workload and a framework-free HTML/CSS/JavaScript dashboard. Replace the
sample service or the deployment script with your real application when the pipeline
contract is accepted.

## The six workflow contracts

| # | Workflow | Responsibility | Required result |
|---:|---|---|---|
| 1 | `reusable-build.yml` | Compile the service and publish a build artifact | `build-output` |
| 2 | `reusable-tests.yml` | Unit tests, race detector, coverage, and `go vet` | `unit-test-report` |
| 3 | `reusable-security.yml` | SonarQube, Snyk, Trivy filesystem/IaC, SARIF upload | `security-reports` |
| 4 | `reusable-dast.yml` | OWASP ZAP baseline scan against a local or deployed URL | `dast-reports` |
| 5 | `reusable-deploy.yml` | Optional image publish, report packaging, GitHub Pages deployment | `security-reports-<run>` + Pages URL |
| 6 | `main.yml` | Orchestrate the contracts for pull requests and `main` | all required checks |

The Pages publishing job lives in workflow 5 because it needs the reports produced by
workflows 2–4. That keeps the public dashboard and the private/full artifact bundle
consistent without creating a seventh pipeline.

## Important security boundary

Do not publish raw SARIF, dependency graphs, stack traces, or secrets to a public
GitHub Pages site. The included report builder publishes a summary and escaped HTML
views. The original JSON/XML/SARIF files stay in the private GitHub Actions artifact
bundle. If the repository is public, treat the Pages site as public too.

## Step 1 — create the repository and make the first green run

The current workspace is a clean scaffold, not a connected GitHub repository. Create
an empty repository first, then run:

```bash
git init
git add .
git commit -m "chore: bootstrap DevSecOps control center"
git branch -M main
git remote add origin https://github.com/<owner>/<repository>.git
git push -u origin main
```

Before enabling required status checks, configure the repository variables and secrets
listed in [`docs/secrets.md`](docs/secrets.md). Run the pipeline once so GitHub creates
the exact check names. Only then enable branch protection as described in
[`docs/branch-protection.md`](docs/branch-protection.md).

For the detailed, one-step-at-a-time setup, use
[`docs/implementation-guide.md`](docs/implementation-guide.md).

Before production use, follow [`docs/action-pinning.md`](docs/action-pinning.md) and
replace the readable action tags with reviewed immutable SHAs.

## Local dashboard preview

The dashboard is static. From the repository root run:

```bash
python3 -m http.server 8080 --directory site
```

Open <http://127.0.0.1:8080>. The sample data is replaced by
`scripts/build_report_site.py` during CI.

`site/data/summary.json` is a checked-in demo fixture so the page is readable before
the first workflow run; CI replaces it with the current run's summary.

## Local service preview (optional)

If Go is installed:

```bash
go test ./...
go run ./cmd/api
curl http://127.0.0.1:8080/healthz
```

## What is intentionally left as a configuration choice

The actual application hosting target is not specified in the notes. The deployment
workflow therefore publishes the container to GHCR when enabled and runs
`scripts/deploy.sh` only when `DEPLOY_APP=true`. Add the Azure, GCP, Kubernetes, or
other provider-specific commands there after the target and credentials are known.

## References

- GitHub reusable workflows: <https://docs.github.com/actions/how-tos/reuse-automations/reuse-workflows>
- GitHub Pages custom workflows: <https://docs.github.com/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages>
- SonarQube GitHub Actions: <https://docs.sonarsource.com/sonarqube-cloud/analyzing-source-code/ci-based-analysis/github-actions-for-sonarcloud>
- Snyk GitHub Actions: <https://docs.snyk.io/developer-tools/integrations/snyk-ci-cd-integrations/github-actions-for-snyk-setup-and-checking-for-vulnerabilities>
- Trivy Action: <https://github.com/aquasecurity/trivy-action>
- OWASP ZAP Baseline Action: <https://github.com/marketplace/actions/zap-baseline-scan>
