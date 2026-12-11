"""Shared helper: register a sub-sheet on the Streamer root sheet (clone of the DDR sheet symbol) and
optionally remove MPU units that the sub-sheet now owns."""
from sx import *

DDR_SHEET = '6a4e9cbc'

def add_sheet(prj, name, uuid, page, x, y, remove_units=()):
    rp = prj + 'Streamer-STM32MP257F.kicad_sch'
    t = loads(open(rp, encoding='utf8').read())[0]
    n0 = len(t)
    t[:] = [c for c in t if not (isinstance(c, list) and c[0] == 'symbol' and kid(c, 'lib_id')
                                 and kid(c, 'lib_id')[1] == 'OHDSP_IC_MCUs:STM32MP257FAI3'
                                 and kid(c, 'unit')[1] in [str(u) for u in remove_units])]
    if len(t) != n0:
        print('removed U1 units', remove_units, 'from root')
    if uuid not in dumps(t):
        ddr = [s for s in kids(t, 'sheet') if DDR_SHEET in kid(s, 'uuid')[1]][0]
        new = loads(dumps(ddr))[0]
        kid(new, 'at')[1:] = [str(x), str(y)]
        kid(new, 'uuid')[1] = Q(uuid)
        for p in kids(new, 'property'):
            if p[1] == 'Sheetname': p[2] = Q(name); kid(p, 'at')[1:3] = [str(x), str(round(y - 0.71, 2))]
            if p[1] == 'Sheetfile': p[2] = Q(name + '.kicad_sch'); kid(p, 'at')[1:3] = [str(x), str(round(y + 41.21, 2))]
        kid(next(walk(new, 'path')), 'page')[1] = Q(str(page))
        t.insert(t.index(ddr) + 1, new)
        print('added', name, 'sheet to root')
    open(rp, 'w', encoding='utf8').write(dumps(t) + '\n')
