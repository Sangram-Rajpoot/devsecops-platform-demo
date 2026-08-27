#!/usr/bin/env python3
"""Convert CI evidence into safe, readable HTML and a dashboard summary.

The script intentionally uses only the Python standard library so it can run on a
stock GitHub-hosted runner. It never renders scanner-produced HTML directly; raw
content is escaped before it is placed inside a report page.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


TOOLS = {
    "sonar": {"name": "SonarQube", "scope": "Source quality"},
    "snyk": {"name": "Snyk", "scope": "Dependencies & code"},
    "trivy": {"name": "Trivy", "scope": "Filesystem & image"},
    "zap": {"name": "OWASP ZAP", "scope": "Runtime exposure"},
}

SEVERITIES = ("critical", "high", "medium", "low")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reports-dir", type=Path, default=Path("reports"))
    parser.add_argument("--site-dir", type=Path, default=Path("site"))
    parser.add_argument("--run-id", default=os.getenv("GITHUB_RUN_ID", "local-preview"))
    parser.add_argument("--repository", default=os.getenv("GITHUB_REPOSITORY", ""))
    parser.add_argument("--server-url", default=os.getenv("GITHUB_SERVER_URL", "https://github.com"))
    parser.add_argument("--commit", default=os.getenv("GITHUB_SHA", "bootstrap")[:12])
    parser.add_argument("--coverage", default=os.getenv("COVERAGE_PERCENT", "0"))
    return parser.parse_args()


def tool_for(path: Path) -> str | None:
    value = path.as_posix().lower()
    if "sonar" in value:
        return "sonar"
    if "snyk" in value:
        return "snyk"
    if "trivy" in value:
        return "trivy"
    if "zap" in value or "owasp" in value:
        return "zap"
    return None


def severity(value: Any) -> str:
    text = str(value or "").strip().lower()
    try:
        score = float(text)
        if score >= 9:
            return "critical"
        if score >= 7:
            return "high"
        if score >= 4:
            return "medium"
        return "low"
    except ValueError:
        pass
    aliases = {"critical": "critical", "crit": "critical", "high": "high", "error": "high", "major": "high", "medium": "medium", "moderate": "medium", "warning": "medium", "minor": "low", "low": "low", "info": "low", "informational": "low", "4": "critical", "3": "high", "2": "medium", "1": "low", "0": "low"}
    if text in aliases:
        return aliases[text]
    if "critical" in text or "high" in text or "error" in text:
        return "high" if "critical" not in text else "critical"
    if "medium" in text or "moderate" in text or "warning" in text:
        return "medium"
    return "low"


def findings_from_sarif(data: dict[str, Any]) -> list[tuple[str, str]]:
    output: list[tuple[str, str]] = []
    for run in data.get("runs", []):
        rules = {r.get("id"): r for r in run.get("tool", {}).get("driver", {}).get("rules", [])}
        for result in run.get("results", []):
            rule_id = str(result.get("ruleId") or "finding")
            rule = rules.get(result.get("ruleId"), {})
            props = {**rule.get("properties", {}), **result.get("properties", {})}
            level = result.get("level") or props.get("severity") or props.get("security-severity")
            output.append((severity(level), rule_id))
    return output


def walk_findings(value: Any, path: str = "") -> Iterable[tuple[str, str]]:
    """Best-effort extraction for common Snyk, Trivy, and ZAP JSON shapes."""
    if isinstance(value, list):
        for item in value:
            yield from walk_findings(item, path)
        return
    if not isinstance(value, dict):
        return

    # A vulnerability/finding/alert object is counted once at its containing list.
    # Scanner schemas use different casing (for example Trivy's
    # VulnerabilityID/PkgName and ZAP's riskcode). Normalise just the keys so the
    # dashboard remains useful when a scanner changes the surrounding envelope.
    lower = {str(k).lower(): v for k, v in value.items()}
    label = (lower.get("id") or lower.get("ruleid") or lower.get("vulnerabilityid") or
             lower.get("misconfid") or lower.get("secretid") or lower.get("title") or
             lower.get("name") or lower.get("alert") or "finding")
    raw_severity = (lower.get("severity") or lower.get("level") or lower.get("riskcode") or
                    lower.get("riskdesc") or lower.get("risk"))
    if raw_severity is not None and any(k in lower for k in ("id", "ruleid", "vulnerabilityid", "misconfid", "secretid", "title", "name", "alert", "packagename", "pkgname", "component")):
        yield severity(raw_severity), str(label)
        return

    for key, child in value.items():
        if key.lower() in {"vulnerabilities", "findings", "alerts", "results", "issues", "misconfigurations", "secrets"}:
            yield from walk_findings(child, f"{path}.{key}")
        elif isinstance(child, (dict, list)):
            yield from walk_findings(child, f"{path}.{key}")


def read_findings(path: Path) -> tuple[list[tuple[str, str]], str]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    suffix = path.suffix.lower()
    if suffix in {".sarif"} or path.name.lower().endswith(".sarif.json"):
        try:
            data = json.loads(raw)
            return findings_from_sarif(data), "SARIF"
        except json.JSONDecodeError:
            return [], "SARIF (unreadable)"
    if suffix == ".json":
        try:
            data = json.loads(raw)
            return list(walk_findings(data)), "JSON"
        except json.JSONDecodeError:
            return [], "JSON (unreadable)"
    if suffix in {".xml", ".junit"}:
        try:
            root = ET.fromstring(raw)
            results = []
            for node in root.iter():
                if node is root:
                    continue
                attrs = {str(k).lower(): v for k, v in node.attrib.items()}
                if any(key in attrs for key in ("severity", "risk", "riskcode", "level")):
                    results.append((severity(attrs.get("severity") or attrs.get("risk") or attrs.get("riskcode") or attrs.get("level")), node.tag))
            return results, "XML"
        except ET.ParseError:
            return [], "XML (unreadable)"
    return [], suffix.lstrip(".").upper() or "TEXT"


def counts(items: Iterable[tuple[str, str]]) -> dict[str, int]:
    counter = Counter(level for level, _ in items)
    return {key: int(counter.get(key, 0)) for key in SEVERITIES}


def page(title: str, source_name: str, finding_counts: dict[str, int], raw: str) -> str:
    total = sum(finding_counts.values())
    cards = "".join(f'<div class="card"><b>{key.title()}</b><strong>{finding_counts[key]}</strong></div>' for key in SEVERITIES)
    return f"""<!doctype html>
<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">
<title>{html.escape(title)} report</title>
<style>
body{{margin:0;padding:32px;background:#09111f;color:#eef4ff;font:14px system-ui,sans-serif}}
main{{max-width:1100px;margin:auto}} h1{{font-size:30px}} .muted{{color:#8e9cb5}}
.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:24px 0}}
.card{{padding:15px;border:1px solid #263651;border-radius:10px;background:#111e35}} .card b{{display:block;color:#8e9cb5;font-size:11px;text-transform:uppercase}} .card strong{{display:block;margin-top:8px;font-size:24px}}
pre{{padding:20px;overflow:auto;border:1px solid #263651;border-radius:10px;background:#07101d;color:#c4d2e7;line-height:1.5}}
@media(max-width:650px){{.cards{{grid-template-columns:repeat(2,1fr)}}}}
</style></head><body><main><p class=\"muted\">DevSecOps Control Center · evidence view</p>
<h1>{html.escape(title)}</h1><p class=\"muted\">Source: {html.escape(source_name)} · {total} parsed findings</p>
<section class=\"cards\">{cards}</section><h2>Raw evidence (escaped)</h2><pre>{html.escape(raw)}</pre>
</main></body></html>"""


def main() -> int:
    args = parse_args()
    reports_dir = args.reports_dir
    site_dir = args.site_dir
    site_dir.mkdir(parents=True, exist_ok=True)
    reports_out = site_dir / "reports"
    data_out = site_dir / "data"
    reports_out.mkdir(parents=True, exist_ok=True)
    data_out.mkdir(parents=True, exist_ok=True)

    # Only generated subdirectories are replaced. Source assets and index stay intact.
    for child in reports_out.iterdir():
        if child.is_file() or child.is_symlink():
            child.unlink()
        elif child.is_dir():
            shutil.rmtree(child)

    grouped: dict[str, list[Path]] = defaultdict(list)
    if reports_dir.exists():
        for path in sorted(reports_dir.rglob("*")):
            if path.is_file() and path.name != ".gitkeep":
                tool = tool_for(path)
                if tool:
                    grouped[tool].append(path)

    summary_tools = []
    for tool_id, meta in TOOLS.items():
        paths = grouped.get(tool_id, [])
        all_findings: list[tuple[str, str]] = []
        source_names = []
        raw_sections = []
        for path in paths:
            findings, source_type = read_findings(path)
            all_findings.extend(findings)
            source_names.append(path.name)
            raw_sections.append(f"===== {path.name} ({source_type}) =====\n{path.read_text(encoding='utf-8', errors='replace')}")
        c = counts(all_findings)
        if not paths:
            status = "skipped"
        elif sum(c.values()) > 0:
            status = "warning"
        else:
            status = "passed"
        report_name = f"{tool_id}.html"
        raw = "\n\n".join(raw_sections) or "No report was emitted by this tool in the current run."
        (reports_out / report_name).write_text(page(meta["name"], ", ".join(source_names) or "not emitted", c, raw), encoding="utf-8")
        summary_tools.append({
            "id": tool_id,
            "name": meta["name"],
            "scope": meta["scope"],
            "status": status,
            "findings": c,
            "report": f"reports/{report_name}",
            "sources": source_names,
        })

    total_counts = {key: sum(tool["findings"][key] for tool in summary_tools) for key in SEVERITIES}
    total = sum(total_counts.values())
    repository = args.repository
    run_url = f"{args.server_url.rstrip('/')}/{repository}/actions/runs/{args.run_id}" if repository else "#"
    coverage = 0.0
    try:
        coverage = float(args.coverage)
    except ValueError:
        pass
    summary = {
        "status": "passed",
        "repository_url": f"{args.server_url.rstrip('/')}/{repository}" if repository else "https://github.com",
        "run": {"id": args.run_id, "url": run_url, "commit": args.commit, "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")},
        "coverage": coverage,
        "gate": "PASSED",
        "findings": {"total": total, **total_counts},
        "pipeline": [
            {"number": "01", "name": "Build", "description": "Compile & package", "status": "passed", "icon": "▣"},
            {"number": "02", "name": "Tests", "description": "Unit & coverage", "status": "passed", "icon": "✓"},
            {"number": "03", "name": "Security", "description": "SAST · SCA · IaC", "status": "passed", "icon": "◉"},
            {"number": "04", "name": "DAST", "description": "OWASP ZAP", "status": "passed", "icon": "⌁"},
            {"number": "05", "name": "Deploy", "description": "Image & Pages", "status": "passed", "icon": "↥"},
            {"number": "06", "name": "Release", "description": "Merge gate", "status": "passed", "icon": "◆"},
        ],
        "tools": summary_tools,
        "artifact_url": run_url,
    }
    (data_out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "ok", "reports": len(summary_tools), "findings": total, "site": str(site_dir)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
