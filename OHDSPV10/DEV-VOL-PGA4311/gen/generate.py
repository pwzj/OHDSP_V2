"""Regenerate the root sheet and every sub-sheet listed in gen/board.py.

  python gen/generate.py [--force]

Each file is GUARDED (see common.py): a sheet edited by hand in KiCad is refused, the run stops, and nothing
after it is written. --force overwrites hand edits. Run gen/check.sh afterwards.
"""
import os, sys, subprocess
GEN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GEN)
import board

steps = [os.path.join(GEN, 'make_project.py')] + [os.path.join(GEN, 'sheets', s) for _, s in board.SHEETS]
for s in steps:
    r = subprocess.run([sys.executable, s] + sys.argv[1:])
    if r.returncode:
        sys.exit(f'stopped at {os.path.basename(s)}')
