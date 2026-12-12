"""OHDSP V10 Streamer – GPIO sheet: STM32MP257F GPIO units 1-3 with every allocated pin on a global label.
Allocation lives in gpio_alloc.py (each AF checked against ST's open pin data); unused pins get no-connects.
Moves U1 units 1-3 off the root sheet and adds the 'MPU_GPIO' sheet symbol once."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sx import *
from schgen import Lib
from neat import NeatSheet as Sheet
from gpio_alloc import ALLOC

ROOT = sys.argv[1]
LIBS = ROOT + '/kicad-libs-v10/'
PRJ = ROOT + '/OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/'
ROOT_UUID = '4adbd8ad-5cae-4740-806e-c9aba1b6a05f'
SHEET_UUID = '9b4d6f12-8e3a-4c27-a5d1-3f6e0c2b8a74'
FILE_UUID = 'e1f3a5c7-9b2d-4e8f-a0c1-5d7e9f1b3c86'

lib = Lib({'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym',
           'OHDSP_IC_MCUs': LIBS + 'OHDSP_IC_MCUs/OHDSP_IC_MCUs.kicad_sym'})
sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.global_nets = {n for n, _ in ALLOC.values()}

sh.text('OHDSP V10 STREAMER - STM32MP257F GPIO (U1 units 1-3).  Allocation: Design-Notes section 4; unused pins NC.', 20, 15, 3)
used = set()
for i, unit in enumerate((1, 2, 3)):
    pins = lib.pins('OHDSP_IC_MCUs:STM32MP257FAI3', unit)
    conns = {}
    for ball, v in pins.items():
        name = v[3]
        conns[ball] = ALLOC[name][0] if name in ALLOC else 'NC'
        if name in ALLOC:
            used.add(name)
    sh.part('OHDSP_IC_MCUs:STM32MP257FAI3', 'U1', 50 + i * 135, 50, conns, unit=unit, value='STM32MP257FAI3',
            fields={'Footprint': 'OHDSP-ICs-Semis:TFBGA436_STM'})
missing = set(ALLOC) - used
assert not missing, missing

sh.text('Bank voltages: VDD/VDDIO3/VDDIO4 = 3.3 V (ports A-D, F-K, Z); VDDIO1 = VDDIO_SDCARD (SDMMC1, 3.3/1.8 V); '
        'VDDIO2 = 1.8 V (port E SDMMC2 eMMC).', 20, 150, 1.5)
sh.text('Free for later use: see Design-Notes section 4 (59 GPIO incl. all of PZ).', 20, 155, 1.5)

sh.write(PRJ + 'MPU_GPIO.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items() if n != 'NC'}, open(HERE + '/gpio_expected.json', 'w'), indent=0)

rp = PRJ + 'Streamer-STM32MP257F.kicad_sch'
t = loads(open(rp, encoding='utf8').read())[0]
n0 = len(t)
t[:] = [c for c in t if not (isinstance(c, list) and c[0] == 'symbol' and kid(c, 'lib_id')
                             and kid(c, 'lib_id')[1] == 'OHDSP_IC_MCUs:STM32MP257FAI3' and kid(c, 'unit')[1] in ('1', '2', '3'))]
if len(t) != n0:
    print('removed U1 units 1-3 from root:', n0 - len(t))
if SHEET_UUID not in dumps(t):
    ddr = [s for s in kids(t, 'sheet') if '6a4e9cbc' in kid(s, 'uuid')[1]][0]
    new = loads(dumps(ddr))[0]
    kid(new, 'at')[1:] = ['213.36', '76.2']
    kid(new, 'uuid')[1] = Q(SHEET_UUID)
    for p in kids(new, 'property'):
        if p[1] == 'Sheetname': p[2] = Q('MPU_GPIO'); kid(p, 'at')[1:3] = ['213.36', '75.4884']
        if p[1] == 'Sheetfile': p[2] = Q('MPU_GPIO.kicad_sch'); kid(p, 'at')[1:3] = ['213.36', '117.4246']
    kid(next(walk(new, 'path')), 'page')[1] = Q('7')
    t.insert(t.index(ddr) + 1, new)
    print('added MPU_GPIO sheet to root')
open(rp, 'w', encoding='utf8').write(dumps(t) + '\n')
print('GPIO: allocated', len(ALLOC), 'connections', len(sh.expected))
