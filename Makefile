# 项目监管入口：`make code-clean` 一键清理 / 校验，`make check` 只读检查。

PY ?= python3
UV ?= uv

.PHONY: help validate test-fixture build-dist check format check-secrets code-clean clean

help:
	@echo "usage:"
	@echo "  make validate       运行两个 skill 包结构与链接契约校验"
	@echo "  make test-fixture   对内置微型样例运行产出文档质量门禁自测"
	@echo "  make build-dist     用 uv build 产出 sdist + wheel 到 dist/"
	@echo "  make check          只读检查：包校验 + 敏感信息/绝对路径扫描 + fixture门禁"
	@echo "  make format         （无格式化工具时提示并跳过）"
	@echo "  make code-clean     check + build-dist + 清理缓存"
	@echo "  make clean          移除 dist/ build/ 与 __pycache__"

validate:
	"$(PY)" codebase-graph-business-rules/scripts/verify_skill_package.py codebase-graph-business-rules
	"$(PY)" codebase-graph-module-rules/scripts/verify_skill_package.py codebase-graph-module-rules
	@echo "OK: all skill packages passed contract check"

test-fixture:
	"$(PY)" codebase-graph-module-rules/scripts/verify_rules_doc.py \
		--doc fixtures/mini-lead-dispatch/docs/expected-module-rules.md \
		--repo fixtures/mini-lead-dispatch \
		--mode module \
		--strict-coverage
	"$(PY)" codebase-graph-business-rules/scripts/verify_rules_doc.py \
		--doc fixtures/mini-lead-dispatch/docs/expected-module-rules.md \
		--repo fixtures/mini-lead-dispatch \
		--mode module \
		--strict-coverage

build-dist:
	$(UV) build

check-secrets:
	"$(PY)" scripts/check_secrets.py

check: validate check-secrets test-fixture
	@echo "OK: check passed"

format:
	@echo "info: no formatter configured for this Markdown/YAML skill repo; skipping"

code-clean: clean check build-dist
	@echo "OK: repository clean and release artifacts built"

clean:
	rm -rf dist build src/*.egg-info
	find . -type d -name __pycache__ -not -path "./.git/*" -prune -exec rm -rf {} + 2>/dev/null || true
	@echo "OK: cleaned build artifacts and caches"
