.PHONY: test demo docs

test:
	PYTHONPATH=src python -m pytest

demo:
	PYTHONPATH=src python -c "from pathlib import Path; from data_review.service import inspect_project; from data_review.report_markdown import render; print(render(inspect_project(Path('examples/retail_dbt_project'))))"

docs:
	PYTHONPATH=src python -m data_review.registry > docs/rules.md
