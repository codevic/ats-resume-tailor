# Changelog

All notable changes to `ats-resume-tailor` will be documented here.

The format is loosely based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Backlog (planned for v0.2)
- Extend `TECH_TERMS` and `SYNONYM_CLUSTERS` with engineering-practices cluster (code review, version control, data structures, testing) — addresses 64 % coverage observed on Google new-grad JDs in v0.1 evals.
- Fix `tailor_resume.py` returning `pdf: null` in its JSON status even when the PDF compiled (cosmetic — file is on disk).
- Add `--country` flag for non-US localizations (UK, Canada, EU work-permit Q&A).
- Add an L-1 / E-3 / TN / H-4-EAD visa status set.
- Add CI workflow (GitHub Actions) that runs the bundled examples on every PR.

## [0.1.0] — 2026-05-17

Initial public release.

### Added
- Full-pipeline skill: parse resume → extract JD keywords → tailor content → render LaTeX → compile PDF → cover letter + Q&A bank + match report.
- Visa-aware Q&A logic for `citizen`, `gc`, `h1b`, `opt`, `stem_opt`, `other`.
- Two LaTeX templates: Jake's Resume (default, single-column, ATS-clean) and a minimal alternative.
- Three tailoring modes: `honest`, `balanced`, `aggressive`.
- Batch mode for processing many JDs against one resume.
- Reference docs: ATS principles, visa-status guide, keyword extraction methodology.
- Three eval profiles: H-1B Principal Engineer, OPT new-grad SWE, STEM-OPT Data Scientist — with full sample inputs.
- Auto-fallback to Overleaf instructions when LaTeX is not installed locally.

### Eval results (iteration 1)
- with-skill pass rate: 96 % (23 / 24 assertions); without-skill baseline: 92 %.
- with-skill avg time: 52 s vs. 180 s baseline (3.5× faster).
- 100 % visa-status Q&A correctness across all profiles.
- Skill prevents fabrication: baseline runs added companies / skills not in the base resume; skill flags but doesn't invent.
