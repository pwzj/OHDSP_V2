"""List a symbol's pins (number, name, electrical type, unit) to help write sheet scripts.

  python gen/pins.py OHDSP_IC_Power:ST1S40IPUR
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import lib
from sx import kids, kid

if len(sys.argv) < 2:
    sys.exit(__doc__)
sym = lib().get(sys.argv[1])
for sub in kids(sym, 'symbol'):
    unit = sub[1].rsplit('_', 2)[-2]
    for p in kids(sub, 'pin'):
        print(f"unit {unit}  pin {kid(p, 'number')[1]:>5}  {p[1]:<14} {kid(p, 'name')[1]}")
