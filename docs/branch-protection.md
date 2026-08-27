# Branch protection and merge contract

## First run requirement

Run `main.yml` once before configuring required checks. GitHub only offers check names
that have already appeared in the repository. The intended checks are:

- `Build / build`
- `Tests / unit-tests`
- `Security / security-gate`
- `DAST / zap-baseline`

The exact displayed name can include the workflow name, so copy the names from the
pull-request checks UI rather than guessing them.

## Recommended initial rules for `main`

1. Require a pull request before merging.
2. Require **one approving review** while the project is being bootstrapped. Change
   this to two when a second maintainer is available.
3. Dismiss stale approvals when new commits are pushed.
4. Require the four checks above to pass.
5. Require branches to be up to date before merging.
6. Block force pushes and branch deletion.
7. Allow administrators to bypass only during the initial recovery/bootstrap window.
8. Turn on **Require review from Code Owners** only after replacing the placeholder in
   both `CODEOWNERS` files with a real user or team.

### Important: a self-review is not a review

GitHub does not count the pull-request author's own approval as an independent review.
If you are the only collaborator, a rule requiring one reviewer will intentionally block
your PR. Use a second maintainer account or temporarily set the required review count
to zero while validating the workflows, then restore the rule.

## API helper

After the first successful run, export the repository name and run the helper with a
token that can administer repository settings:

```bash
export GH_REPO="OWNER/REPOSITORY"
./scripts/configure-branch-protection.sh
```

The script is deliberately not run automatically: changing branch protection is a
repository-level mutation and must be reviewed by an owner.
