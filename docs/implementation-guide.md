# Implementation guide — one step at a time

Use this sequence. Do not enable all branch rules before the first workflow run;
GitHub cannot require a check that has never existed.

## Step 1: create the GitHub repository

Create an empty repository (do not add a second README or `.gitignore`). Extract the
starter archive into a local folder and run:

```bash
cd devsecops-control-center
git init
git branch -M main
git add .
git commit -m "chore: bootstrap DevSecOps control center"
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```

Replace `OWNER/REPOSITORY` with the real repository. Replace `@OWNER_OR_TEAM` in
`CODEOWNERS` and `.github/CODEOWNERS` before enabling code-owner review.

**Expected result:** the repository contains the `cmd`, `site`, `scripts`, `docs`, and
`.github/workflows` directories, and the Actions tab shows `Main pipeline`.

## Step 2: enable GitHub Pages

Open **Settings → Pages** and set the publishing source to **GitHub Actions**. Do not
select a branch; the deployment workflow uploads the Pages artifact itself.

## Step 3: add repository variables

Start with this safe bootstrap configuration:

```text
ENABLE_SONAR=false
ENABLE_SNYK=false
ENABLE_TRIVY=true
DEPLOY_APP=false
PUBLISH_IMAGE=false
DAST_TARGET_URL=
DAST_FAIL_ON_ALERTS=false
SECURITY_FAIL_ON=high
```

Add `SONAR_PROJECT_KEY`, `SONAR_ORGANIZATION`, and `SONAR_HOST_URL` only when Sonar is
ready. `SONAR_HOST_URL` is normally empty for SonarCloud and is the base URL for a
self-hosted SonarQube server.

## Step 4: run the first pipeline

The push to `main` runs build, tests, security, DAST, and deploy. At this stage:

- Trivy runs;
- Sonar and Snyk are intentionally skipped until their tokens are configured;
- DAST scans the local reference container;
- the dashboard is deployed to Pages;
- the complete evidence ZIP appears under the workflow run's **Artifacts** section.

Open the run summary and verify all of these links before changing branch protection.

## Step 5: enable SonarQube and Snyk

Add the following Actions secrets, then flip the matching variables to `true`:

```text
SONAR_TOKEN=<token>
SNYK_TOKEN=<token>
```

Push a small test commit and confirm that the security report contains one HTML page
for each enabled tool. A missing token should fail the security check loudly; do not
silence that error by setting `continue-on-error` around the configuration check.

## Step 6: configure the real DAST target

Keep `DAST_TARGET_URL` empty while validating the reference container. When the real
application is deployed to a non-production environment, set it to an explicit HTTPS
URL, for example:

```text
DAST_TARGET_URL=https://staging.example.com
```

Only scan systems that your team owns and has authorised for automated testing.

## Step 7: configure deployment

The scaffold does not guess whether the target is Azure, GCP, Kubernetes, or another
platform. Add the provider-specific command to `scripts/deploy.sh`, store its
credentials as environment or repository secrets, then set `DEPLOY_APP=true`.

If you want a container published first, set `PUBLISH_IMAGE=true`; the workflow uses
the GitHub Container Registry image
`ghcr.io/OWNER/devsecops-reference:<commit-sha>`.

## Step 8: enable branch protection

Run the pipeline once and copy the exact check names from a pull request. Then either
use the GitHub UI or run:

```bash
export GH_REPO=OWNER/REPOSITORY
./scripts/configure-branch-protection.sh
```

Start with one independent approving review and required build/test/security/DAST
checks. Increase the review count to two when the second maintainer is available.

The author of a pull request cannot satisfy the independent review requirement with
their own approval. If you are testing alone, temporarily use a second collaborator
account or set the review count to zero until the workflow checks are verified.

## Step 9: verify the full lifecycle

Create a branch and open a PR. Confirm:

1. unit tests run on the PR;
2. a failing test blocks merge;
3. a High/Critical JSON finding fails the security gate but still uploads evidence;
4. the merge to `main` runs the tests again;
5. the Pages dashboard and ZIP artifact point to the same run;
6. the deployment hook runs only when `DEPLOY_APP=true`.

At this point the six workflow contracts are actually enforced rather than merely
present in the repository.
