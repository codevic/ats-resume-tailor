#!/usr/bin/env bash
# compile_pdf.sh — compile a .tex file to .pdf using whichever LaTeX engine is available.
# Usage: ./compile_pdf.sh path/to/resume.tex
set -e
if [ -z "$1" ]; then
  echo "Usage: $0 path/to/file.tex" >&2
  exit 1
fi
TEX_FILE="$1"
OUT_DIR="$(dirname "$TEX_FILE")"
for ENGINE in pdflatex xelatex lualatex; do
  if command -v "$ENGINE" >/dev/null 2>&1; then
    "$ENGINE" -interaction=nonstopmode -halt-on-error \
      -output-directory="$OUT_DIR" "$TEX_FILE" >/dev/null 2>&1 || true
    PDF="${TEX_FILE%.tex}.pdf"
    if [ -f "$PDF" ]; then
      # Cleanup auxiliary files
      rm -f "${TEX_FILE%.tex}.aux" "${TEX_FILE%.tex}.log" "${TEX_FILE%.tex}.out"
      echo "Compiled: $PDF"
      exit 0
    fi
  fi
done
echo "No LaTeX engine found (pdflatex/xelatex/lualatex). Upload the .tex to https://overleaf.com to render." >&2
exit 2
