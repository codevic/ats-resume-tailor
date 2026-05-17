# What modern ATS actually does (and doesn't)

This is the empirical knowledge the skill's choices are based on. Most "ATS rules" online are folk wisdom that conflates ATS parsing with recruiter taste. The two are different problems. This file separates them.

## The major ATS in use today

The big platforms an applicant will encounter, in rough order of market share for US tech jobs:

- **Workday** — most large enterprises (Salesforce, ServiceNow, NVIDIA, big banks). Custom parser.
- **Greenhouse** — most VC-backed startups + scale-ups (Stripe, Airbnb, etc.). Uses Sovren under the hood for parsing.
- **Lever** — many tech startups. Sovren or Daxtra under the hood.
- **Ashby** — newer ATS, growing fast in AI-native cos (Hume AI, etc.). Modern parser.
- **iCIMS** — large enterprises, often Fortune 500. Older parser, more brittle.
- **Taleo (Oracle)** — old-school Fortune 500. Worst parser. Most rigid.
- **SuccessFactors (SAP)** — large enterprise. Mid-tier parser.

The parser quality varies enormously. Optimize for the worst case (Taleo / iCIMS), and you'll do well everywhere.

## What parsers actually do

1. **Convert the file to text.** PDF → text via embedded text layer (works) or OCR (fails badly on scanned PDFs). DOCX → text via XML extraction (usually works well). LaTeX → only after compilation to PDF.
2. **Detect sections.** Look for headers like "Experience," "Education," "Skills," "Projects." Detection is heuristic, not perfect — non-standard headers ("My Journey," "Where I've Been") get missed.
3. **Parse each section.** Skills section gets tokenized into individual skills (Python, SQL, React, ...). Experience gets parsed for title, company, dates, bullets.
4. **Match against the JD.** Compute keyword overlap. Some ATS use BM25-style ranking; others use simple token match. Either way, **the higher the keyword overlap, the higher the candidate ranks for human review.**
5. **Surface to recruiter.** Top N candidates by score get shown first. Mid-tier candidates may never be opened.

## Things that break parsers

Avoid these. The skill's templates avoid them by default — these are listed so you know why the templates look the way they do.

- **Multi-column layouts.** Parsers read top-to-bottom; columns get jumbled. (`jake_resume_template.tex` is single-column.)
- **Tables.** Older parsers split table cells incorrectly.
- **Text boxes / sidebars.** Same issue — read in unexpected order.
- **Images of text.** Including a "skills" graphic as a PNG. Parser sees a blank space.
- **Headers and footers.** Sometimes get parsed, sometimes don't — never put critical info there.
- **Fancy fonts.** Stick to serif (Computer Modern, Times, Charter) or sans-serif (Helvetica, Arial). Templates use Latin Modern, the LaTeX default, which is fine.
- **Decorative borders / lines.** Generally fine, but heavy graphical separators can confuse some parsers.
- **Special characters.** Em-dashes, smart quotes, ligatures (fi, fl) sometimes parse oddly. Templates avoid them.
- **Acronyms only.** "Worked on RAG and RLHF systems" — fine; but "Built RAG/RLHF" with no expansion can miss the keyword "Retrieval-Augmented Generation" if that's the JD term. Always include both: "Retrieval-Augmented Generation (RAG)."

## What parsers ignore

These don't help you with the ATS — they may still help with the human reviewer later, but you should know they don't move the ATS score:

- Font choice (as long as it's a standard one)
- Colors
- Section ordering (mostly — some parsers weight earlier-positioned skills slightly higher)
- Length, up to 2 pages (3+ pages may get truncated by some parsers — keep to 1–2 for ATS).

## What boosts the score

In rough order of impact, biggest first:

1. **Skills section keyword density.** The single biggest lever. ATS skill-section parsing is the most reliable. Get every JD-mentioned skill into the Skills section in some form.
2. **Title match.** If you have a job title that matches or closely matches the JD's title, the ATS scores you much higher. ("Senior Machine Learning Engineer" applying to "Senior ML Engineer" role.)
3. **Years of experience match.** ATS often extracts YoE from dates. Make sure the dates parse cleanly — `Jan 2020 – Present`, not `1/20-now`.
4. **Bullets containing JD keywords.** Lower weight than skills section, but still counts. Especially when the keyword appears with action verbs.
5. **Education match.** "Master's degree" mentioned in JD → having "MS" or "M.S." or "Master of Science" in your education section helps. Spell it out at least once.

## Keyword expansion strategy

ATS keyword matching is mostly literal — it doesn't know that "LangChain" and "LangGraph" are related, or that "TensorFlow" and "TF" are the same thing. So when tailoring:

- Include the JD's exact phrasing alongside your own. If JD says "Large Language Models" and your resume says "LLMs," put both: "Large Language Models (LLMs)."
- Cover common synonyms. "Vector database" / "vector store" / "embedding store" — these are interchangeable to humans but distinct tokens to parsers.
- Include the full expansion of acronyms once. "Reinforcement Learning from Human Feedback (RLHF)" — then you can use RLHF the rest of the way.
- The `Technical Keywords` line at the bottom of the Skills section is where you stash terms that didn't naturally fit elsewhere. This is the "aggressive" lever the user opted into.

## The human-review tradeoff

After the ATS filter, a recruiter (or sometimes the hiring manager) looks at the resume. The aggressive keyword optimization can backfire in two ways:

1. **Bullet rewrites read robotic.** "Spearheaded the architecting of Retrieval-Augmented Generation (RAG) pipelines utilizing Vector Database (Milvus, FAISS) integrations for Large Language Model (LLM) inference optimization." → keyword-rich but ugly. The skill tries to write naturally, but the user should review the `match_report.md` for any bullets that lost natural language.
2. **Keyword section is obvious.** A "Technical Keywords" line is a tell. Some recruiters skim past it; others judge it negatively. For startup roles where the resume goes straight to a human, consider `--mode honest` to suppress this section.

For Series A–B startups and AI-native cos, lean toward honest mode. For large enterprises with heavy ATS filtering, lean aggressive.
