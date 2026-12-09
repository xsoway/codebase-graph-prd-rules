# Changelog

All notable changes to `codebase-graph-prd-rules` are documented in this file.

## [1.1.0] - 2026-12-08

### Added
- **Automated Output Quality Gate (`verify_rules_doc.py` / `verify-rules-doc`)**:
  - Bundled standalone stdlib validator in both skills (`scripts/verify_rules_doc.py`) and registered as a package CLI entrypoint (`verify-rules-doc`).
  - Mechanically verifies `path/to/file.ext:line` existence & line bounds against `--repo`, required sections (`business` / `module`), Mermaid syntax, anti-placeholder/omission markers, `BR-*` ↔ `TC-*` bidirectional rule-to-test coverage (`--strict-coverage`), and credential/local-path leakage.
- **6-Category Hidden-Rules Audit Checklist (`references/hidden-rules-checklist.md`)**:
  - Explicit checklists for AOP/transactions/locks, DB/ORM implicit constraints & dynamic SQL, config fallback defaults, MQ/cron/eventual consistency, downstream fallbacks, sorting null/tie-breaker pitfalls, and conflict/dead-code tagging (`⚠️ 实现冲突` / `⚠️ 注释与实现不符` / `⚠️ 疑似死代码`).
- **Incremental Diff Mode & Cross-Skill Handoff Contract**:
  - Supports `git diff` impact-radius refreshes producing a structured Rules Changelog and targeted regression test list.
  - Standardizes `<MOD>` module codes, `BR-<MOD>-NNN` / `TC-<MOD>-NNN` IDs, and `graphify-out/graph.json` reuse between `business-rules` and `module-rules`.
- **Large-Project Sharding & Ledger Schema**:
  - Auto-sharding strategy for whole-project scans (`≤8` modules single file, `>8` modules `README.md + modules/<mod>.md`) and standardized CSV/JSON rule ledger schema.
- **Multi-Language Symbol Mapping & Graphify Fallback**:
  - Added Java/Spring, Go, TypeScript/Node, and Python symbol maps plus an explicit static-symbol fallback when Graphify is unavailable.
- **Mini End-to-End Fixture & GitHub Actions CI**:
  - Added `fixtures/mini-lead-dispatch/` with verified golden doc `docs/expected-module-rules.md` and `make test-fixture`.
  - Added `.github/workflows/ci.yml` running `make check` and `make test-fixture` on Python 3.9 and 3.12.
- **Expanded Eval Suite (3 → 5 cases per skill)**:
  - Added `edge-hidden-rules-and-conflicts.yaml` and `incremental-diff-update.yaml` to both skills.

### Changed
- Upgraded `examples/project-rules-example.md` and `examples/module-rules-example.md` from 3-line skeletons to full-granularity golden examples.
- Refactored both `prompts/*.md` into structured 5-Phase Execution SOPs and streamlined `SKILL.md` to eliminate duplication.
- Unified sensitive-content & local-path regexes in both `verify_skill_package.py` scripts with `scripts/check_secrets.py`, and added `SKILL.md` link validation and `evals/eval.yaml` case existence checks.

## [1.0.0] - 2026-09-24
- Initial release with `codebase-graph-business-rules` and `codebase-graph-module-rules`, 3-case eval contracts, package validator, and bilingual docs/landing page.
