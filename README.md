# ats-resume-tailor

A [Claude Code](https://docs.claude.com/en/docs/claude-code) / Cowork **skill** that takes a base resume and one (or many) target job descriptions and produces tailored, ATS-optimized application packets — LaTeX resume, cover letter draft, visa-aware Q&A bank, and a match report — saved straight to `~/Downloads/job-applications/`.

Designed for job seekers on **OPT, STEM-OPT, H-1B, GC, or US citizenship** — visa-aware sponsorship answers are first-class, because filling out "Will you require sponsorship now or in the future?" wrong is the single fastest way to get auto-filtered.

## What it produces

For each job, the skill creates a folder like:

```
~/Downloads/job-applications/Anthropic_Senior-ML-Engineer/
├── Soni_resume.tex          ← tailored LaTeX (ATS-friendly Jake's Resume template)
├── Soni_resume.pdf          ← compiled PDF (if LaTeX is installed; fallback to Overleaf)
├── Soni_cover_letter.md     ← drafted cover letter you edit
├── application_qa.md        ← visa-aware answers to every recurring portal question
├── match_report.md          ← what was changed + which JD keywords are still missing
└── README.txt               ← handoff notes
```

For **batch mode** (one resume, many jobs), there's also a top-level `manifest.md` summarizing every packet.

## Install

You need [Claude Code](https://docs.claude.com/en/docs/claude-code) or [Cowork](https://claude.ai) installed. Then:

**Option A — install from packaged `.skill` file**

Download `ats-resume-tailor.skill` from the [Releases](../../releases) page and drop it into your Claude Code or Cowork skill manager.

**Option B — install from source (recommended for development)**

```bash
git clone https://github.com/<your-username>/ats-resume-tailor.git
cd ats-resume-tailor

# Option B1: symlink into Claude Code's skills directory for live editing
ln -s "$(pwd)" ~/.config/claude/skills/ats-resume-tailor      # Linux/macOS

# Option B2: build a fresh .skill file
# (requires the skill-creator skill installed)
python -m scripts.package_skill ./
```

**Optional system dependencies**

The skill works without these but produces nicer output with them installed:

```bash
# macOS
brew install --cask mactex-no-gui                  # for PDF compilation
# or just the engine: brew install basictex && eval "$(/usr/libexec/path_helper)"

# Linux (Debian/Ubuntu)
sudo apt-get install texlive-latex-extra texlive-fonts-recommended

# Python helpers (auto-installed on first run if missing)
pip install python-docx pdfplumber weasyprint
```

If LaTeX isn't installed, the skill produces a `.tex` file and writes a `README.txt` telling the user to upload it to [overleaf.com](https://overleaf.com) for one-click PDF rendering.

## Usage

### Through Claude (the normal way)

Once installed, just talk to Claude — the skill triggers automatically:

> "Tailor my resume for this job. Resume is at `~/Downloads/resume.md`, JD is `~/Downloads/anthropic_jd.txt`. I'm on STEM-OPT."

The skill handles everything end-to-end.

### Directly from the command line

```bash
# One job
python scripts/tailor_resume.py \
  --resume ~/Downloads/resume.md \
  --jd     ~/Downloads/anthropic_jd.txt \
  --visa   stem_opt \
  --company "Anthropic" \
  --role   "Senior ML Engineer" \
  --template jake \
  --mode aggressive

# Many jobs in batch
python scripts/batch_apply.py \
  --resume ~/Downloads/resume.md \
  --jobs   ~/Downloads/jobs.json \
  --visa   h1b
```

`jobs.json` shape:

```json
[
  { "company": "Anthropic",  "role": "Senior ML Engineer",     "jd": "/path/to/jd1.txt" },
  { "company": "Hume AI",    "role": "Staff AI Researcher",    "jd": "Or paste the JD text inline." },
  { "company": "Databricks", "role": "Senior Data Scientist",  "jd": "...", "why_us": "Custom one-liner" }
]
```

### Supported input resume formats
`.md`, `.txt`, `.docx`, `.pdf`, `.tex` — the parser is tolerant of varied section headers.

### Visa statuses supported out of the box
`citizen`, `gc`, `h1b`, `opt`, `stem_opt`, `other`. See [`references/visa_status_guide.md`](references/visa_status_guide.md) for the full Q&A logic per status and how to extend for L-1, E-3, TN, H-4/L-2 EAD, etc.

### Tailoring modes

| Mode | What it does | When to use |
|---|---|---|
| `honest` | Synonym swaps in existing bullets only. No reorder, no keywords section. | Small startups, founder-direct review. |
| `balanced` (default for CLI) | + Skills section reorder + light summary tweak | Most roles. |
| `aggressive` (default for skill) | + Substantial summary rewrite + Technical Keywords line | Large enterprises with heavy ATS filters. |

## How the skill triggers in Claude

The skill's `description` field is calibrated to fire on natural phrasings like:

- "tailor my resume for this job"
- "make this resume ATS-friendly"
- "I'm on OPT, help me apply to Google"
- "I have 10 jobs in a spreadsheet, can you generate cover letters for all of them"
- "convert my resume to LaTeX"

You don't need to say "use the ats-resume-tailor skill." Just describe what you want.

## Repository layout

```
ats-resume-tailor/
├── SKILL.md                    # main skill prompt (what Claude reads when triggered)
├── references/                 # loaded on demand
│   ├── ats_principles.md       # what modern ATS parsers do/don't
│   ├── visa_status_guide.md    # Q&A logic per visa status
│   ├── keyword_extraction.md   # how JD keywords are weighted
│   ├── jake_resume_template.tex  # default LaTeX template (single-column ATS-clean)
│   └── minimal_template.tex      # bulletproof alt template
├── scripts/                    # runnable Python + shell
│   ├── parse_resume.py         # ingest md/txt/docx/pdf/tex → structured JSON
│   ├── extract_keywords.py     # rule-based JD keyword extraction
│   ├── tailor_resume.py        # the orchestrator (run this)
│   ├── batch_apply.py          # one resume, many JDs
│   └── compile_pdf.sh          # latex → pdf wrapper
├── assets/
│   ├── cover_letter_template.md
│   └── qa_bank_template.md
├── examples/                   # sample resumes + JDs for the 3 default visa profiles
│   └── inputs/
└── evals/                      # automated tests (for development)
    ├── evals.json
    └── inputs/                 # same as examples/inputs/, used by skill-creator
```

## Customizing

The skill is intentionally modular. Here's where to edit for each kind of change:

| What you want to change | File | What to edit |
|---|---|---|
| **Voice of the cover letter** | `assets/cover_letter_template.md` | Markdown placeholders |
| **Add a new visa status** (e.g., L-1, E-3, TN) | `references/visa_status_guide.md` + `auth_q1`/`auth_q2` dicts in `scripts/tailor_resume.py` | Add the status, document the Q&A logic |
| **Per-country defaults** | `scripts/tailor_resume.py` `build_qa_bank()` | Branch on a `--country` flag |
| **LaTeX look & feel** | `references/jake_resume_template.tex` or `minimal_template.tex` | Drop in any single-column ATS-tested template |
| **Industry-specific keyword whitelist** | `scripts/extract_keywords.py` `TECH_TERMS` + `SYNONYM_CLUSTERS` | Add terms for medicine, law, finance, etc. |
| **New tailoring mode** | `scripts/tailor_resume.py` `tailor()` | Add a mode between honest/balanced/aggressive |
| **Salary range defaults** | `scripts/tailor_resume.py` `build_qa_bank()` | Update the levels table |

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full contributor workflow including how to add tests.

## Important — honesty matters

The skill **never fabricates experience**. If the JD asks for a skill that's not in your base resume, the `match_report.md` flags it as unmatched rather than silently inventing it. You decide whether to:
1. Add the skill honestly (if you actually have it but forgot to list it), or
2. Skip the role (if you don't).

Aggressive mode adds a `Technical Keywords` line at the bottom for ATS-scoring purposes, but every term in it must already be derivable from the resume — it's a parsing aid, not a fiction.

Misrepresenting visa status or experience tends to surface at background-check time and produces offer-rescinded / fired-for-cause outcomes. The skill is designed to clear ATS filters honestly.

## Known limitations

- The rule-based keyword extractor's whitelist (`TECH_TERMS`) is biased toward AI/ML/SWE roles. For other domains, extend the list.
- Abstract terms like "code review," "version control," "testing" may not match unless they appear verbatim. Extending `SYNONYM_CLUSTERS` helps.
- PDF compilation requires LaTeX installed; without it, the skill produces `.tex` and instructs Overleaf upload.
- The cover letter draft is intentionally a starting point — review and edit before sending.

## License

MIT — see [LICENSE](LICENSE). Use it, fork it, change it, ship it. Attribution appreciated but not required.

## Contributing

PRs welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Especially valuable contributions: new visa-status logic for non-US countries, domain-specific keyword whitelists (medicine, law, finance), additional LaTeX templates, and bug fixes to the parser.
