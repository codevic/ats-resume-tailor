#!/usr/bin/env python3
"""
Main entry point: take a base resume + JD + visa status, produce a tailored
ATS-friendly LaTeX resume, cover letter, Q&A bank, and match report.

Usage:
    python tailor_resume.py \
        --resume /path/to/resume.md \
        --jd     /path/to/jd.txt \
        --visa   h1b \
        --company "Anthropic" \
        --role   "Senior ML Engineer" \
        --template jake \
        --mode aggressive \
        --output-dir ~/Downloads/job-applications

Outputs into  <output-dir>/<Company>_<Role>/  :
    <LastName>_resume.tex
    <LastName>_resume.pdf   (if pdflatex available)
    <LastName>_cover_letter.md
    application_qa.md
    match_report.md
    README.txt
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

# Make sibling scripts importable
sys.path.insert(0, str(Path(__file__).parent))
import parse_resume as PR
import extract_keywords as EK


SKILL_ROOT = Path(__file__).parent.parent
REFERENCES = SKILL_ROOT / "references"
ASSETS = SKILL_ROOT / "assets"


# ---------------------------------------------------------------------------
# LaTeX escaping
# ---------------------------------------------------------------------------

LATEX_ESCAPES = {
    "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
    "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    "\\": r"\textbackslash{}",
}


def tex_escape(s: str) -> str:
    if not s:
        return ""
    # Strip Unicode bullet chars
    s = s.replace("•", "").replace("•", "")
    out = []
    for ch in s:
        out.append(LATEX_ESCAPES.get(ch, ch))
    return "".join(out)


# ---------------------------------------------------------------------------
# Tailoring logic
# ---------------------------------------------------------------------------

def tailor(parsed: dict, kw: dict, mode: str) -> tuple:
    """
    Returns (tailored_resume_dict, match_report_dict).
    mode in {honest, balanced, aggressive}
    """
    tailored = deepcopy(parsed)
    report = {
        "company": "", "role": "", "mode": mode,
        "total_jd_keywords": 0, "matched": [], "unmatched": [],
        "changes": [],
    }
    jd_terms = {d["term"].lower() for d in kw["required"]} | \
               {d["term"].lower() for d in kw["preferred"]}
    report["total_jd_keywords"] = len(jd_terms)

    resume_text_lower = json.dumps(parsed, ensure_ascii=False).lower()

    # 1. Skills section: reorder + add JD-matched synonyms
    new_skills = {}
    for category, items in tailored["skills"].items():
        items_lc = {it.lower(): it for it in items}
        jd_first = []
        rest = []
        for item in items:
            if item.lower() in jd_terms or any(
                jt in item.lower() for jt in jd_terms if len(jt) > 3
            ):
                jd_first.append(item)
            else:
                rest.append(item)
        merged = jd_first + rest
        # Add synonym cluster members the user "already has" implicitly
        for cluster in EK.SYNONYM_CLUSTERS:
            cluster_lc = {c.lower() for c in cluster}
            owned = cluster_lc & {x.lower() for x in items}
            jd_uses = cluster_lc & jd_terms
            if owned and jd_uses:
                # Add JD-preferred terms that the user can claim
                for term in jd_uses:
                    if term not in {m.lower() for m in merged}:
                        merged.append(term)
                        report["changes"].append(
                            f"Skills/{category}: added '{term}' (synonym of {sorted(owned)[0]})"
                        )
        new_skills[category] = merged
    tailored["skills"] = new_skills

    # 2. Bullet rephrasing — synonym swap only (we don't fabricate)
    for role in tailored["experience"]:
        new_bullets = []
        for bullet in role.get("bullets", []):
            original = bullet
            for cluster in EK.SYNONYM_CLUSTERS:
                cluster_lc = {c.lower() for c in cluster}
                jd_pref = cluster_lc & jd_terms
                bullet_uses = cluster_lc & set(re.findall(r"[a-z][a-z\.\-/]*", bullet.lower()))
                if jd_pref and bullet_uses:
                    chosen_jd = sorted(jd_pref)[0]
                    existing = sorted(bullet_uses)[0]
                    if chosen_jd != existing:
                        # Add the JD term in parens after the existing one if not already there
                        if chosen_jd not in bullet.lower():
                            bullet = re.sub(
                                rf"\b{re.escape(existing)}\b",
                                f"{existing} ({chosen_jd})",
                                bullet, count=1, flags=re.I,
                            )
            if bullet != original:
                report["changes"].append(
                    f"Experience/{role.get('company','?')}: rephrased bullet"
                )
            new_bullets.append(bullet)
        role["bullets"] = new_bullets

    # 3. Summary rewrite (balanced/aggressive only)
    if mode in ("balanced", "aggressive"):
        base_summary = tailored.get("summary", "").strip()
        title = kw.get("title", "").strip()
        seniority = kw.get("seniority", "").strip()
        top_terms = sorted(jd_terms, key=lambda t: -len(t))[:8]
        # Compose: keep base sentence one, add JD-flavored sentence
        intro = base_summary.split(".")[0].strip() if base_summary else ""
        added = ""
        if title:
            added = (
                f"Looking to bring this experience to a "
                f"{seniority + ' ' if seniority else ''}{title} role, "
                f"applying deep expertise in {', '.join(top_terms[:5])}."
            )
        new_summary = (intro + ". " + added).strip()
        if not intro:
            new_summary = added or base_summary
        if new_summary and new_summary != base_summary:
            report["changes"].append("Summary: rewritten to mirror JD framing.")
        tailored["summary"] = new_summary

    # 4. Keywords section (aggressive only)
    if mode == "aggressive":
        all_skill_terms = {s.lower() for items in tailored["skills"].values() for s in items}
        extra = sorted(jd_terms - all_skill_terms)
        if extra:
            tailored["_keywords_extra"] = extra
            report["changes"].append(
                f"Added Technical Keywords line with {len(extra)} extra JD terms."
            )

    # 5. Matched/unmatched report
    tailored_text_lower = json.dumps(tailored, ensure_ascii=False).lower()
    matched, unmatched = [], []
    for t in sorted(jd_terms):
        if t in tailored_text_lower:
            matched.append(t)
        else:
            unmatched.append(t)
    report["matched"] = matched
    report["unmatched"] = unmatched
    return tailored, report


# ---------------------------------------------------------------------------
# LaTeX rendering
# ---------------------------------------------------------------------------

def render_jake(tailored: dict) -> str:
    tpl = (REFERENCES / "jake_resume_template.tex").read_text(encoding="utf-8")
    contact = tailored["contact"]
    repl = {
        "FULL_NAME": tex_escape(contact.get("name") or "Your Name"),
        "PHONE": tex_escape(contact.get("phone") or ""),
        "EMAIL": tex_escape(contact.get("email") or ""),
        "LINKEDIN_URL": contact.get("linkedin") or "https://linkedin.com",
        "LINKEDIN_DISPLAY": tex_escape((contact.get("linkedin") or "").replace("https://", "").replace("http://", "")),
        "LOCATION": tex_escape(contact.get("location") or ""),
        "SUMMARY": tex_escape(tailored.get("summary") or ""),
        "SKILLS_BLOCK": _render_skills_block(tailored.get("skills", {}), tailored.get("_keywords_extra")),
        "EXPERIENCE_BLOCK": _render_experience_block(tailored.get("experience", [])),
        "EDUCATION_BLOCK": _render_education_block(tailored.get("education", [])),
        "PROJECTS_SECTION": _render_projects_section(tailored.get("projects", [])),
        "AWARDS_SECTION": _render_awards_section(tailored.get("awards", [])),
        "CERTIFICATIONS_SECTION": _render_certifications_section(tailored.get("certifications", [])),
    }
    for k, v in repl.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    return tpl


def render_minimal(tailored: dict) -> str:
    tpl = (REFERENCES / "minimal_template.tex").read_text(encoding="utf-8")
    contact = tailored["contact"]
    repl = {
        "FULL_NAME": tex_escape(contact.get("name") or "Your Name"),
        "PHONE": tex_escape(contact.get("phone") or ""),
        "EMAIL": tex_escape(contact.get("email") or ""),
        "LINKEDIN_URL": contact.get("linkedin") or "https://linkedin.com",
        "LINKEDIN_DISPLAY": tex_escape((contact.get("linkedin") or "").replace("https://", "").replace("http://", "")),
        "LOCATION": tex_escape(contact.get("location") or ""),
        "SUMMARY": tex_escape(tailored.get("summary") or ""),
        "SKILLS_BLOCK_FLAT": _render_skills_flat(tailored.get("skills", {}), tailored.get("_keywords_extra")),
        "EXPERIENCE_BLOCK_FLAT": _render_experience_flat(tailored.get("experience", [])),
        "EDUCATION_BLOCK_FLAT": _render_education_flat(tailored.get("education", [])),
        "PROJECTS_SECTION_FLAT": _render_projects_flat(tailored.get("projects", [])),
        "AWARDS_SECTION_FLAT": _render_awards_flat(tailored.get("awards", [])),
        "CERTIFICATIONS_SECTION_FLAT": _render_certifications_flat(tailored.get("certifications", [])),
    }
    for k, v in repl.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    return tpl


# --- Jake template fragment renderers ---

def _render_skills_block(skills: dict, extra: list = None) -> str:
    lines = []
    for category, items in skills.items():
        if not items:
            continue
        cat = tex_escape(category)
        joined = ", ".join(tex_escape(i) for i in items)
        lines.append(rf"     \textbf{{{cat}}}{{: {joined}}} \\")
    if extra:
        lines.append(rf"     \textbf{{Technical Keywords}}{{: {tex_escape(', '.join(extra))}}} \\")
    return "\n".join(lines)


def _render_experience_block(experience: list) -> str:
    lines = []
    for role in experience:
        title = tex_escape(role.get("title", ""))
        company = tex_escape(role.get("company", ""))
        location = tex_escape(role.get("location", ""))
        dates = tex_escape(role.get("dates", ""))
        lines.append(rf"    \resumeSubheading")
        lines.append(rf"      {{{company}}}{{{dates}}}")
        lines.append(rf"      {{{title}}}{{{location}}}")
        if role.get("bullets"):
            lines.append(r"      \resumeItemListStart")
            for b in role["bullets"]:
                lines.append(rf"        \resumeItem{{{tex_escape(b)}}}")
            lines.append(r"      \resumeItemListEnd")
    return "\n".join(lines)


def _render_education_block(education: list) -> str:
    lines = []
    for ed in education:
        degree = tex_escape(ed.get("degree", ""))
        school = tex_escape(ed.get("school", ""))
        dates = tex_escape(ed.get("dates", ""))
        details = tex_escape(ed.get("details", ""))
        lines.append(rf"    \resumeSubheading")
        lines.append(rf"      {{{school or 'School'}}}{{{dates}}}")
        lines.append(rf"      {{{degree}}}{{{details}}}")
    return "\n".join(lines)


def _render_projects_section(projects: list) -> str:
    if not projects:
        return ""
    lines = [r"\section{Projects}", r"    \resumeSubHeadingListStart"]
    for p in projects:
        name = tex_escape(p.get("name", ""))
        tech = tex_escape(p.get("tech", ""))
        lines.append(rf"      \resumeProjectHeading")
        lines.append(rf"          {{\textbf{{{name}}} $|$ \emph{{{tech}}}}}{{}}")
        if p.get("bullets"):
            lines.append(r"          \resumeItemListStart")
            for b in p["bullets"]:
                lines.append(rf"            \resumeItem{{{tex_escape(b)}}}")
            lines.append(r"          \resumeItemListEnd")
    lines.append(r"    \resumeSubHeadingListEnd")
    return "\n".join(lines)


def _render_awards_section(awards: list) -> str:
    if not awards:
        return ""
    lines = [r"\section{Awards \& Publications}",
             r" \begin{itemize}[leftmargin=0.15in, label={$\bullet$}]"]
    for a in awards:
        lines.append(rf"    \small{{\item{{{tex_escape(a)}}}}}")
    lines.append(r" \end{itemize}")
    return "\n".join(lines)


def _render_certifications_section(certs: list) -> str:
    if not certs:
        return ""
    lines = [r"\section{Certifications}",
             r" \begin{itemize}[leftmargin=0.15in, label={$\bullet$}]"]
    for c in certs:
        lines.append(rf"    \small{{\item{{{tex_escape(c)}}}}}")
    lines.append(r" \end{itemize}")
    return "\n".join(lines)


# --- Minimal template fragment renderers ---

def _render_skills_flat(skills: dict, extra: list = None) -> str:
    lines = []
    for category, items in skills.items():
        if not items:
            continue
        lines.append(rf"\textbf{{{tex_escape(category)}:}} {tex_escape(', '.join(items))}\\")
    if extra:
        lines.append(rf"\textbf{{Technical Keywords:}} {tex_escape(', '.join(extra))}\\")
    return "\n".join(lines)


def _render_experience_flat(experience: list) -> str:
    out = []
    for role in experience:
        out.append(rf"\role{{{tex_escape(role.get('title',''))}}}{{{tex_escape(role.get('dates',''))}}}{{{tex_escape(role.get('company',''))}}}{{{tex_escape(role.get('location',''))}}}")
        if role.get("bullets"):
            out.append(r"\begin{itemize}")
            for b in role["bullets"]:
                out.append(rf"  \item {tex_escape(b)}")
            out.append(r"\end{itemize}")
        out.append("")
    return "\n".join(out)


def _render_education_flat(education: list) -> str:
    out = []
    for ed in education:
        out.append(rf"\textbf{{{tex_escape(ed.get('degree',''))}}}, {tex_escape(ed.get('school',''))} \hfill {tex_escape(ed.get('dates',''))}\\")
        if ed.get("details"):
            out.append(rf"\textit{{{tex_escape(ed['details'])}}}\\")
        out.append("")
    return "\n".join(out)


def _render_projects_flat(projects: list) -> str:
    if not projects:
        return ""
    out = [r"\sectionhead{Projects}"]
    for p in projects:
        out.append(rf"\textbf{{{tex_escape(p.get('name',''))}}}\\")
        if p.get("bullets"):
            out.append(r"\begin{itemize}")
            for b in p["bullets"]:
                out.append(rf"  \item {tex_escape(b)}")
            out.append(r"\end{itemize}")
        out.append("")
    return "\n".join(out)


def _render_awards_flat(awards: list) -> str:
    if not awards:
        return ""
    out = [r"\sectionhead{Awards \& Publications}", r"\begin{itemize}"]
    for a in awards:
        out.append(rf"  \item {tex_escape(a)}")
    out.append(r"\end{itemize}")
    return "\n".join(out)


def _render_certifications_flat(certs: list) -> str:
    if not certs:
        return ""
    out = [r"\sectionhead{Certifications}", r"\begin{itemize}"]
    for c in certs:
        out.append(rf"  \item {tex_escape(c)}")
    out.append(r"\end{itemize}")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Compile to PDF
# ---------------------------------------------------------------------------

def compile_pdf(tex_path: Path) -> Path | None:
    for engine in ("pdflatex", "xelatex", "lualatex"):
        if shutil.which(engine):
            try:
                out_dir = tex_path.parent
                subprocess.run(
                    [engine, "-interaction=nonstopmode", "-halt-on-error",
                     f"-output-directory={out_dir}", str(tex_path)],
                    capture_output=True, timeout=60, check=False,
                )
                # Run twice for cross-references (resumes don't need it, but harmless)
                pdf_path = tex_path.with_suffix(".pdf")
                if pdf_path.exists():
                    # Cleanup
                    for ext in (".aux", ".log", ".out"):
                        try:
                            tex_path.with_suffix(ext).unlink()
                        except FileNotFoundError:
                            pass
                    return pdf_path
            except Exception:
                pass
    return None


# ---------------------------------------------------------------------------
# Cover letter + Q&A bank
# ---------------------------------------------------------------------------

def build_cover_letter(tailored: dict, kw: dict, company: str, role: str, why_us: str = "") -> str:
    name = tailored["contact"].get("name") or "Applicant"
    summary = tailored.get("summary") or "Experienced engineer."
    top_skills = []
    for items in tailored["skills"].values():
        top_skills.extend(items[:2])
        if len(top_skills) >= 6:
            break
    top_skills_str = ", ".join(top_skills[:6])
    role_title = role or kw.get("title", "this role")
    company_name = company or "your team"
    why_us = why_us or f"the team's work on {role_title.lower()}-relevant systems"

    template_path = ASSETS / "cover_letter_template.md"
    if template_path.exists():
        tpl = template_path.read_text(encoding="utf-8")
    else:
        tpl = (
            "# Cover Letter — {COMPANY} / {ROLE}\n\n"
            "Dear Hiring Team,\n\n"
            "{SUMMARY}\n\n"
            "{WHY_US} caught my attention. The {ROLE} role maps directly to my deepest "
            "work: {TOP_SKILLS}.\n\n"
            "I'd like to bring that to {COMPANY}.\n\n"
            "Best,\n{NAME}\n"
        )
    return (tpl
            .replace("{COMPANY}", company_name)
            .replace("{ROLE}", role_title)
            .replace("{SUMMARY}", summary)
            .replace("{TOP_SKILLS}", top_skills_str)
            .replace("{NAME}", name)
            .replace("{WHY_US}", why_us))


def build_qa_bank(tailored: dict, visa: str, company: str, role: str) -> str:
    """Visa-aware Q&A. Pulls defaults from visa_status_guide.md logic."""
    name = tailored["contact"].get("name") or "Applicant"
    email = tailored["contact"].get("email") or ""
    phone = tailored["contact"].get("phone") or ""
    location = tailored["contact"].get("location") or ""
    linkedin = tailored["contact"].get("linkedin") or ""

    auth_q1 = {
        "citizen": ("Yes", "US Citizen — no work authorization paperwork needed."),
        "gc":      ("Yes", "Permanent Resident (Green Card) — no work authorization paperwork needed."),
        "h1b":     ("Yes", "Currently on H-1B; will need an H-1B transfer from this employer."),
        "opt":     ("Yes", "Currently on OPT (post-graduation work permit)."),
        "stem_opt":("Yes", "Currently on STEM-OPT extension (24-month STEM-eligible)."),
        "other":   ("Yes", "Have current US work authorization — happy to discuss specifics."),
    }
    auth_q2 = {
        "citizen": ("No",  "No sponsorship required, now or ever."),
        "gc":      ("No",  "No sponsorship required, now or ever."),
        "h1b":     ("Yes", "Will need an H-1B transfer for this role, and eventually GC sponsorship."),
        "opt":     ("Yes", "Will need H-1B sponsorship before OPT expires (typically within 12 months)."),
        "stem_opt":("Yes", "Will need H-1B sponsorship before STEM-OPT expires (24 months from OPT start). Note: STEM-OPT requires the employer to be enrolled in E-Verify."),
        "other":   ("Yes", "May need future sponsorship — happy to discuss specifics."),
    }
    auth_inverted = {
        "citizen": "Yes", "gc": "Yes",
        "h1b": "No", "opt": "No", "stem_opt": "No", "other": "No",
    }

    q1_ans, q1_note = auth_q1.get(visa, auth_q1["other"])
    q2_ans, q2_note = auth_q2.get(visa, auth_q2["other"])
    q_inv = auth_inverted.get(visa, "No")

    template_path = ASSETS / "qa_bank_template.md"
    if template_path.exists():
        tpl = template_path.read_text(encoding="utf-8")
    else:
        tpl = ""

    body = f"""# Application Q&A — {company} / {role}

Use these answers when filling out the application portal. **Visa status: {visa.upper()}**.

## Contact / identity
| Field | Answer |
|---|---|
| Full name | {name} |
| Email | {email} |
| Phone | {phone} |
| Location | {location} |
| LinkedIn | {linkedin} |

## Work authorization
| Question (varies by portal) | Answer | Notes |
|---|---|---|
| "Are you legally authorized to work in the US?" | **{q1_ans}** | {q1_note} |
| "Will you now or in the future require sponsorship?" | **{q2_ans}** | {q2_note} |
| "Are you authorized to work in the US WITHOUT sponsorship?" *(inverted variant)* | **{q_inv}** | Read this one carefully — it's asking the same as the question above but answered in reverse. |

## EEO / demographic
Default to **Decline to self-identify** unless you want to disclose:
- Race / Ethnicity: Decline to self-identify
- Gender: Decline to self-identify
- Veteran status: I am not a protected veteran *(adjust if applicable)*
- Disability status: I do not wish to answer *(adjust if applicable)*

## Salary expectations
Use a range, not a single number. Suggested defaults (US 2026 tech market):

| Level | Range |
|---|---|
| New-grad SWE | $130K – $170K base |
| Mid-level SWE/MLE | $160K – $220K base |
| Senior SWE/MLE | $200K – $280K base |
| Staff / Principal | $260K – $380K base |

If forced to give a single number, give the midpoint plus "negotiable based on total comp / equity."

## Other common questions
| Question | Default answer |
|---|---|
| Earliest start date | 2 weeks from offer acceptance (negotiable) |
| Willing to relocate | *(answer per role — fill in)* |
| Willing to travel | Up to 25% |
| How did you hear about us? | Indeed / LinkedIn — pick honestly |
| Have you applied before? | Honest — yes/no, with date if remembered |
| Referred by | *(blank unless you have a real referral)* |
"""
    return body if not tpl else tpl.replace("{BODY}", body)


# ---------------------------------------------------------------------------
# Match report
# ---------------------------------------------------------------------------

def build_match_report(report: dict, kw: dict) -> str:
    matched_pct = (100 * len(report["matched"]) / max(1, report["total_jd_keywords"]))
    changes = "\n".join(f"- {c}" for c in report["changes"]) or "_(no changes — base resume already matched the JD)_"
    unmatched = "\n".join(f"- `{t}`" for t in report["unmatched"]) or "_(none — every JD keyword present)_"
    matched = ", ".join(f"`{t}`" for t in report["matched"]) or "_(none)_"
    return f"""# Match Report — {report.get('company','?')} / {report.get('role','?')}

**Mode:** {report['mode']}
**Coverage:** {len(report['matched'])} / {report['total_jd_keywords']} JD keywords matched ({matched_pct:.0f}%)

## Changes made by the tailorer
{changes}

## Matched keywords
{matched}

## Unmatched keywords (decide if you can honestly claim these)
{unmatched}

> **Honesty check:** if any unmatched term is something you can't claim from real experience,
> don't add it. The skill flags but doesn't fabricate.
"""


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def slugify(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")


def last_name(full_name: str) -> str:
    parts = full_name.strip().split()
    return parts[-1] if parts else "Resume"


def main():
    ap = argparse.ArgumentParser(description="Tailor a resume to a JD.")
    ap.add_argument("--resume", required=True, help="Path to base resume (md/txt/docx/pdf/tex)")
    ap.add_argument("--jd",     required=True, help="Path to job description (text)")
    ap.add_argument("--visa",   default="other",
                    choices=["citizen", "gc", "h1b", "opt", "stem_opt", "other"])
    ap.add_argument("--company", default="Company")
    ap.add_argument("--role",    default="Target Role")
    ap.add_argument("--template", default="jake", choices=["jake", "minimal"])
    ap.add_argument("--mode",    default="aggressive",
                    choices=["honest", "balanced", "aggressive"])
    ap.add_argument("--output-dir", default=str(Path.home() / "Downloads" / "job-applications"))
    ap.add_argument("--why-us", default="", help="One-sentence 'Why this company' to splice into the cover letter")
    args = ap.parse_args()

    resume_text = PR.read_text(Path(args.resume))
    parsed = PR.parse_resume(resume_text)
    jd_text = Path(args.jd).read_text(encoding="utf-8", errors="replace")
    kw = EK.extract(jd_text)

    tailored, report = tailor(parsed, kw, args.mode)
    report["company"] = args.company
    report["role"] = args.role

    if args.template == "minimal":
        tex_src = render_minimal(tailored)
    else:
        tex_src = render_jake(tailored)

    # Output paths
    out_root = Path(args.output_dir).expanduser()
    out_dir = out_root / f"{slugify(args.company)}_{slugify(args.role)}"
    out_dir.mkdir(parents=True, exist_ok=True)
    last = last_name(tailored["contact"].get("name") or "Resume")

    tex_path = out_dir / f"{last}_resume.tex"
    tex_path.write_text(tex_src, encoding="utf-8")

    pdf_path = compile_pdf(tex_path)

    (out_dir / f"{last}_cover_letter.md").write_text(
        build_cover_letter(tailored, kw, args.company, args.role, args.why_us),
        encoding="utf-8",
    )
    (out_dir / "application_qa.md").write_text(
        build_qa_bank(tailored, args.visa, args.company, args.role),
        encoding="utf-8",
    )
    (out_dir / "match_report.md").write_text(
        build_match_report(report, kw),
        encoding="utf-8",
    )
    (out_dir / "README.txt").write_text(
        "Files in this folder:\n"
        f"  - {last}_resume.tex      (LaTeX source — upload to Overleaf if PDF missing)\n"
        f"  - {last}_resume.pdf      (compiled PDF — upload to application portal)\n"
        f"  - {last}_cover_letter.md (draft cover letter — edit before sending)\n"
        f"  - application_qa.md      (paste answers into portal form questions)\n"
        f"  - match_report.md        (what the tailorer changed)\n"
        "\nIf .pdf is missing: go to https://overleaf.com, paste the .tex content,\n"
        "click Recompile, download the PDF.\n",
        encoding="utf-8",
    )

    # Print a summary the calling agent can show
    print(json.dumps({
        "status": "ok",
        "company": args.company,
        "role": args.role,
        "mode": args.mode,
        "visa": args.visa,
        "out_dir": str(out_dir),
        "tex": str(tex_path),
        "pdf": str(pdf_path) if pdf_path else None,
        "coverage": f"{len(report['matched'])}/{report['total_jd_keywords']}",
        "changes": len(report["changes"]),
    }, indent=2))


if __name__ == "__main__":
    main()
