#!/usr/bin/env python3
"""Validate generated business-rule Markdown documents against quality & traceability gates.

Checks performed (stdlib only, Python 3.9+):
1. Source reference authenticity: verifies `path/to/file.ext:line` or `:start-end`
   exists in `--repo` and line numbers are within the file's actual line count.
2. Required section headings for `business` or `module` mode.
3. Mermaid code fence balance and basic diagram header validity.
4. Anti-placeholder / anti-omission scan (flags TODO, TBD, FIXME, 略, 同上, etc.).
5. Rule-ID to Test-Case bidirectional traceability coverage (`BR-...`).
6. Sensitive data & absolute local path leakage scan.
7. Markdown fence closure and trailing whitespace hygiene.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# Match relative source references like `src/main/Foo.java:120` or `app/service.py:12-45`
SOURCE_REF_RE = re.compile(
    r"(?<![A-Za-z0-9_./:-])"
    r"([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+\.[A-Za-z0-9]{1,8})"
    r":(\d+)(?:-(\d+))?"
)

# Match rule IDs like BR-ORD-001, BR-001, MR-LEAD-002
RULE_ID_RE = re.compile(r"\b((?:BR|MR)(?:-[A-Z0-9]+)?-\d{2,4})\b")

# Forbidden laziness / placeholder markers outside code blocks
PLACEHOLDER_RE = re.compile(
    r"(?:"
    r"\b(?:TODO|TBD|FIXME|XXX)\b"
    r"|其余省略|此处略|以下略|同上|待补充|略去不表"
    r")"
)

# Sensitive content / absolute local path pattern (aligned with repo red-lines)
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

MERMAID_HEADERS = (
    "flowchart",
    "graph",
    "sequenceDiagram",
    "stateDiagram",
    "stateDiagram-v2",
    "erDiagram",
    "classDiagram",
    "journey",
    "gantt",
    "pie",
    "mindmap",
    "timeline",
)

REQUIRED_SECTIONS: dict[str, list[tuple[str, tuple[str, ...]]]] = {
    "business": [
        ("范围与证据边界", ("范围", "证据边界")),
        ("系统/模块地图", ("系统地图", "模块地图", "模块目录")),
        ("业务规则", ("业务规则", "规则表")),
        ("测试范围与矩阵", ("测试范围", "测试矩阵", "测试用例")),
        ("待确认项", ("待确认", "信息缺口")),
        ("代码追溯/验证记录", ("代码追溯", "验证记录", "追溯")),
    ],
    "module": [
        ("范围与证据边界", ("范围", "证据边界")),
        ("模块定义与关系", ("模块定义", "模块边界", "关系图")),
        ("规则表", ("规则表", "业务规则", "资格过滤")),
        ("测试矩阵", ("测试矩阵", "测试用例", "测试范围")),
        ("待确认项", ("待确认", "信息缺口")),
        ("代码追溯/验证记录", ("代码追溯", "验证记录", "来源")),
    ],
}


def collect_markdown_files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    if target.is_dir():
        return sorted(p for p in target.rglob("*.md") if p.is_file())
    return []


def strip_code_blocks(lines: list[str]) -> list[tuple[int, str]]:
    """Return (lineno, line) pairs outside fenced code blocks."""
    out: list[tuple[int, str]] = []
    in_fence = False
    for idx, line in enumerate(lines, 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append((idx, line))
    return out


def check_fences_and_mermaid(path: Path, lines: list[str]) -> tuple[list[str], list[str], int]:
    errors: list[str] = []
    warnings: list[str] = []
    mermaid_count = 0
    in_fence = False
    in_mermaid = False
    mermaid_start = 0
    mermaid_body: list[str] = []

    for idx, line in enumerate(lines, 1):
        stripped = line.lstrip()
        if stripped.startswith("```"):
            if not in_fence:
                in_fence = True
                lang = stripped[3:].strip().lower()
                if lang == "mermaid":
                    in_mermaid = True
                    mermaid_start = idx
                    mermaid_body = []
                    mermaid_count += 1
            else:
                if in_mermaid:
                    non_empty = [
                        b.strip()
                        for b in mermaid_body
                        if b.strip() and not b.strip().startswith("%%")
                    ]
                    if not non_empty:
                        errors.append(f"{path.name}:{mermaid_start}: empty mermaid block")
                    else:
                        first_token = non_empty[0].split()[0]
                        if first_token not in MERMAID_HEADERS:
                            errors.append(
                                f"{path.name}:{mermaid_start}: invalid mermaid diagram header '{first_token}'"
                            )
                    in_mermaid = False
                in_fence = False
        elif in_mermaid:
            mermaid_body.append(line)

    if in_fence:
        errors.append(f"{path.name}: unclosed markdown code fence")
    if mermaid_count == 0:
        warnings.append(f"{path.name}: no mermaid diagram found")
    return errors, warnings, mermaid_count


def check_source_refs(
    path: Path, lines: list[str], repo_root: Path | None, line_cache: dict[Path, int]
) -> tuple[list[str], int, int]:
    errors: list[str] = []
    total_refs = 0
    verified_refs = 0
    for idx, line in strip_code_blocks(lines):
        for match in SOURCE_REF_RE.finditer(line):
            rel_path, start_s, end_s = match.group(1), match.group(2), match.group(3)
            # Ignore URLs like http://.../foo.html:80 or obvious example ellipsis
            if "://" in line[: match.start()][-10:] or "..." in rel_path:
                continue
            total_refs += 1
            start_ln = int(start_s)
            end_ln = int(end_s) if end_s else start_ln
            if start_ln < 1 or end_ln < start_ln:
                errors.append(f"{path.name}:{idx}: invalid line range '{match.group(0)}'")
                continue
            if repo_root is None:
                continue
            target_file = (repo_root / rel_path).resolve()
            try:
                target_file.relative_to(repo_root.resolve())
            except ValueError:
                errors.append(f"{path.name}:{idx}: source ref escapes repo root '{rel_path}'")
                continue
            if not target_file.is_file():
                errors.append(f"{path.name}:{idx}: referenced file not found '{rel_path}'")
                continue
            if target_file not in line_cache:
                line_cache[target_file] = len(
                    target_file.read_text(encoding="utf-8", errors="ignore").splitlines()
                )
            max_ln = line_cache[target_file]
            if end_ln > max_ln:
                errors.append(
                    f"{path.name}:{idx}: line {end_ln} exceeds {rel_path} length ({max_ln} lines)"
                )
                continue
            verified_refs += 1
    return errors, total_refs, verified_refs


def check_rule_test_coverage(all_text: str) -> tuple[set[str], set[str], set[str]]:
    """Split doc into test sections vs rule sections and compute rule-ID coverage."""
    defined_rules: set[str] = set()
    tested_rules: set[str] = set()
    in_test_section = False
    in_fence = False

    for line in all_text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if stripped.startswith("#"):
            heading = stripped.lstrip("#").strip()
            in_test_section = any(k in heading for k in ("测试", "Test", "用例"))
            continue
        ids = set(RULE_ID_RE.findall(line))
        if not ids:
            continue
        if in_test_section:
            tested_rules.update(ids)
        else:
            # Count rule IDs appearing in Markdown table rows as defined rules
            if "|" in line:
                defined_rules.update(ids)

    uncovered = defined_rules - tested_rules
    return defined_rules, tested_rules, uncovered


def validate_docs(
    doc_target: Path,
    repo_root: Path | None,
    mode: str,
    strict_coverage: bool = False,
) -> dict[str, Any]:
    files = collect_markdown_files(doc_target)
    if not files:
        return {
            "passed": False,
            "errors": [f"no markdown files found at: {doc_target}"],
            "warnings": [],
            "stats": {},
        }

    errors: list[str] = []
    warnings: list[str] = []
    all_headings: list[str] = []
    all_texts: list[str] = []
    line_cache: dict[Path, int] = {}
    total_refs = 0
    verified_refs = 0
    total_mermaid = 0

    for md_file in files:
        text = md_file.read_text(encoding="utf-8", errors="ignore")
        all_texts.append(text)
        lines = text.splitlines()

        # Headings
        for _, line in strip_code_blocks(lines):
            if line.lstrip().startswith("#"):
                all_headings.append(line.lstrip("#").strip())

        # Fences & Mermaid
        f_err, f_warn, m_cnt = check_fences_and_mermaid(md_file, lines)
        errors.extend(f_err)
        warnings.extend(f_warn)
        total_mermaid += m_cnt

        # Source references
        r_err, r_tot, r_ver = check_source_refs(md_file, lines, repo_root, line_cache)
        errors.extend(r_err)
        total_refs += r_tot
        verified_refs += r_ver

        # Placeholders, secrets, trailing whitespace
        for idx, line in strip_code_blocks(lines):
            if PLACEHOLDER_RE.search(line):
                errors.append(
                    f"{md_file.name}:{idx}: forbidden placeholder/omission detected: {line.strip()[:80]}"
                )
        for idx, line in enumerate(lines, 1):
            if SECRET_RE.search(line):
                errors.append(
                    f"{md_file.name}:{idx}: sensitive content or absolute local path detected"
                )
            if line.endswith(" ") and not line.endswith("  "):
                warnings.append(f"{md_file.name}:{idx}: trailing single space")

    # Required sections check across combined headings
    heading_blob = "\n".join(all_headings)
    for label, keywords in REQUIRED_SECTIONS[mode]:
        if not any(kw in heading_blob for kw in keywords):
            errors.append(f"missing required section for mode '{mode}': {label}")

    if total_refs == 0:
        errors.append("no traceable source references (`path/to/file.ext:line`) found")

    # Rule-to-test traceability check
    combined = "\n".join(all_texts)
    defined_rules, tested_rules, uncovered_rules = check_rule_test_coverage(combined)
    coverage_pct = (
        round((len(defined_rules - uncovered_rules) / len(defined_rules)) * 100, 1)
        if defined_rules
        else 0.0
    )
    if not defined_rules:
        warnings.append("no structured rule IDs (e.g. BR-MOD-001) detected in rule tables")
    elif uncovered_rules:
        msg = (
            f"rule-to-test coverage is {coverage_pct}% ({len(defined_rules) - len(uncovered_rules)}"
            f"/{len(defined_rules)}); uncovered rules: {', '.join(sorted(uncovered_rules))}"
        )
        if strict_coverage:
            errors.append(msg)
        else:
            warnings.append(msg)

    return {
        "passed": len(errors) == 0,
        "mode": mode,
        "files_checked": [str(f) for f in files],
        "errors": errors,
        "warnings": warnings,
        "stats": {
            "files": len(files),
            "source_refs_total": total_refs,
            "source_refs_verified": verified_refs,
            "mermaid_diagrams": total_mermaid,
            "defined_rules": len(defined_rules),
            "tested_rules": len(defined_rules - uncovered_rules),
            "rule_test_coverage_pct": coverage_pct,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify generated business-rule Markdown docs against quality gates."
    )
    parser.add_argument("--doc", required=True, help="Path to generated Markdown file or directory")
    parser.add_argument(
        "--repo",
        default=None,
        help="Target project root directory to verify `file:line` source references",
    )
    parser.add_argument(
        "--mode",
        choices=("business", "module"),
        default="module",
        help="Document contract mode (business = whole-project, module = single-module)",
    )
    parser.add_argument(
        "--strict-coverage",
        action="store_true",
        help="Fail with non-zero exit code if any defined rule ID lacks a test matrix reference",
    )
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    doc_path = Path(args.doc).resolve()
    repo_path = Path(args.repo).resolve() if args.repo else None
    result = validate_docs(doc_path, repo_path, args.mode, args.strict_coverage)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        stats = result["stats"]
        if result["passed"]:
            print(
                f"OK: rules doc passed ({args.mode} mode) | "
                f"refs={stats.get('source_refs_verified', 0)}/{stats.get('source_refs_total', 0)} | "
                f"mermaid={stats.get('mermaid_diagrams', 0)} | "
                f"rule-test coverage={stats.get('rule_test_coverage_pct', 0)}% "
                f"({stats.get('tested_rules', 0)}/{stats.get('defined_rules', 0)})"
            )
        else:
            print(f"FAIL: rules doc failed ({len(result['errors'])} error(s))", file=sys.stderr)
            for err in result["errors"]:
                print(f"  [ERROR] {err}", file=sys.stderr)
        for warn in result["warnings"]:
            print(f"  [WARN]  {warn}")

    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
