PYTHON ?= python

.PHONY: reproduce validate clean
reproduce:
	$(PYTHON) analysis.py
	$(PYTHON) validate.py

validate:
	$(PYTHON) validate.py

clean:
	@echo "Generated results are retained for release reproducibility; remove only in a disposable checkout."
