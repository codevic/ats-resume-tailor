#!/usr/bin/env python3
"""
Parse a base resume from various input formats into a structured dict.

Supported inputs:
  - .md / .txt — markdown or plain text (uses heading-based section detection)
  - .docx — extracted via python-docx (auto-installs if needed)
  - .pdf — extracted via pdfplumber (auto-installs if needed)
  - .tex — naive LaTeX text extraction (sufficient for resumes)

Output structure (JSON):
{
  "contact": {"name": ..., "email": ..., "phone": ..., "linkedin": ..., "location": ...},
  "summary": "...",
  "skills": {"category_name": ["skill", ...], ...},
  "experience": [{"title": ..., "company": ..., "location": ..., "dates": ..., "bullets": [...]}, ...],
  "education": [{"degree": ..., "school": ..., "dates": ..., "details": "..."}, ...],
  "projects": [{"name": ..., "tech": ..., "bullets": [...]}],
  "awards": ["..."],
  "certifications": ["..."],
  "raw_text": "..."  # full text, for keyword cross-referencing
}

Heuristic — the parser is deliberately tolerant. If a section is missing it
returns an empty list/string rather than crashing.
"""

import argparse
import json
import re
import sys
import subprocess
from pathlib import Path


def _ensure(pkg, mod=None):
    """Install a pip package if its import fails."""
    mod = mod or pkg
    try:
        __import__(mod)
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet",
                               "--break-system-packages", pkg],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def read_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="replace")
    if ext == ".docx":
        _ensure("python-docx", "docx")
        from docx import Document
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)
    if ext == ".pdf":
        _ensure("pdfplumber")
        import pdfplumber
        with pdfplumber.open(str(path)) as pdf:
            return "\n".join((p.extract_text() or "") for p in pdf.pages)
    if ext == ".tex":
        text = path.read_text(encoding="utf-8", errors="replace")
        # Strip common LaTeX commands to recover prose
        text = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?(\{[^}]*\})?", " ", text)
        text = re.sub(r"[\{\}]", " ", text)
        return text
    raise ValueError(f"Unsupported file type: {ext}")


# ---------------------------------------------------------------------------
# Section detection
# ---------------------------------------------------------------------------

SECTION_HEADERS = {
    "summary": ["summary", "professional summary", "profile", "about me", "objective"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack"],
    "experience": ["experience", "work experience", "work history", "employment",
                   "professional experience", "career"],
    "education": ["education", "academic background"],
    "projects": ["projects", "side projects", "personal projects", "selected projects"],
    "awards": ["awards", "honors", "achievements", "publications", "patents",
               "publications, patents & awards", "publications, patents and awards"],
    "certifications": ["certifications", "certificates", "licenses"],
    "leadership": ["leadership", "leadership experience", "volunteering"],
}


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()


def _classify_header(line: str):
    norm = _norm(line)
    for section, variants in SECTION_HEADERS.items():
        if norm in variants:
            return section
    return None


def split_sections(text: str) -> dict:
    """Walk lines top-to-bottom, attribute each line to a section."""
    sections = {k: [] for k in SECTION_HEADERS}
    sections["_header"] = []
    current = "_header"
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line:
            sections[current].append(line)
            continue
        # Heading detection: short line, mostly alpha, matches a known heading
        stripped = re.sub(r"^[#*\s\-\=]+|[#*\s\-\=]+$", "", line).strip()
        if len(stripped) <= 50:
            hit = _classify_header(stripped)
            if hit:
                current = hit
                continue
        sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


# ---------------------------------------------------------------------------
# Contact extraction
# ---------------------------------------------------------------------------

EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w.-]+\.\w+\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s\-.])?\(?\d{3}\)?[\s\-.]\d{3}[\s\-.]\d{4}")
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-_/]+", re.I)
LOCATION_RE = re.compile(r"\b([A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+)*),\s*([A-Z]{2})\b(?:\s*\d{5})?")


def extract_contact(header: str, full_text: str) -> dict:
    # Name = the first non-empty line of the header section that's mostly letters
    name = ""
    for line in header.splitlines():
        line = re.sub(r"^[#*\s\-]+|[#*\s\-]+$", "", line).strip()
        if line and re.match(r"^[A-Z][A-Za-z\.\-\s']{2,60}$", line):
            name = line
            break
    if not name:
        # Fallback: look at first 5 lines
        for line in full_text.splitlines()[:5]:
            line = line.strip()
            if line and re.match(r"^[A-Z][A-Za-z\.\-\s']{2,60}$", line):
                name = line
                break

    email_m = EMAIL_RE.search(header) or EMAIL_RE.search(full_text)
    phone_m = PHONE_RE.search(header) or PHONE_RE.search(full_text)
    linkedin_m = LINKEDIN_RE.search(header) or LINKEDIN_RE.search(full_text)
    location_m = LOCATION_RE.search(header) or LOCATION_RE.search(full_text)

    linkedin = linkedin_m.group(0) if linkedin_m else ""
    if linkedin and not linkedin.startswith("http"):
        linkedin = "https://" + linkedin

    return {
        "name": name,
        "email": email_m.group(0) if email_m else "",
        "phone": phone_m.group(0).strip() if phone_m else "",
        "linkedin": linkedin,
        "location": f"{location_m.group(1)}, {location_m.group(2)}" if location_m else "",
    }


# ---------------------------------------------------------------------------
# Skills extraction
# ---------------------------------------------------------------------------

def parse_skills(block: str) -> dict:
    """
    Skills section formats vary widely. Accept:
      Languages: Python, Java, ...
      - Languages: Python, Java
      * **Languages**: Python, Java
      Just a plain comma-separated list
    """
    out = {}
    if not block:
        return out
    for raw in block.splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^[#*\-\s•]+", "", line)
        # Try to split "Category: items"
        m = re.match(r"\*?\*?([A-Za-z][A-Za-z &/]+?)\*?\*?\s*[:\-]\s*(.+)$", line)
        if m:
            category = m.group(1).strip()
            items = [s.strip() for s in re.split(r"[,;|/]", m.group(2)) if s.strip()]
            out.setdefault(category, []).extend(items)
        else:
            # Unstructured list — accumulate under "General"
            items = [s.strip() for s in re.split(r"[,;|]", line) if s.strip()]
            if items:
                out.setdefault("General", []).extend(items)
    # Dedupe
    for k in out:
        seen = set()
        out[k] = [s for s in out[k] if not (s.lower() in seen or seen.add(s.lower()))]
    return out


# ---------------------------------------------------------------------------
# Experience extraction
# ---------------------------------------------------------------------------

DATE_RE = re.compile(r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4})"
                     r"\s*[-–to]+\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}"
                     r"|Present|Current)", re.I)
DATE_LOOSE_RE = re.compile(r"(\d{1,2}/\d{4}|\d{4})\s*[-–to]+\s*(\d{1,2}/\d{4}|\d{4}|Present|Current)", re.I)


def parse_experience(block: str) -> list:
    if not block:
        return []
    entries = []
    # Split by blank lines or by lines that look like new role headers
    current = None
    for raw in block.splitlines():
        line = raw.rstrip()
        if not line.strip():
            if current is not None:
                entries.append(current)
                current = None
            continue
        line_clean = re.sub(r"^[#*\s\-]+", "", line).strip()
        # Detect a role header line: contains a date range or a Title-at-Company pattern
        date_m = DATE_RE.search(line) or DATE_LOOSE_RE.search(line)
        looks_like_header = (
            date_m
            or re.search(r"\b(at|@|—|–|\|)\b", line_clean)
            or (line_clean and line_clean[0].isupper() and len(line_clean.split()) <= 12
                and not line_clean.startswith(("*", "-", "•")))
        )
        bullet_m = re.match(r"^\s*[\*\-\+•]\s+(.+)$", line)

        if bullet_m and current is not None:
            current.setdefault("bullets", []).append(bullet_m.group(1).strip())
        elif looks_like_header and bullet_m is None:
            # New role
            if current is not None:
                entries.append(current)
            current = _parse_role_header(line_clean)
        else:
            # Detail line — append to most recent bullet or summary
            if current is not None:
                if current.get("bullets"):
                    current["bullets"][-1] += " " + line_clean
                else:
                    current.setdefault("subhead", "")
                    current["subhead"] += " " + line_clean
    if current is not None:
        entries.append(current)
    return [e for e in entries if e.get("title") or e.get("company")]


def _parse_role_header(line: str) -> dict:
    out = {"title": "", "company": "", "location": "", "dates": "", "bullets": []}
    date_m = DATE_RE.search(line) or DATE_LOOSE_RE.search(line)
    if date_m:
        out["dates"] = date_m.group(0).strip()
        line = line.replace(date_m.group(0), "").strip(" -|·–—,")
    # Try "Title — Company, Location" or "Title | Company | Location"
    sep_split = re.split(r"\s*[—–\-\|@]\s*|\s+at\s+", line, maxsplit=2)
    parts = [p.strip(" ,") for p in sep_split if p.strip()]
    if len(parts) >= 1:
        out["title"] = parts[0]
    if len(parts) >= 2:
        out["company"] = parts[1]
    if len(parts) >= 3:
        out["location"] = parts[2]
    return out


# ---------------------------------------------------------------------------
# Education extraction
# ---------------------------------------------------------------------------

def parse_education(block: str) -> list:
    if not block:
        return []
    out = []
    current = None
    for raw in block.splitlines():
        line = raw.strip(" *-#")
        if not line:
            if current:
                out.append(current); current = None
            continue
        # Header: contains a degree word
        if re.search(r"\b(Bachelor|Master|Ph\.?D|B\.?S|M\.?S|B\.?A|M\.?A|BTech|MTech|BE\b|ME\b)\b", line, re.I):
            if current:
                out.append(current)
            current = {"degree": line, "school": "", "dates": "", "details": ""}
        elif current is not None and not current["school"]:
            current["school"] = line
        elif current is not None:
            current["details"] += (" " if current["details"] else "") + line
    if current:
        out.append(current)
    return out


# ---------------------------------------------------------------------------
# Projects, awards, certifications
# ---------------------------------------------------------------------------

def parse_bullet_list(block: str) -> list:
    if not block:
        return []
    items = []
    for raw in block.splitlines():
        line = re.sub(r"^[\*\-\+•\s]+", "", raw.strip())
        if line:
            items.append(line)
    return items


def parse_projects(block: str) -> list:
    """Projects are heterogeneous; return as named-with-bullets if possible, else flat."""
    if not block:
        return []
    out = []
    current = None
    for raw in block.splitlines():
        line = raw.rstrip()
        if not line.strip():
            if current:
                out.append(current); current = None
            continue
        bullet = re.match(r"^\s*[\*\-\+•]\s+(.+)$", line)
        if bullet and current is not None:
            current["bullets"].append(bullet.group(1).strip())
        else:
            if current:
                out.append(current)
            stripped = re.sub(r"^[#*\s\-]+", "", line).strip()
            current = {"name": stripped.split("—")[0].split("|")[0].strip(),
                       "tech": "",
                       "bullets": []}
    if current:
        out.append(current)
    return out


# ---------------------------------------------------------------------------
# Main parse
# ---------------------------------------------------------------------------

def parse_resume(text: str) -> dict:
    sections = split_sections(text)
    contact = extract_contact(sections.get("_header", ""), text)
    return {
        "contact": contact,
        "summary": sections.get("summary", "").strip(),
        "skills": parse_skills(sections.get("skills", "")),
        "experience": parse_experience(sections.get("experience", "")),
        "education": parse_education(sections.get("education", "")),
        "projects": parse_projects(sections.get("projects", "")),
        "awards": parse_bullet_list(sections.get("awards", "")),
        "certifications": parse_bullet_list(sections.get("certifications", "")),
        "raw_text": text,
    }


def main():
    ap = argparse.ArgumentParser(description="Parse a resume into structured JSON.")
    ap.add_argument("input", help="Path to resume file (.md, .txt, .docx, .pdf, .tex)")
    ap.add_argument("--out", help="Output JSON path (stdout if omitted)")
    args = ap.parse_args()

    text = read_text(Path(args.input))
    parsed = parse_resume(text)

    out_json = json.dumps(parsed, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(out_json, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(out_json)


if __name__ == "__main__":
    main()
