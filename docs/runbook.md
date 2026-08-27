# Operator runbook

## Pull request

1. Open a pull request into `main`.
2. Wait for build, tests, security, and DAST checks.
3. Open the Pages preview/run link in the workflow summary.
4. Download the `security-reports-<run-id>` artifact when raw evidence is needed.
5. Fix High/Critical findings before requesting approval.

## Main branch

1. Merge only after the required review and checks are green.
2. The main workflow publishes the image (when enabled), packages evidence, and
   deploys the dashboard to Pages.
3. The workflow summary contains the Pages URL and the artifact URL.

## Failure triage

- **Missing secret:** set the matching repository secret, then re-run the failed job.
- **Scanner finding:** open the generated HTML report first; do not delete the raw
  artifact before documenting the disposition.
- **ZAP target unavailable:** verify `DAST_TARGET_URL` and the service health endpoint.
- **Pages failure:** check that Pages is configured for GitHub Actions and that the
  deploy job has `pages: write` and `id-token: write` permissions.
