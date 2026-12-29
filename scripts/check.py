#!/usr/bin/env python3
"""Repository gate for mt5-ai-performance.

Complements the inline data.json and secret-scan steps in
.github/workflows/ci.yml: verifies the required files, that every local asset
the page and README reference exists, that every tracked JSON file parses and
that data.json keeps its top-level contract. Run with `python scripts/check.py`.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "index.html",
    "data.json",
    "schema.sql",
    "assets/banner.png",
    "assets/screenshot-dashboard.png",
    "assets/social-preview.png",
    "docs/releases/TEMPLATE.md",
    "docs/releases/v1.0.0.md",
    "docs/releases/v1.1.0.md",
    "README.md",
    "CHANGELOG.md",
    "LICENSE",
]

DATA_JSON_KEYS = ["generated_at", "account", "stats_all", "equity_snapshots", "trades"]
SKIP_DIRS = {".git", "node_modules"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}

errors: list[str] = []


def fail(message: str) -> None:
    errors.append(message)


def tracked_files() -> list[Path]:
    return [
        path
        for path in sorted(ROOT.rglob("*"))
        if path.is_file() and not any(part in SKIP_DIRS for part in path.parts)
    ]


def check_required_files() -> None:
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            fail(f"missing required file: {rel}")


def check_html() -> None:
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    if len(html) < 50_000:
        fail(f"index.html is only {len(html)} chars — expected the full dashboard")
    if "data.json" not in html:
        fail("index.html does not reference data.json")
    for ref in re.findall(r'(?:href|src)="([^"]+)"', html):
        if ref.startswith(("http://", "https://", "mailto:", "data:", "#")):
            continue
        target = ref.split("#")[0].split("?")[0]
        if target and not (ROOT / target).exists():
            fail(f"index.html references a missing file: {target}")


def check_readme_assets() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for ref in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", readme):
        if ref.startswith(("http://", "https://", "data:")):
            continue
        target = ref.split("#")[0].split("?")[0]
        if target and not (ROOT / target).exists():
            fail(f"README.md references a missing image: {target}")


def check_json_files() -> None:
    for path in tracked_files():
        if path.suffix.lower() == ".json":
            try:
                json.loads(path.read_text(encoding="utf-8-sig"))
            except Exception as exc:  # noqa: BLE001 - report the parse error as-is
                fail(f"{path.relative_to(ROOT)} does not parse as JSON: {exc}")


def check_data_contract() -> None:
    data_path = ROOT / "data.json"
    if not data_path.is_file():
        return
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 - already reported by check_json_files
        return
    if not isinstance(data, dict):
        fail("data.json must be a JSON object")
        return
    for key in DATA_JSON_KEYS:
        if key not in data:
            fail(f"data.json is missing required key: {key}")


def check_schema() -> None:
    schema = ROOT / "schema.sql"
    if schema.is_file() and not schema.read_text(encoding="utf-8", errors="ignore").strip():
        fail("schema.sql is empty")


def main() -> int:
    check_required_files()
    check_html()
    check_readme_assets()
    check_json_files()
    check_data_contract()
    check_schema()

    if errors:
        print("Gate failed:", file=sys.stderr)
        for message in errors:
            print(f"  - {message}", file=sys.stderr)
        return 1
    print("Gate passed: required files, index.html and README references, JSON, data.json contract, schema.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
