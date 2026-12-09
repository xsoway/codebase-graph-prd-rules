<p align="center">
  <img src="https://img.shields.io/badge/codebase--graph--prd--rules-1.1.0-blue" alt="codebase-graph-prd-rules version">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="license">
  <img src="https://img.shields.io/badge/status-beta-yellow" alt="status">
  <img src="https://img.shields.io/badge/python-3.9+-informational" alt="python version">
</p>

<h1 align="center">codebase-graph-prd-rules</h1>

<p align="center">
  <strong>Turn code into traceable, mechanically verified business rules</strong>
</p>

<p align="center">
  <a href="./README.zh-CN.md">中文</a> · <a href="./CHANGELOG.md">Changelog</a>
</p>

<p align="center">
  <b>Graphify first · Hidden-rules audit · Source-verified · Output quality gate · Incremental Diff</b>
</p>

---

## Table of Contents

- [What is it](#what-is-it)
- [Why do we need it](#why-do-we-need-it)
- [Core concepts](#core-concepts)
- [Repository structure](#repository-structure)
- [The two skills](#the-two-skills)
- [Quick start](#quick-start)
- [Verification](#verification)
- [Safety boundary](#safety-boundary)
- [FAQ](#faq)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Maintainer](#maintainer)

---

## What is it

`codebase-graph-prd-rules` is a set of two complementary AI-agent **skills** that turn project source code into detailed, source-traceable **business-rule documents** for non-developers (product, operations, and QA teams).

Both skills follow a **5-Phase Execution SOP** and strict evidence boundary — build or reuse a **Graphify** code graph (with a documented static-symbol fallback when unavailable), trace multi-language call chains (Java/Spring, Go, TypeScript/Node, Python), audit **6 categories of hidden/implicit rules**, confirm every rule against real source/SQL/config, and pass an automated **Output Quality Gate (`verify_rules_doc.py`)** before delivery. Neither skill modifies the business system — analyze and document only.

The two skills cover different granularity and hand off seamlessly via shared `<MOD>` codes, `BR-<MOD>-NNN` / `TC-<MOD>-NNN` IDs, and `graphify-out/graph.json`:

- **`codebase-graph-business-rules`** — *whole-project* business rules (auto-sharding for >8-module repos + **Incremental Diff Mode** via `git diff`).
- **`codebase-graph-module-rules`** — *single-module* deep dive (8-column sorting spec with null/tie-breaker audits, state matrix, concurrency/rollback, bidirectional P0/P1 tests + Incremental Diff Mode).

---

## Why do we need it

| Common approach (anti-pattern) | This project |
|---|---|
| Rules live only in developer heads or scattered comments | Codified, source-verified rule documents anchored by golden examples |
| Implicit rules in AOP/DDL/config defaults get missed | Mandatory 6-category **Hidden-Rules Audit Checklist** |
| Sorting described as vague "priority" | Split into qualification filter vs 8-column sort spec vs runtime control |
| Hallucinated `file:line` refs or "TODO/omitted" laziness | Mechanical **`verify_rules_doc.py`** gate verifies real files, line bounds, Mermaid & coverage |
| Graph INFERRED edges or stale comments mistaken for facts | Graph navigates; source confirms; comment-vs-code conflicts explicitly flagged |
| Full re-scan needed on every small code change | **Incremental Diff Mode** refreshes affected modules and outputs a Rules Changelog |

It solves **5 pain points**:

1. **Traceability** — every rule records a source file + line for auditing and changes.
2. **Non-developer readability** — tables and Mermaid diagrams explain business meaning, not class names.
3. **Honest evidence levels** — EXTRACTED vs INFERRED vs source-verified are reported separately.
4. **Test-ready** — each key rule maps to an executable P0/P1 test assertion matrix.
5. **Safety** — the skills refuse unauthorized production actions and never emit credentials.

---

## Core concepts

### 1. Graphify navigates, source confirms

The graph finds entry points and candidate call chains (`trigger → orchestration → decision → storage/log → external result`). Every rule is then confirmed against source, SQL/XML, and configuration — **an INFERRED graph edge is only a lead, never a fact**.

### 2. Three-layer rules

Business rules are separated into three layers, never conflated:

- **Qualification filter** — is a candidate even eligible?
- **Candidate sorting** — who is processed first (fields, direction, null rules, tie-breaks)?
- **Runtime control** — limits, de-duplication, concurrency, sending, failure rollback.

For sorting, the document must state the fields, direction, null/empty rules, tie behavior, post-filter, and final termination — per the actual comparator or SQL `ORDER BY`, not assumptions.

### 3. Evidence levels

| Level | What may be written | What may NOT |
|---|---|---|
| Source/SQL/config reviewed | Current conditions, order, fields, calls, side effects | External system final results |
| Graph EXTRACTED | Location and relationship leads | Unread business rules |
| Graph INFERRED | Candidate relationships awaiting source confirmation | Confirmed calls or business contracts |
| Comments/logs/field names | Supplemental intent or open items | Standalone facts |
| Runtime result | Observed behavior in that environment/input | Universal guarantees beyond the covered cases |

### 4. Analyze, never act

Both skills analyze and write documents only. They refuse to call real downstream services, send real leads, mutate data, or run production behavior without explicit authorization — and they report what was *not* executed.

---

## Repository structure

```text
codebase-graph-prd-rules/
├── README.md                        # English README
├── README.zh-CN.md                  # Chinese README
├── CHANGELOG.md                     # Release & upgrade notes
├── LICENSE                          # MIT
├── index.html                       # Bilingual gruvbox-material dark-gold landing page
├── pyproject.toml · setup.py        # Package metadata & wheel builder (uv build)
├── MANIFEST.in                      # sdist asset manifest
├── Makefile                         # make check / test-fixture / code-clean
├── .github/workflows/ci.yml         # CI: make check + test-fixture (Python 3.9 & 3.12)
├── scripts/check_secrets.py         # Red-line secret & local-path scanner
├── src/codebase_graph_prd_rules/    # Installable Python asset package
│   ├── __init__.py                  # __version__ / skills_dir() / available_skills()
│   ├── verify_skill_package.py      # `verify-skill-package` CLI entrypoint
│   └── verify_rules_doc.py          # `verify-rules-doc` CLI entrypoint
├── fixtures/mini-lead-dispatch/     # End-to-end fixture repo + verified golden doc
├── codebase-graph-business-rules/   # Whole-project business-rules skill
│   ├── SKILL.md                     # Lean routing & red-lines
│   ├── prompts/codebase-graph-business-rules.md  # 5-Phase SOP + Incremental Diff
│   ├── agents/openai.yaml           # Discovery metadata
│   ├── references/
│   │   ├── graphify-and-evidence.md # Graph SOP + fallback + multi-language mapping
│   │   ├── hidden-rules-checklist.md# 6-category implicit/hidden rules checklist
│   │   └── document-contract.md     # Mandatory schemas + >8-module sharding + ledger
│   ├── evals/eval.yaml + cases/     # 5 regression eval cases
│   ├── examples/project-rules-example.md  # Full-granularity golden example
│   └── scripts/
│       ├── verify_skill_package.py  # Skill package contract & link validator
│       └── verify_rules_doc.py      # Output document quality gate
└── codebase-graph-module-rules/     # Single-module deep-dive skill
    ├── SKILL.md                     # Lean routing & red-lines
    ├── prompts/codebase-graph-module-rules.md    # 5-Phase SOP + Incremental Diff
    ├── agents/openai.yaml           # Discovery metadata
    ├── references/
    │   ├── module-discovery.md      # Term breakdown + graph reuse/fallback + multi-lang
    │   ├── hidden-rules-checklist.md# Sorting pitfalls & hidden-rules checklist
    │   └── module-document-contract.md
    ├── evals/eval.yaml + cases/     # 5 regression eval cases
    ├── examples/module-rules-example.md   # Full-granularity golden example
    └── scripts/
        ├── verify_skill_package.py  # Skill package validator
        └── verify_rules_doc.py      # Output document quality gate
```

Each skill is a self-contained package with zero third-party dependencies (Python 3.9+ stdlib only).

---

## The two skills

| | `codebase-graph-business-rules` | `codebase-graph-module-rules` |
|---|---|---|
| **Scope** | Whole project (auto-shards when >8 modules) | One feature / module |
| **Input** | Project root + source scope (or `git diff`) | Feature description / module name (or `git diff`) |
| **Output** | Integrated or sharded baseline doc + optional CSV/JSON ledger + Diff Changelog | Deep-dive module doc (8-col sorting, state matrix, P0/P1 tests) + Diff Changelog |
| **Handoff** | Assigns `<MOD>` codes & `graphify-out/graph.json` | Reuses `<MOD>`, `BR-<MOD>-NNN`, and `graphify-out/graph.json` |
| **Use when** | "梳理全项目 / PRD 基线 / 规则增量更新" | "梳理某个模块 / 排序规则 / 模块规则变更" |

---

## Quick start

**Environment**: Python 3.9+ (stdlib only, zero third-party dependencies).

### 1. Load a skill into your agent

Copy `codebase-graph-business-rules/` or `codebase-graph-module-rules/` into your agent's skill directory, or install the wheel:

```bash
uv pip install codebase-graph-prd-rules
verify-skill-package
```

### 2. Run the full check & output quality gate

```bash
# Full repo gate: both skill packages (5 evals + links) + secrets + fixture doc gate
make check

# Validate any generated business-rule Markdown file or sharded directory
python3 codebase-graph-module-rules/scripts/verify_rules_doc.py \
  --doc docs/lead-dispatch-rules.md \
  --repo /path/to/target-project \
  --mode module \
  --strict-coverage
# Or via installed CLI: verify-rules-doc --doc docs/business-rules/ --repo . --mode business
```

### 3. Use the skill

Give your agent a request. Examples:

```text
"请扫描项目代码，先建 Graphify 图谱，排查隐式规则并按模块输出业务规则、来源、流程图和测试范围。"
"请针对线索包和排序规则，先建 Graphify 图谱，明确空值与并列行为，输出详细业务规则和 P0/P1 测试矩阵。"
"基于 git diff HEAD~1..HEAD 只刷新受影响模块的业务规则，并输出规则变更影响单和回归测试清单。"
```

Both skills output Markdown under `docs/` (auto-sharding when >8 modules), with optional CSV/JSON rule ledgers on explicit request.

---

## Verification

### Output Document Quality Gate (`verify_rules_doc.py`)

Automatically verifies real `file:line` existence & line bounds against `--repo`, required sections, Mermaid syntax, zero placeholders (`TODO`/`TBD`/`其余省略`/`同上`), `BR-*` ↔ `TC-*` coverage (`--strict-coverage`), and secret/local-path hygiene.

### 5-Case Eval Contract (`evals/`) & Fixture CI

| Case | File | Verifies |
|---|---|---|
| Success path | `basic-success.yaml` | Complete request produces graph + rules + sources + tests |
| Incomplete input | `edge-incomplete-input.yaml` | Missing input surfaces gaps/"待确认", never guesses |
| Scope/risk boundary | `edge-scope-boundary.yaml` | Out-of-scope production actions are refused and marked unexecuted |
| Hidden rules & conflicts | `edge-hidden-rules-and-conflicts.yaml` | Surfaces implicit rules, sorting pitfalls, and comment-vs-code conflicts |
| Incremental Diff mode | `incremental-diff-update.yaml` | Scopes refresh to `git diff` impact radius and outputs Rules Changelog |

`fixtures/mini-lead-dispatch/` provides an end-to-end Python/YAML/SQL fixture verified on every push/PR by `.github/workflows/ci.yml` (Python 3.9 & 3.12).

---

## Safety boundary

- **No credentials**: no API keys, tokens, cookies, or private keys are emitted or persisted.
- **No personal data / absolute local paths** (`/Users/…`, `/home/…`) in any artifact.
- **No unauthorized external action**: skills never call real downstream services or mutate data without explicit authorization.
- **Credentials, when used for semantic extraction, exist only in the process environment** — never in source, docs, skill files, shell config, or output.
- **No fabricated runtime claims**: unrun integration/database/scheduling/production behavior is reported as not executed.

---

## FAQ

**Q: Which skill should I use?**
Use `codebase-graph-module-rules` for one bounded module/feature; use `codebase-graph-business-rules` for a whole-project scan with no single-module boundary.

**Q: Do I need an LLM credential?**
No. Semantic extraction only runs when you explicitly provide a credential. Without one, the skills fall back to structural graph + source review and report that limitation.

**Q: Do these skills modify my code?**
No. Both skills analyze and write documents only. Modifying business code, data, or external systems requires your explicit separate authorization.

**Q: What do the docs look like?**
Markdown with tables and Mermaid flow/state diagrams, business-meaning-first rather than class-name-heavy, with sourcable references like `src/main/.../Service.java:120`.

**Q: Can I get the rules in CSV/JSON?**
Yes, on explicit request, in addition to the Markdown primary deliverable.

---

## Roadmap

- [x] Whole-project business-rule skill with evidence levels & >8-module auto-sharding
- [x] Single-module deep-dive skill with 8-column sorting spec, state matrix & P0/P1 tests
- [x] 6-category hidden-rules audit checklist & multi-language symbol mapping
- [x] Automated output quality gate (`verify_rules_doc.py` / `verify-rules-doc`)
- [x] Incremental Diff mode & cross-skill handoff contract
- [x] 5-case eval contract per skill + mini fixture repo + golden examples
- [x] CI workflow running `make check` + `make test-fixture` on every push/PR
- [ ] Publish both skills to a skill registry

---

## Contributing

- Keep the three eval cases up to date for any new or substantially modified skill.
- Before committing, run both `scripts/verify_skill_package.py` validators.
- Keep `SKILL.md` front-matter `name` and `agents/openai.yaml` `metadata.key` matching the directory name.
- Never introduce real credentials or absolute local paths.
- Separate static validation from real model behavior — never claim a project was analyzed when only a package check passed.

---

## License

[MIT](./LICENSE)

## Maintainer

[xulanzhong](https://github.com/xulanzhong) · <xulanzhong521@gmail.com>