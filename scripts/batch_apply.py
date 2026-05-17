#!/usr/bin/env python3
"""
Batch mode: take one resume + a list of jobs, produce a tailored packet for each.

Input jobs file: JSON array, or CSV with columns (company, role, jd, why_us?, template?, mode?).

JSON shape:
[
  {
    "company": "Anthropic",
    "role": "Senior ML Engineer",
    "jd": "path/to/jd.txt"   OR   "Job description text inline...",
    "why_us": "optional one-sentence why-us snippet",
    "template": "jake",      // optional, default jake
    "mode": "aggressive"     // optional, default aggressive
  },
  ...
]

Writes packets into <output-dir>/<Company>_<Role>/  (same as tailor_resume.py)
and a top-level manifest at <output-dir>/manifest.md.
"""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).parent


def load_jobs(path: Path) -> list:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    if path.suffix.lower() == ".csv":
        rows = []
        with path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append({k.strip(): (v or "").strip() for k, v in row.items()})
        return rows
    raise ValueError(f"Unsupported jobs file format: {path.suffix}")


def resolve_jd(value: str, scratch_dir: Path, idx: int) -> str:
    """If 'jd' is a path, return it. If it's inline text, write to scratch and return path."""
    candidate = Path(value)
    if value and len(value) < 400 and candidate.exists():
        return str(candidate)
    # Inline text — save to scratch
    tmp = scratch_dir / f"jd_{idx}.txt"
    tmp.write_text(value, encoding="utf-8")
    return str(tmp)


def main():
    ap = argparse.ArgumentParser(description="Batch-tailor a resume to many JDs.")
    ap.add_argument("--resume", required=True, help="Path to base resume")
    ap.add_argument("--jobs",   required=True, help="Path to jobs JSON/CSV")
    ap.add_argument("--visa",   default="other",
                    choices=["citizen", "gc", "h1b", "opt", "stem_opt", "other"])
    ap.add_argument("--template", default="jake", choices=["jake", "minimal"])
    ap.add_argument("--mode",     default="aggressive",
                    choices=["honest", "balanced", "aggressive"])
    ap.add_argument("--output-dir",
                    default=str(Path.home() / "Downloads" / "job-applications"))
    args = ap.parse_args()

    jobs = load_jobs(Path(args.jobs))
    out_root = Path(args.output_dir).expanduser()
    out_root.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="ats-jds-"))

    results = []
    for i, job in enumerate(jobs):
        company = job.get("company", f"Company{i+1}")
        role = job.get("role", "Role")
        why_us = job.get("why_us", "")
        template = job.get("template", args.template)
        mode = job.get("mode", args.mode)
        jd_value = job.get("jd", "")
        if not jd_value:
            print(f"[skip] {company} / {role}: no jd provided", file=sys.stderr)
            results.append({"company": company, "role": role, "status": "skipped — no jd"})
            continue
        jd_path = resolve_jd(jd_value, scratch, i)

        cmd = [
            sys.executable, str(HERE / "tailor_resume.py"),
            "--resume", args.resume, "--jd", jd_path,
            "--visa", args.visa, "--company", company, "--role", role,
            "--template", template, "--mode", mode,
            "--output-dir", str(out_root),
        ]
        if why_us:
            cmd += ["--why-us", why_us]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            if proc.returncode == 0:
                try:
                    info = json.loads(proc.stdout.strip().split("\n")[-1])
                except Exception:
                    info = {"raw": proc.stdout[-500:]}
                info.update({"company": company, "role": role, "status": "ok"})
                results.append(info)
            else:
                results.append({"company": company, "role": role,
                                "status": "error",
                                "error": proc.stderr[-500:]})
        except Exception as e:
            results.append({"company": company, "role": role,
                            "status": "exception", "error": str(e)})

    # Manifest
    manifest = ["# Batch application manifest\n",
                f"Generated {len(results)} packets.\n",
                "| # | Company | Role | Status | Coverage | Folder |",
                "|---|---|---|---|---|---|"]
    for i, r in enumerate(results, 1):
        status = r.get("status", "?")
        coverage = r.get("coverage", "")
        folder = r.get("out_dir", "")
        manifest.append(f"| {i} | {r.get('company','?')} | {r.get('role','?')} | {status} | {coverage} | {folder} |")
    (out_root / "manifest.md").write_text("\n".join(manifest), encoding="utf-8")

    print(json.dumps({
        "status": "ok",
        "total": len(results),
        "succeeded": sum(1 for r in results if r.get("status") == "ok"),
        "failed": sum(1 for r in results if r.get("status") != "ok"),
        "manifest": str(out_root / "manifest.md"),
        "out_dir": str(out_root),
    }, indent=2))


if __name__ == "__main__":
    main()
