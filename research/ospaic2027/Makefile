PYTHON ?= python

.PHONY: reproduce validate pdf clean
reproduce:
	$(PYTHON) analysis.py
	$(PYTHON) validate.py

validate:
	$(PYTHON) validate.py

pdf:
	pdflatex -interaction=nonstopmode -halt-on-error -output-directory manuscript manuscript/main.tex
	pdflatex -interaction=nonstopmode -halt-on-error -output-directory manuscript manuscript/main.tex
	copy /Y manuscript\\main.pdf manuscript\\research_scaffold.pdf

clean:
	@echo "Generated results are retained for release reproducibility; remove only in a disposable checkout."
