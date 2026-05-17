# Install guide

The skill is installable in three ways depending on what you want to do.

## 1. Use it as a Claude skill (most users)

You need [Claude Code](https://docs.claude.com/en/docs/claude-code) (CLI), [Cowork](https://claude.ai) (desktop app), or another Claude client that supports skills.

### From a packaged `.skill` file

1. Download `ats-resume-tailor.skill` from [Releases](../../releases) (or build it yourself, see below).
2. **Claude Code**: drop the file into `~/.config/claude/skills/` (Linux/macOS) or `%APPDATA%\Claude\skills\` (Windows), or use the in-app skill manager.
3. **Cowork**: open settings → Skills → "Install from file."
4. Restart Claude.

Verify by asking Claude: "What skills do I have installed?" — you should see `ats-resume-tailor`.

### From source (no packaging)

If you want to edit while you use:

```bash
git clone https://github.com/<your-username>/ats-resume-tailor.git
cd ats-resume-tailor

# Linux/macOS
ln -s "$(pwd)" ~/.config/claude/skills/ats-resume-tailor

# Windows (PowerShell as admin)
New-Item -ItemType SymbolicLink -Path "$env:APPDATA\Claude\skills\ats-resume-tailor" -Target (Get-Location)
```

Any edits you make to `SKILL.md`, the references, or scripts take effect on the next Claude invocation — no rebuild needed.

## 2. Run the scripts directly (no Claude required)

The scripts are pure Python + bash. You don't strictly need a Claude client.

```bash
git clone https://github.com/<your-username>/ats-resume-tailor.git
cd ats-resume-tailor

# Test against the bundled example
python scripts/tailor_resume.py \
  --resume examples/inputs/01_h1b_principal_resume.md \
  --jd     examples/inputs/01_h1b_principal_jd.txt \
  --visa   h1b \
  --company "Anthropic" \
  --role   "Senior ML Engineer"
```

Output goes to `~/Downloads/job-applications/Anthropic_Senior-ML-Engineer/`.

## 3. Build a fresh `.skill` package for distribution

If you've forked and customized, package your version with [`skill-creator`](https://github.com/anthropics/skills/tree/main/skill-creator):

```bash
# Install skill-creator into your Claude
# (one-time setup)

cd ats-resume-tailor
python -m scripts.package_skill ./
# Produces ats-resume-tailor.skill in the current directory.
```

Or zip manually:

```bash
zip -r ats-resume-tailor.skill SKILL.md references/ scripts/ assets/ -x '*/__pycache__/*'
```

## System dependencies

The skill is designed to work without these but produces nicer output with them:

| Dependency | Why | Install (macOS) | Install (Linux) |
|---|---|---|---|
| **LaTeX** (`pdflatex`, `xelatex`, or `lualatex`) | Compile `.tex` → `.pdf` locally | `brew install --cask mactex-no-gui` | `apt-get install texlive-latex-extra` |
| **python-docx** | Read `.docx` resumes | auto-installed on first use | auto-installed on first use |
| **pdfplumber** | Read `.pdf` resumes | auto-installed on first use | auto-installed on first use |
| **weasyprint** | Alternate PDF rendering path | auto-installed if needed | auto-installed if needed |

If LaTeX isn't installed, the skill produces a `.tex` file and writes a `README.txt` instructing the user to upload it to [overleaf.com](https://overleaf.com) for one-click PDF rendering. No deal-breaker.

## Verifying the install

```bash
# From the repo root
python scripts/tailor_resume.py --help
```

If you see the usage banner, scripts work. If you also have LaTeX installed:

```bash
python scripts/tailor_resume.py \
  --resume examples/inputs/02_opt_newgrad_resume.md \
  --jd     examples/inputs/02_opt_newgrad_jd.txt \
  --visa   opt \
  --company "Google" \
  --role   "SWE EIC" \
  --output-dir /tmp/install-test

ls /tmp/install-test/Google_SWE-EIC/
```

You should see a `.tex`, `.pdf`, two `.md` files, and a README.

## Troubleshooting

**"No module named 'docx'"**: the auto-install failed. Run `pip install python-docx --break-system-packages` manually.

**"pdflatex: command not found" but PDF still missing**: install a LaTeX distribution (see system dependencies above). The skill will fall back to writing just `.tex` and a Overleaf-upload note.

**PDF compiled but skill reports `"pdf": null` in stdout**: known cosmetic bug in v0.1 — the PDF is on disk anyway. Check `~/Downloads/job-applications/<Company>_<Role>/`. Fix scheduled for v0.2.

**Skill doesn't trigger when I ask Claude**: confirm install with `ls ~/.config/claude/skills/ats-resume-tailor`. Try a more explicit prompt: "Use the ats-resume-tailor skill to tailor my resume for…"
