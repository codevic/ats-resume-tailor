---
name: ats-resume-tailor
description: Take a base resume and one (or many) target job description(s), then produce a tailored, ATS-optimized LaTeX resume, cover letter draft, and visa-aware application Q&A bank for each role — saved as ready-to-upload files in ~/Downloads. Use this skill whenever the user mentions tailoring a resume, ATS optimization, applying to jobs, OPT or STEM-OPT visa job hunt, H-1B applications, "make my resume match this JD," batch applications, or generating per-role cover letters. Trigger even when the user only uploads a resume and a job posting without explicitly naming the steps — the assumption is they want tailored materials. Trigger even more strongly when the user mentions a visa status (OPT, STEM-OPT, H-1B, GC, citizen) alongside a job application — visa-aware sponsorship answers are core to this skill.
---

# ATS Resume Tailor

This skill produces tailored, ATS-friendly job-application packets from a base resume and one or more target job descriptions. It's designed for students on OPT / STEM-OPT, H-1B holders looking to transfer, green-card holders, and citizens — anyone who wants their materials to match the specific role they're applying to and get past automated applicant tracking systems.

## When this skill is the right tool

Use it when the user provides any combination of:
- A resume (in any format — markdown, txt, .docx, .pdf, .tex) and at least one job description, posting URL, or company+role
- A list of jobs to apply to (CSV, JSON, markdown table, or just a chat list)
- A request like "tailor my resume to this," "make this ATS-friendly," "convert to LaTeX," "help me apply"
- A mention of OPT, STEM-OPT, H-1B, or other visa status alongside job hunting

Don't use it for:
- Pure resume *writing* from scratch with no base material — get the base content first
- LinkedIn profile optimization (different format, different rules)
- Interview prep / mock interviews

## High-level workflow

The skill has two modes. Pick based on what the user provided.

**Single mode** (one resume + one JD): produce one tailored packet.
**Batch mode** (one resume + N JDs): loop over the JDs, produce one packet per job, write a manifest at the end so the user can track what was generated.

In both modes, the end deliverable is in `~/Downloads/job-applications/<company>_<role>/` containing:
- `<LastName>_resume.tex` — tailored LaTeX source
- `<LastName>_resume.pdf` — compiled PDF (if pdflatex is available; otherwise skill instructs user to upload .tex to Overleaf)
- `<LastName>_cover_letter.md` — drafted cover letter
- `application_qa.md` — visa-aware answers to the standard form questions on every portal
- `match_report.md` — summary of which JD keywords got matched, which couldn't, and trade-offs made

## Step-by-step procedure

### Step 1: Gather inputs and confirm

Identify the user's three required inputs. If any is missing, ask **before** running scripts:

1. **Base resume.** Where is it? If they uploaded a file, use that path. If they pasted text, save it to `/tmp/base_resume.txt`. If it's a Google Drive doc, the user should download a copy first.
2. **Target job(s).** A pasted JD, a URL, or a list. If URL, fetch and save the description.
3. **Visa status.** Without this, you can't fill the sponsorship Q&A. Acceptable values: `citizen`, `gc` (green card), `h1b`, `opt`, `stem_opt`, `other`. If unstated, ask: *"What's your work-authorization status? (Citizen, Green Card, H-1B, OPT, STEM-OPT, other)"*

Optional: target salary range, preferred location, preferred LaTeX template (`jake` or `minimal` — default `jake`).

### Step 2: Run the pipeline

The scripts in `scripts/` do most of the work. Run them from the skill directory or invoke with the skill's absolute path. Each script prints what it produced.

```bash
# One job:
python scripts/tailor_resume.py \
  --resume /path/to/base_resume.txt \
  --jd /path/to/jd.txt \
  --visa h1b \
  --company "Anthropic" \
  --role "Senior ML Engineer" \
  --template jake \
  --output-dir ~/Downloads/job-applications

# Many jobs (batch):
python scripts/batch_apply.py \
  --resume /path/to/base_resume.txt \
  --jobs /path/to/jobs.json \
  --visa stem_opt \
  --template jake \
  --output-dir ~/Downloads/job-applications
```

The `tailor_resume.py` script orchestrates the full pipeline: parse resume → extract JD keywords → tailor content → render LaTeX → compile PDF → generate cover letter + Q&A bank → write manifest.

You don't need to write Python yourself — these scripts are already in `scripts/`. Just call them with the right arguments. If something doesn't fit the scripts (a custom request, an unusual format), read the script source to understand the steps and replicate them inline, or modify the script for the user's case.

### Step 3: Tailoring philosophy (this is what the scripts do, framed for human review)

The user selected **aggressive keyword optimization** as the default for this skill. That means the tailored resume actively maximizes JD-keyword density to clear ATS scoring thresholds. The aggressiveness is calibrated to still pass human review — it's not blind stuffing. The four levers, in order of how much they alter the original:

1. **Skill section reorder + augmentation.** Move JD-matched skills from the base resume to the top of each skill subsection. Add a synonyms cluster — if the JD says "Vector DB" and the base resume has "FAISS, Milvus," surface the umbrella term too. This is the highest-leverage change because ATS skill-section parsing is the most reliable.
2. **Bullet rephrasing with JD vocabulary.** For each work-experience bullet, if the underlying experience supports a JD keyword, rewrite the bullet to use the JD's exact phrasing. *Never* introduce capabilities the base resume doesn't support — only swap synonyms. (Example: base says "built RAG pipelines"; JD says "Retrieval-Augmented Generation systems"; rewrite to "built Retrieval-Augmented Generation (RAG) systems.")
3. **Summary rewrite.** Replace or augment the professional summary with one that mirrors the JD's framing — same role title, same emphasis on responsibilities the JD calls out first. Two to four sentences.
4. **Keywords section.** Append a `Technical Keywords` line at the bottom of the Skills section listing JD-matched terms not already covered above. This is the most ATS-bait part. Most modern ATS parse this — humans typically skim past it.

The skill includes a `match_report.md` per job that shows the user what got added/changed. Encourage them to review it; the human reviewer is the final filter.

### Step 4: Visa-aware Q&A

`scripts/generate_qa_bank.py` produces standardized answers for the recurring portal questions, branched on visa status. Read `references/visa_status_guide.md` for the full logic, but the headline cases:

- **Citizen / GC** → "Are you authorized to work without sponsorship?" = **Yes**. No sponsorship question to navigate.
- **H-1B** → "Authorized to work?" = **Yes**. "Need sponsorship now or in the future?" = **Yes** (you'll need a transfer, and eventually a GC sponsor). Different portals phrase the same question opposite ways; the guide handles both.
- **OPT** → "Authorized to work?" = **Yes** (OPT EAD authorizes you). "Need sponsorship?" = **Yes**, you'll need an H-1B sponsor before OPT expires.
- **STEM-OPT** → "Authorized to work?" = **Yes** (24-month STEM extension). "Need sponsorship?" = **Yes**, before STEM-OPT expires (~3 years from grad). E-Verify employers required for STEM-OPT — flag that.

The guide also covers the standard EEO/disability/veteran defaults ("Decline to self-identify" is always valid) and how to honestly handle the "salary expectations" question.

### Step 5: Hand off the output

Tell the user where the files are. The folder layout for one job is:
```
~/Downloads/job-applications/Anthropic_Senior-ML-Engineer/
├── Soni_resume.tex
├── Soni_resume.pdf
├── Soni_cover_letter.md
├── application_qa.md
└── match_report.md
```

For a batch run, there's also a top-level `~/Downloads/job-applications/manifest.md` summarizing all jobs processed.

If PDF compilation failed (no `pdflatex` / `xelatex` on the system), instruct the user to upload the `.tex` to <https://overleaf.com> — paste, click Recompile, download. The skill writes a `README.txt` in the output folder with this fallback in case the user hits the same situation.

## Reference files

Read these when you need the relevant detail. They're not loaded upfront to keep this skill lean.

- `references/ats_principles.md` — What modern ATS systems (Workday, Greenhouse, Lever, Ashby, iCIMS) actually parse. What they ignore. What breaks them. Read before debugging parsing issues.
- `references/visa_status_guide.md` — The full Q&A logic per visa status. Read when filling out form questions or when a user has an unusual status.
- `references/keyword_extraction.md` — How JD keywords are weighted (must-have vs nice-to-have) and how synonyms are clustered. Read if the user complains that keywords aren't getting matched.
- `references/jake_resume_template.tex` — The default LaTeX template. Single column, no graphics, ATS-clean. Used by `render_latex.py`.
- `references/minimal_template.tex` — Alternate template for users who want a more conservative look.

## Trade-offs the user should be aware of

You picked aggressive keyword optimization. Be explicit about it once per session:

> "I'm using aggressive ATS keyword optimization — bullets get rewritten to use the JD's exact phrasing, a Technical Keywords line is appended, and skills get reordered. This maximizes ATS match scores but a human reviewer who knows the field can sometimes spot the optimization. The `match_report.md` shows you exactly what changed so you can dial it back per role if you want."

If the user is applying to a small startup where the resume goes straight to a founder, they may want to switch to honest-reframing-only mode. To do that, pass `--mode honest` to `tailor_resume.py` — that disables the Keywords section and the more aggressive bullet rewrites.

## Common failure modes and how to handle them

- **No pdflatex installed.** Skill produces `.tex` files anyway and tells the user to use Overleaf. Don't panic-install LaTeX.
- **Base resume is a PDF the parser can't read cleanly.** Ask the user to paste the text or provide a `.docx` / `.md` version.
- **JD is paywalled or behind a login.** Ask the user to paste the description text.
- **Fabrication risk.** If the JD asks for a skill the base resume doesn't show *at all*, the script flags it in `match_report.md` rather than silently inventing experience. Tell the user — they can decide whether to add the missing skill honestly or skip the role.
