# Action supply-chain hardening

The starter uses readable version tags so the first run is easy to understand and
Dependabot can report updates. Before treating this as a production baseline:

1. Pin every third-party action to a full commit SHA.
2. Keep the human-readable release in a trailing comment.
3. Review Dependabot pull requests instead of allowing automatic broad upgrades.
4. Restrict which actions the organisation allows in **Settings → Actions → General**.
5. Keep `permissions` at the workflow/job level minimal.

The highest-value actions to pin first are the scanner and deployment actions:

```yaml
# Example shape; replace the placeholder with the reviewed commit SHA.
uses: aquasecurity/trivy-action@<full-commit-sha> # v0.36.0
```

Do not copy a SHA from an untrusted fork. Resolve it from the vendor's official
release/tag and record the review in the pull request.
