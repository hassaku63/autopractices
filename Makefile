BIN := .tools/bin
UV := $(BIN)/uv run --locked --quiet

.PHONY: check fetch tools lint-workflows line-budgets test validate index synthesis-hashes night-turn freshness-scan freshness-claude-code-plan freshness-sync agent-pick agent-prepare agent-check-quotes agent-check-proposal agent-accept-fix agent-publish watch-scan watch-triage-prepare watch-triage-check watch-triage-finish watch-publish-candidates evaluate-plan evaluate-prepare evaluate-save evaluate-record health-usage health-report label-issue dependencies-merge audit-prepare audit-save audit-publish translate-plan translate-draft translate-save translate-publish doctor

## check: everything CI requires. CI runs this target and nothing else.
check: lint-workflows line-budgets test validate

tools:
	@bash scripts/install-tools.sh

lint-workflows: tools
	$(BIN)/actionlint
	$(BIN)/zizmor .

line-budgets:
	@bash scripts/check-line-budgets.sh

test: tools
	$(UV) python -m unittest discover -s tests -t . -q

validate: tools
	$(UV) python scripts/validate.py

## fetch: open sources as ADR 0003 requires and save their text outside the repository. URL="<url> ..." [OUT=<dir>]
fetch: tools
	$(UV) python scripts/fetcher.py $(if $(OUT),--out "$(OUT)") $(URL)

## index: regenerate the item index in each domain README, the plugin skills and marketplace (ADR 0013), and the evidence table in each synthesis.
index: tools
	$(UV) python scripts/validate.py --write-index --base ''

## synthesis-hashes: write cited_hashes in synthesis frontmatter from current cited items (ADR 0012; not part of make index).
synthesis-hashes: tools
	$(UV) python scripts/synthesis.py set-hashes $(SYNTHS)

## night-turn: decide whether this scheduled freshness run scans, and whether it may use an LLM (GitHub API; ADR 0010).
night-turn: tools
	$(UV) python scripts/window.py --event "$$EVENT" $(if $(filter true,$(LAST_START)),--last-start)

## freshness-scan: fetch sources politely and write findings to .cache/freshness/report.json (network).
freshness-scan: tools
	$(UV) python scripts/freshness.py scan --report .cache/freshness/report.json --state .cache/freshness/state.json

## freshness-claude-code-plan: list the Anthropic pages for the Claude Code channel (no network).
freshness-claude-code-plan: tools
	$(UV) python scripts/freshness.py claude-code-plan --report .cache/freshness/report.json --out .cache/claude-code/plan.json

## freshness-sync: fold in the Claude Code channel's result, then open, update, or close one issue per item (GitHub API).
freshness-sync: tools
	$(UV) python scripts/freshness.py sync --report .cache/freshness/report.json --claude-code .cache/claude-code/result.json --repo "$$GITHUB_REPOSITORY" --run-url "$$GITHUB_SERVER_URL/$$GITHUB_REPOSITORY/actions/runs/$$GITHUB_RUN_ID"

agent-pick: tools
	$(UV) python scripts/agent.py pick --repo "$$GITHUB_REPOSITORY" --event "$$EVENT" --issues "$$ISSUES"

agent-prepare: tools
	$(UV) python scripts/agent.py prepare --repo "$$GITHUB_REPOSITORY" --item "$$ITEM" --issue "$$ISSUE"

agent-check-quotes: tools
	$(UV) python scripts/agent.py check-quotes

agent-check-proposal: tools
	$(UV) python scripts/agent.py check-proposal

agent-accept-fix: tools
	$(UV) python scripts/agent.py accept-fix

agent-publish: tools
	$(UV) python scripts/agent.py publish --repo "$$GITHUB_REPOSITORY" --artifacts .cache/agent-in --run-url "$$GITHUB_SERVER_URL/$$GITHUB_REPOSITORY/actions/runs/$$GITHUB_RUN_ID"

watch-scan: tools
	$(UV) python scripts/watch.py scan

watch-triage-prepare: tools
	$(UV) python scripts/watch.py triage-prepare --event "$$EVENT"

watch-triage-check: tools
	$(UV) python scripts/watch.py triage-check

watch-triage-finish: tools
	$(UV) python scripts/watch.py triage-finish

watch-publish-candidates: tools
	$(UV) python scripts/watch.py publish-candidates --repo "$$GITHUB_REPOSITORY" --triage .cache/triage-in --run-url "$$GITHUB_SERVER_URL/$$GITHUB_REPOSITORY/actions/runs/$$GITHUB_RUN_ID"

evaluate-plan: tools
	$(UV) python scripts/evaluate.py plan --repo "$$GITHUB_REPOSITORY" --event "$$EVENT" --items "$$ITEMS"

evaluate-prepare: tools
	$(UV) python scripts/evaluate.py prepare --case "$$CASE"

evaluate-save: tools
	$(UV) python scripts/evaluate.py save --case "$$CASE" --run "$$RUN"

evaluate-record: tools
	$(UV) python scripts/evaluate.py record --repo "$$GITHUB_REPOSITORY" --items "$$ITEMS" --results .cache/eval-in --run-url "$$GITHUB_SERVER_URL/$$GITHUB_REPOSITORY/actions/runs/$$GITHUB_RUN_ID"

health-usage: tools
	$(UV) python scripts/health.py usage --out "$$USAGE_OUT"

## health-report: monthly health report and check ledger counts (GitHub API; ADR 0008).
health-report: tools
	$(UV) python scripts/health.py report --repo "$$GITHUB_REPOSITORY" --month "$$MONTH" --run-url "$$GITHUB_SERVER_URL/$$GITHUB_REPOSITORY/actions/runs/$$GITHUB_RUN_ID"

## label-issue: label the issue in $REPO/$NUMBER from its title prefix when it has no label (ADR 0014). Reads $TITLE and $LABELS.
label-issue: tools
	$(UV) python scripts/issue_labels.py

dependencies-merge: tools
	$(UV) python scripts/dependencies.py --repo "$$GITHUB_REPOSITORY"

## audit-prepare, audit-save, audit-publish: quarterly LLM audit of the [audit] rules (ADR 0009).
audit-prepare: tools
	$(UV) python scripts/audit.py prepare --repo "$$GITHUB_REPOSITORY" --event "$$EVENT"

audit-save: tools
	$(UV) python scripts/audit.py save

audit-publish: tools
	$(UV) python scripts/audit.py publish --repo "$$GITHUB_REPOSITORY" --results .cache/audit-in --run-url "$$GITHUB_SERVER_URL/$$GITHUB_REPOSITORY/actions/runs/$$GITHUB_RUN_ID"

## translate-plan, translate-draft, translate-save, translate-publish: nightly Japanese translation into ja/ (ADR 0011).
translate-plan: tools
	$(UV) python scripts/translate.py plan --repo "$$GITHUB_REPOSITORY" --event "$$EVENT"

translate-draft: tools
	$(UV) python scripts/translate.py draft

translate-save: tools
	$(UV) python scripts/translate.py save

translate-publish: tools
	$(UV) python scripts/translate.py publish --repo "$$GITHUB_REPOSITORY" --results .cache/translate-in --run-url "$$GITHUB_SERVER_URL/$$GITHUB_REPOSITORY/actions/runs/$$GITHUB_RUN_ID"

doctor: tools
	@uname -sm
	@$(BIN)/actionlint -version | head -1
	@$(BIN)/zizmor --version
	@$(BIN)/uv --version
	@$(UV) python --version
