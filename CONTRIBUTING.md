# Contributing to ats-resume-tailor

Thanks for your interest. The skill is designed to be forked and extended — country-specific visa logic, industry-specific keyword whitelists, alternative LaTeX templates, and bug fixes are all welcome contributions.

## Quick start for development

```bash
git clone https://github.com/<your-username>/ats-resume-tailor.git
cd ats-resume-tailor

# Try the skill end-to-end with the bundled example
python scripts/tailor_resume.py \
  --resume examples/inputs/01_h1b_principal_resume.md \
  --jd     examples/inputs/01_h1b_principal_jd.txt \
  --visa   h1b \
  --company "Anthropic" \
  --role   "Senior ML Engineer" \
  --output-dir /tmp/test-out

ls /tmp/test-out/Anthropic_Senior-ML-Engineer/
```

If the output folder contains `*.tex`, `*.md`, and (if you have LaTeX) `*.pdf` — you're good.

## Common contributions

### Add a new visa status (L-1, E-3, TN, H-4/L-2 EAD, etc.)

1. Edit `references/visa_status_guide.md` — document the Q1/Q2 honest answers for the new status.
2. Edit `scripts/tailor_resume.py`:
   - Add a new key to `auth_q1` and `auth_q2` dicts inside `build_qa_bank()`
   - Add the same key to `auth_inverted` for the "without sponsorship" variant
3. Add the choice to the `--visa` argument in `tailor_resume.py` and `batch_apply.py` `argparse` blocks.
4. Add an example resume in `examples/inputs/` for testing.

### Add an industry-specific keyword whitelist

`scripts/extract_keywords.py` is rule-based on purpose — deterministic across runs, easy to audit.

1. Edit `TECH_TERMS` — add terms relevant to your industry.
2. Edit `SYNONYM_CLUSTERS` — add cluster groups so the tailorer treats equivalents as one unit.
3. Test with a JD from your industry: the `match_report.md` shows coverage; aim for ≥80% on a typical JD.

For domains very different from tech (medicine, law, finance), consider creating a new file `references/keywords_<domain>.py` and importing it conditionally.

### Add a LaTeX template

1. Drop your template at `references/<name>_template.tex`.
2. Use the same placeholder names as the existing templates: `{{FULL_NAME}}`, `{{PHONE}}`, `{{EMAIL}}`, `{{LINKEDIN_URL}}`, `{{LINKEDIN_DISPLAY}}`, `{{LOCATION}}`, `{{SUMMARY}}`, `{{SKILLS_BLOCK}}`, `{{EXPERIENCE_BLOCK}}`, `{{EDUCATION_BLOCK}}`, `{{PROJECTS_SECTION}}`, `{{AWARDS_SECTION}}`, `{{CERTIFICATIONS_SECTION}}`.
3. Add a renderer in `scripts/tailor_resume.py` (`render_<name>()`) and wire it into `main()`.
4. Add the new name to the `--template` choices.

### Fix a parser bug

`scripts/parse_resume.py` is the most-touched file. Common issues:
- A section heading style we don't recognize (add to `SECTION_HEADERS`).
- A date format we miss (add a regex to `DATE_LOOSE_RE`).
- A skill-section format that doesn't parse (extend `parse_skills`).

Add a test resume to `examples/inputs/` that exercises the bug, and verify your fix produces correct output.

## Running the eval suite

The repo includes 3 evals for the H-1B Principal, OPT new-grad SWE, and STEM-OPT Data Scientist profiles. These are designed to run with the [skill-creator](https://github.com/anthropics/skills) test framework.

```bash
# With skill-creator installed:
# (workspace will be created adjacent to the skill)
python /path/to/skill-creator/scripts/aggregate_benchmark.py ./evals
```

Or run an eval manually:

```bash
python scripts/tailor_resume.py \
  --resume examples/inputs/02_opt_newgrad_resume.md \
  --jd     examples/inputs/02_opt_newgrad_jd.txt \
  --visa   opt \
  --company "Google" \
  --role   "Software Engineer, EIC"
```

Inspect `~/Downloads/job-applications/Google_Software-Engineer-EIC/match_report.md` — coverage should be ≥80%.

## Code style

- Python: PEP 8, prefer the stdlib, avoid heavy dependencies. The skill should run on a clean machine without much install pain.
- Auto-install packages with `--break-system-packages` only inside `scripts/parse_resume.py:_ensure()`. Don't add new auto-installs casually.
- Templates: keep LaTeX self-contained — no `\usepackage` that requires CTAN beyond standard texlive distros.

## Pull requests

1. Fork → branch → commit → PR against `main`.
2. Add an entry to `CHANGELOG.md` under "Unreleased."
3. If you're adding behavior, add an example or eval.
4. CI isn't set up yet — until it is, please run the bundled examples locally and paste the output in the PR.

## Reporting issues

Open an issue with:
- Your visa status / target role context (helps me reproduce)
- The base resume format (md/docx/pdf/tex)
- The JD that caused the problem (paste if you can, or a public link)
- What the `match_report.md` said
- What you expected vs. what happened

Don't paste your full real resume publicly — redact PII or send a minimal repro.

## Code of conduct

Be kind. The audience for this skill is people in stressful job searches, often navigating visa uncertainty. Keep discussion and reviews welcoming.
