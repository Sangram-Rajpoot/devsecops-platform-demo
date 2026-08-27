# Architecture and data flow

```mermaid
flowchart TD
    PR[Pull request] --> MAIN[Main orchestrator]
    MAIN --> BUILD[Build reusable workflow]
    MAIN --> TEST[Test reusable workflow]
    MAIN --> SEC[Security reusable workflow]
    MAIN --> DAST[OWASP ZAP reusable workflow]
    BUILD --> ART[Actions artifacts]
    TEST --> ART
    SEC --> ART
    DAST --> ART
    ART --> REPORT[Report normaliser]
    REPORT --> PAGES[GitHub Pages dashboard]
    REPORT --> ZIP[ZIP evidence artifact]
    MAIN --> DEPLOY[Deployment reusable workflow]
```

## Why the pipeline is split this way

- **Build** produces a deterministic binary and, when enabled, a container image.
- **Tests** is a separate required check. A green compile must not be mistaken for
  passing tests.
- **Security** groups source, dependency, IaC, and image checks. Each tool writes a
  raw file; the job does not discard evidence when a finding is present.
- **DAST** runs only against a URL that is explicitly supplied or against the local
  reference container. It must never scan an arbitrary third-party URL.
- **Deploy** is the only job allowed to publish a release image and Pages site.
- **Main** is a thin orchestrator. Tool-specific logic stays reusable and can later
  be called by another application repository.

## Report lifecycle

1. A scanner writes JSON, SARIF, XML, Markdown, or HTML under `reports/incoming`.
2. The report builder parses common formats and creates a safe HTML view under
   `site/reports`.
3. `site/data/summary.json` contains counts and links only.
4. Raw files and generated HTML are zipped and uploaded as a run artifact.
5. Only the safe static site is sent to GitHub Pages.

## Gate versus evidence

Every scanner has two outputs:

- **Evidence:** uploaded even when the scan finds issues (`continue-on-error` is used
  around the scanner command where appropriate).
- **Gate:** a separate, explicit exit decision. This makes it possible to review a
  report without losing it because a command returned a non-zero exit code.

The initial scaffold keeps third-party integrations opt-in through repository
variables. Enable and verify each gate before making its check required in branch
protection.

## Public Pages and private artifacts

GitHub Pages is a presentation layer, not a secure evidence store. The dashboard
contains counts, severity, timestamps, and links. Full raw reports remain in Actions
artifacts. For a private repository, confirm the organisation's Pages plan and access
policy before publishing internal findings.
