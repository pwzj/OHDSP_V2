#!/bin/sh
# Non-destructive check of this board's schematics (Git Bash / Linux / macOS). Writes only scratch files
# in gen/out/ (git-ignored).
#
#   sh gen/check.sh            ERC + netlist verify for every sheet
#   sh gen/check.sh Headers    ... and render that sheet to gen/out/Headers-1.png (needs pdftoppm)
#
# Expect "ERC messages: 0  Errors 0  Warnings 0" and "split none, merged none" for every sheet.
set -e
G=$(cd "$(dirname "$0")" && pwd)
P="$G/../KiCad-Project"
K="${KICAD_CLI:-/c/Program Files/KiCad/10.0/bin/kicad-cli.exe}"
[ -x "$K" ] || K=kicad-cli
ROOT=$(ls "$P"/*.kicad_pro | head -1); ROOT="${ROOT%.kicad_pro}.kicad_sch"
mkdir -p "$G/out"
"$K" sch erc --severity-all -o "$G/out/erc.rpt" "$ROOT" >/dev/null 2>&1 || true
grep "ERC messages" "$G/out/erc.rpt"; grep -o "^\[[a-z_]*\]" "$G/out/erc.rpt" | sort | uniq -c || true
"$K" sch export netlist --format kicadsexpr -o "$G/out/board.net" "$ROOT" >/dev/null 2>&1
python -I "$G/verify.py" "$G/out/board.net" "$G"/expected/*.json || echo "VERIFY FAILED"
if [ -n "$1" ]; then
  "$K" sch export pdf -o "$G/out/$1.pdf" "$P/$1.kicad_sch" >/dev/null 2>&1
  rm -f "$G/out/$1"-*.png; pdftoppm -r 80 -png "$G/out/$1.pdf" "$G/out/$1" 2>/dev/null && ls "$G/out/$1"-*.png || true
fi
