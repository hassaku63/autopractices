BIN := .tools/bin

.PHONY: check tools lint-workflows line-budgets doctor

## check: everything CI requires. CI runs this target and nothing else.
check: lint-workflows line-budgets

tools:
	@bash scripts/install-tools.sh

lint-workflows: tools
	$(BIN)/actionlint
	$(BIN)/zizmor .

line-budgets:
	@bash scripts/check-line-budgets.sh

doctor: tools
	@uname -sm
	@$(BIN)/actionlint -version | head -1
	@$(BIN)/zizmor --version
