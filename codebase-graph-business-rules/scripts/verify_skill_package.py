#!/usr/bin/env python3
"""Validate this standalone skill's required package contract."""
from __future__ import annotations

import re
import sys
from pathlib import Path

REQUIRED = (
    "SKILL.md",
    "prompts/codebase-graph-business-rules.md",
    "agents/openai.yaml",
    "evals/eval.yaml",
    "evals/cases/basic-success.yaml",
    "evals/cases/edge-incomplete-input.yaml",
    "evals/cases/edge-scope-boundary.yaml",
    "evals/cases/edge-hidden-rules-and-conflicts.yaml",
    "evals/cases/incremental-diff-update.yaml",
    "references/graphify-and-evidence.md",
    "references/hidden-rules-checklist.md",
    "references/document-contract.md",
    "examples/project-rules-example.md",
    "scripts/verify_rules_doc.py",
)
NAME = "codebase-graph-business-rules"

SECRET_RE = re.compile(
    r"sk-proj-[a-zA-Z0-9_-]{12,}|sk-ant-[a-zA-Z0-9_-]{12,}|sk-[a-zA-Z0-9]{24,}|"
    r"ghp_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{8,}|AKIA[0-9A-Z]{16}|"
    r"authorization:\s*bearer\s+[A-Za-z0-9._-]{8,}|bearer\s+[A-Za-z0-9._-]{16,}|"
    r"api[ _-]?key\s*[:=]\s*[A-Za-z0-9._-]{8,}|"
    r"secret\s*[:=]\s*[A-Za-z0-9._-]{8,}|"
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|"
    r"/users/[a-zA-Z0-9_.-]+|/home/[a-zA-Z0-9_.-]+",
    re.IGNORECASE,
)

MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
EVAL_CASE_RE = re.compile(r"^\s*-\s+(evals/cases/[^\s]+\.yaml)\s*$", re.MULTILINE)


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) == 2 else ".").resolve()
    missing = [item for item in REQUIRED if not (root / item).is_file()]
    if missing:
        print("missing: " + ", ".join(missing), file=sys.stderr)
        return 1

    skill = (root / "SKILL.md").read_text(encoding="utf-8")
    meta = (root / "agents/openai.yaml").read_text(encoding="utf-8")
    if f"name: {NAME}" not in skill or f'key: "{NAME}"' not in meta:
        print("skill name and metadata key differ", file=sys.stderr)
        return 1

    # Verify relative Markdown links inside SKILL.md
    for link in MD_LINK_RE.findall(skill):
        if link.startswith(("http://", "https://", "#")):
            continue
        target = (root / link.split("#", 1)[0]).resolve()
        if not target.is_file():
            print(f"broken SKILL.md link: {link}", file=sys.stderr)
            return 1

    # Verify all cases referenced in evals/eval.yaml exist
    eval_cfg = (root / "evals/eval.yaml").read_text(encoding="utf-8")
    eval_cases = EVAL_CASE_RE.findall(eval_cfg)
    if len(eval_cases) < 5:
        print(f"expected >= 5 eval cases in evals/eval.yaml, found {len(eval_cases)}", file=sys.stderr)
        return 1
    for case_rel in eval_cases:
        if not (root / case_rel).is_file():
            print(f"missing eval case referenced in eval.yaml: {case_rel}", file=sys.stderr)
            return 1

    # Scan all text assets for secrets or absolute local paths
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix not in {".md", ".yaml", ".yml"}:
            continue
        text = p.read_text(encoding="utf-8")
        if SECRET_RE.search(text):
            print(f"sensitive content or local path found in {p.relative_to(root)}", file=sys.stderr)
            return 1

    print(
        f"skill package contract passed: {len(eval_cases)} eval cases, prompt, metadata, "
        "references, golden example, verify_rules_doc.py"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
