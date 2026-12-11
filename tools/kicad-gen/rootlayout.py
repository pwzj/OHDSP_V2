"""Lay the Streamer root sheet out on A3: sheet symbols in page order on a 4-column grid, title text."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sx import *

PRJ = sys.argv[1].rstrip('/') + '/OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/'
rp = PRJ + 'Streamer-STM32MP257F.kicad_sch'
t = loads(open(rp, encoding='utf8').read())[0]
kid(t, 'paper')[1] = Q('A3')
sheets = kids(t, 'sheet')
page = lambda s: int(str(kid(next(walk(s, 'path')), 'page')[1]).strip('"'))
W, H = 41.91, 40.64
for i, s in enumerate(sorted(sheets, key=page)):
    x, y = 30.48 + (i % 4) * 88.9, 35.56 + (i // 4) * 58.42
    kid(s, 'at')[1:3] = [str(x), str(y)]
    kid(s, 'size')[1:3] = [str(W), str(H)]
    for p in kids(s, 'property'):
        if p[1] == 'Sheetname': kid(p, 'at')[1:3] = [str(x), str(round(y - 0.71, 2))]
        if p[1] == 'Sheetfile': kid(p, 'at')[1:3] = [str(x), str(round(y + H + 0.58, 2))]
    for pin in kids(s, 'pin'):
        raise SystemExit('sheet pins present: layout script does not move them')
open(rp, 'w', encoding='utf8').write(dumps(t) + '\n')
print('root: A3,', len(sheets), 'sheets placed')
