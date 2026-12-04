BIN := .tools/bin
UV := $(BIN)/uv run --locked --quiet

.PHONY: check tools lint-workflows line-budgets test validate index doctor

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

## index: regenerate the item index in each domain README.
index: tools
	$(UV) python scripts/validate.py --write-index --base ''

doctor: tools
	@uname -sm
	@$(BIN)/actionlint -version | head -1
	@$(BIN)/zizmor --version
	@$(BIN)/uv --version
	@$(UV) python --version
