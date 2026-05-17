# Examples

This folder contains three sample (resume, JD) pairs that exercise every visa status path. Use them to verify a fresh install or as a starting point for your own tests.

| # | Profile | Visa | Resume | JD |
|---|---|---|---|---|
| 1 | Principal AI engineer, 7 yrs | H-1B | `inputs/01_h1b_principal_resume.md` | `inputs/01_h1b_principal_jd.txt` |
| 2 | New-grad SWE (Stanford MS) | OPT | `inputs/02_opt_newgrad_resume.md` | `inputs/02_opt_newgrad_jd.txt` |
| 3 | Senior Data Scientist, 2 yrs | STEM-OPT | `inputs/03_stemopt_ds_resume.md` | `inputs/03_stemopt_ds_jd.txt` |

The resumes are **fictional** — names, schools, and accomplishments are constructed to exercise the parser, not to represent real people.

## Running the examples

```bash
# H-1B Principal
python ../scripts/tailor_resume.py \
  --resume inputs/01_h1b_principal_resume.md \
  --jd     inputs/01_h1b_principal_jd.txt \
  --visa   h1b \
  --company "Anthropic" \
  --role   "Senior ML Engineer" \
  --output-dir /tmp/ex1

# OPT new-grad
python ../scripts/tailor_resume.py \
  --resume inputs/02_opt_newgrad_resume.md \
  --jd     inputs/02_opt_newgrad_jd.txt \
  --visa   opt \
  --company "Google" \
  --role   "Software Engineer, Early in Career" \
  --output-dir /tmp/ex2

# STEM-OPT Data Scientist
python ../scripts/tailor_resume.py \
  --resume inputs/03_stemopt_ds_resume.md \
  --jd     inputs/03_stemopt_ds_jd.txt \
  --visa   stem_opt \
  --company "Databricks" \
  --role   "Senior Data Scientist, Recommendations" \
  --output-dir /tmp/ex3
```

Inspect the resulting `match_report.md` in each output folder — coverage should be in the 70–100% range, and the Q&A bank should clearly reflect the visa status.
