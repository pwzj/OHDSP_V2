#!/bin/sh
# Non-destructive check of the Streamer schematics. Writes only scratch files
# (erc.rpt, pwr.net, one.pdf, one-*.png) next to this script; they are git-ignored.
#
# usage (Git Bash, from anywhere):
#   sh tools/kicad-gen/check.sh <SheetName> "<expected prefixes>"
#   e.g. sh tools/kicad-gen/check.sh Power_3V3 "pwr3v3 power"
#
# 1. ERC on the whole project (expect "0 errors, 0 warnings")
# 2. netlist export + verify.py for each <prefix>_expected.json
#    (the *_sheet.py scripts write those files here when they run)
# 3. PDF + PNG render of <SheetName> for a visual check (needs pdftoppm)
set -e
T=$(cd "$(dirname "$0")" && pwd)
P="$T/../../OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project"
K="${KICAD_CLI:-/c/Program Files/KiCad/10.0/bin/kicad-cli.exe}"
cd "$T"
"$K" sch erc --severity-all -o erc.rpt "$P/Streamer-STM32MP257F.kicad_sch" >/dev/null 2>&1 || true
grep "ERC messages" erc.rpt; grep -o "^\[[a-z_]*\]" erc.rpt | sort | uniq -c || true
"$K" sch export netlist --format kicadsexpr -o pwr.net "$P/Streamer-STM32MP257F.kicad_sch" >/dev/null 2>&1
for e in $2; do
  if [ -f "${e}_expected.json" ]; then printf '%s: ' "$e"; python -I verify.py "${e}_expected.json" | tail -1
  else echo "$e: no ${e}_expected.json (run the sheet script first)"; fi
done
if [ -n "$1" ]; then
  "$K" sch export pdf -o one.pdf "$P/$1.kicad_sch" >/dev/null 2>&1
  rm -f one-*.png; pdftoppm -r 80 -png one.pdf one 2>/dev/null && ls one-*.png || true
fi
