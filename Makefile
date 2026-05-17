# ats-resume-tailor — convenience targets for common dev tasks
.PHONY: help test example clean

help:
	@echo "Targets:"
	@echo "  test     - run the H-1B principal example end-to-end"
	@echo "  example  - run all three example profiles"
	@echo "  clean    - remove __pycache__, *.pyc, *-workspace, /tmp test output"

test:
	@python scripts/tailor_resume.py \
		--resume examples/inputs/01_h1b_principal_resume.md \
		--jd     examples/inputs/01_h1b_principal_jd.txt \
		--visa   h1b \
		--company "Anthropic" \
		--role   "Senior ML Engineer" \
		--output-dir /tmp/ats-test

example: test
	@python scripts/tailor_resume.py \
		--resume examples/inputs/02_opt_newgrad_resume.md \
		--jd     examples/inputs/02_opt_newgrad_jd.txt \
		--visa   opt \
		--company "Google" \
		--role   "Software Engineer, Early in Career" \
		--output-dir /tmp/ats-test
	@python scripts/tailor_resume.py \
		--resume examples/inputs/03_stemopt_ds_resume.md \
		--jd     examples/inputs/03_stemopt_ds_jd.txt \
		--visa   stem_opt \
		--company "Databricks" \
		--role   "Senior Data Scientist, Recommendations" \
		--output-dir /tmp/ats-test
	@echo "All three examples generated in /tmp/ats-test/"

clean:
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
	find . -name '*.pyc' -delete 2>/dev/null || true
	rm -rf /tmp/ats-test
