#!/usr/bin/env bash
# Build hipv-notes.pdf from the Markdown chapters in this directory.
# Standalone: uses only files in this directory (figures in img/).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

CHAPTERS=(
  00-introduction.md
  part1.md 01-sv-nutshell.md
  part2.md 02-pipeline.md 03-ifu.md 04-idu.md 05-ieu.md 06-lsu.md 07-wbu.md 08-hazards.md
  part3.md 09-soc-intro.md 10-obi.md 11-hipv-soc.md 12-crossbar.md 13-slaves.md 14-memory.md
  98-summary.md
  appendix.md 15-appendix.md
  99-refs.md
)

pandoc "${CHAPTERS[@]}" \
  --from markdown+raw_tex \
  --pdf-engine=xelatex \
  --top-level-division=chapter \
  --number-sections \
  --toc --toc-depth=2 \
  --syntax-highlighting=tango \
  -V documentclass=report \
  -V fontsize=11pt \
  -V colorlinks=true -V linkcolor=black -V urlcolor=black -V toccolor=black \
  -H header.tex \
  -B title.tex \
  -o hipv-notes.pdf

echo "Wrote $(pwd)/hipv-notes.pdf"
