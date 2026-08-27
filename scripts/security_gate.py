#!/usr/bin/env python3
"""Fail a CI job when raw evidence contains a configured severity or above."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Iterable

ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def normalise(value: Any) -> str:
    text = str(value or "").lower()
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
    if "critical" in text or text in {"crit", "4"}:
        return "critical"
    if "high" in text or text in {"error", "major", "3"}:
        return "high"
    if "medium" in text or "moderate" in text or text in {"warning", "2"}:
        return "medium"
    return "low"


def sarif_findings(data: dict[str, Any]) -> Iterable[tuple[str, str]]:
    for run in data.get("runs", []):
        rules = {item.get("id"): item for item in run.get("tool", {}).get("driver", {}).get("rules", [])}
        for result in run.get("results", []):
            rule = rules.get(result.get("ruleId"), {})
            props = {**rule.get("properties", {}), **result.get("properties", {})}
            level = result.get("level") or props.get("severity") or props.get("security-severity")
            yield normalise(level), str(result.get("ruleId") or "finding")


def json_findings(value: Any) -> Iterable[tuple[str, str]]:
    if isinstance(value, list):
        for item in value:
            yield from json_findings(item)
        return
    if not isinstance(value, dict):
        return
    lower = {str(key).lower(): item for key, item in value.items()}
    label = (lower.get("id") or lower.get("ruleid") or lower.get("vulnerabilityid") or
             lower.get("misconfid") or lower.get("secretid") or lower.get("title") or
             lower.get("name") or lower.get("alert") or "finding")
    raw_level = lower.get("severity") or lower.get("level") or lower.get("riskcode") or lower.get("riskdesc") or lower.get("risk")
    if raw_level and any(key in lower for key in ("id", "ruleid", "vulnerabilityid", "misconfid", "secretid", "title", "name", "alert", "packagename", "pkgname", "component")):
        yield normalise(raw_level), str(label)
        return
    for child in value.values():
        if isinstance(child, (dict, list)):
            yield from json_findings(child)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reports", type=Path, default=Path("reports"))
    parser.add_argument("--fail-on", choices=list(ORDER), default="high")
    args = parser.parse_args()
    threshold = ORDER[args.fail_on]
    violations: list[tuple[str, str, str]] = []
    for path in sorted(args.reports.rglob("*")) if args.reports.exists() else []:
        if not path.is_file() or path.suffix.lower() != ".json":
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        findings = sarif_findings(data) if "runs" in data else json_findings(data)
        for level, label in findings:
            if ORDER.get(level, 1) >= threshold:
                violations.append((level, path.name, label))
    if violations:
        print(f"Security gate failed: {len(violations)} finding(s) at {args.fail_on} or above.")
        for level, file_name, label in violations[:50]:
            print(f"- {level.upper():8} {file_name}: {label}")
        return 1
    print(f"Security gate passed: no {args.fail_on} or higher findings were parsed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
