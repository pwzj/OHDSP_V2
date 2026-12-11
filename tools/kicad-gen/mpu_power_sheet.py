"""OHDSP V10 Streamer – MPU power sheet: STM32MP257F supply unit (U1 unit 7) + decoupling.
Rail per ball, auxiliary 0 R feeds, V08CAP, VREF+, and the VBAT backup diode-OR are copied from
ST MB1936 (STM32MP257F-EV1) sheet Power_MPU.  Moves U1 unit 7 off the root sheet and adds the
'MPU_Power' sheet symbol to the root once."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sx import *
from schgen import Lib, Sheet

ROOT = sys.argv[1]
LIBS = ROOT + '/kicad-libs-v10/'
PRJ = ROOT + '/OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/'
ROOT_UUID = '4adbd8ad-5cae-4740-806e-c9aba1b6a05f'
SHEET_UUID = '5d7e9a31-2c4b-4f86-8e1a-6b3c0f9d2a47'
FILE_UUID = 'a94c1e5b-7f20-4d3a-b8c6-1e2f3d4a5b69'

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym',
           'OHDSP_Discretes': LIBS + 'OHDSP_Discretes/OHDSP_Discretes.kicad_sym',
           'OHDSP_IC_MCUs': LIBS + 'OHDSP_IC_MCUs/OHDSP_IC_MCUs.kicad_sym'})

# ---- supply-pin name -> net (EV1 U27 unit G)
BY_NAME = {
    'VDDCORE': 'VDDCORE', 'VDDGPU': 'VDDGPU', 'VDDCPU': 'VDDCPU', 'VDD': 'VDDIO', 'VDDQDDR': 'VDD_DDR',
    'VBAT': 'VBAT', 'V08CAP': 'MPU_V08CAP', 'VDD33USB': 'MPU_VDD33USB', 'VDD33UCPD': 'MPU_VDD33USB',
    'VDDCOMBOPHYTX': 'MPU_VDDCOMBOPHY', 'VDDCOMBOPHY': 'MPU_VDDCOMBOPHY', 'VDDPCIECLK': 'MPU_VDDCOMBOPHY',
    'VDDDSI': 'VDDCORE', 'VDDLVDS': 'VDDCORE', 'VDDCSI': 'VDDCORE', 'VREFN': 'GND', 'VREFP': 'MPU_VREFP',
    'VDDIO1': 'VDDIO_SDCARD', 'VDDIO2': '+1V8', 'VDDIO3': 'VDDIO', 'VDDIO4': 'VDDIO',
    'VDDA18ADC': 'MPU_VDDA18ADC', 'VDDA18AON': 'VDDA1V8_AON', 'VDDA18USB': '+1V8', 'VDDA18COMBOPHY': '+1V8',
    'VDDA18DSI': '+1V8', 'VDDA18LVDS': '+1V8', 'VDDA18CSI': '+1V8', 'VDDA18DDR': '+1V8', 'VDDA18PLL1': '+1V8',
    'VDDA18PLL2': '+1V8', 'VDDA18PLL3': '+1V8', 'VSS': 'GND', 'VSSA': 'GND', 'VSSAON': 'GND'}
MPU = {ball: BY_NAME[v[3]] for ball, v in lib.pins('OHDSP_IC_MCUs:STM32MP257FAI3', 7).items()}
assert len(MPU) == 109

sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.power_nets = {'GND', 'VDDCORE', 'VDDGPU', 'VDDCPU', 'VDDIO', 'VDD_DDR', 'VBAT', 'VDDIO_SDCARD', '+1V8',
                 'VDDA1V8_AON', 'VDD3V3_USB'}
V1 = 'OHDSP_V1_Symbols:'
FP = {('C', '0201'): 'C_0201_0603Metric', ('C', '0402'): 'C_0402_1005Metric',
      ('R', '0402'): 'R_0402_1005Metric', ('R', '0603'): 'R_0603_1608Metric'}

def cap(ref, x, y, net, val, size, mpn, volt='6V3'):
    sh.part(V1 + 'C', ref, x, y, {1: net, 2: 'GND'}, value=f'{val}/{volt}',
            fields={'Footprint': 'OHDSP-Passives:' + FP[('C', size)], 'MPN': mpn})

def res(ref, x, y, a, b, val='0R', size='0402', mpn='RC0402JR-070RL', dnp=False):
    sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, dnp=dnp,
            fields={'Footprint': 'OHDSP-Passives:' + FP[('R', size)], 'MPN': mpn})

sh.text('OHDSP V10 STREAMER - STM32MP257F POWER (U1 unit 7; rails and decoupling as ST MB1936 Power_MPU)', 20, 15, 3)
sh.text('Supply balls', 40, 30)
sh.part('OHDSP_IC_MCUs:STM32MP257FAI3', 'U1', 76.2, 50.8, MPU, unit=7, bus=True, side_labels=True,
        value='STM32MP257FAI3', fields={'Footprint': 'OHDSP-ICs-Semis:TFBGA436_STM'})

# ---- decoupling: place under the BGA, one cap per ball group (EV1 values, 0201)
C1U = ('1uF', '0201', 'GRM033R60J105MEA2')
C100N = ('100nF', '0201', 'GRM033R61A104KE15', '10V')
groups = [('VDDCPU', [C1U] * 7), ('VDDCORE', [C1U] * 6 + [C100N] * 3), ('VDDGPU', [C1U] * 6),
          ('VDDIO', [C1U] * 5 + [C100N] * 2), ('VDD_DDR', [C1U] * 8), ('+1V8', [C100N] * 8),
          ('VDDA1V8_AON', [C100N]), ('VDDIO_SDCARD', [C100N])]
sh.text('DECOUPLING - place each cap at its ball on the underside of U1 (EV1 values)', 190, 30)
ref = 401
for row, (net, parts) in enumerate(groups):
    sh.text(net, 190, 42 + row * 19, 1.5)
    for i, p in enumerate(parts):
        cap(f'C{ref}', 215 + i * 15.24, 45 + row * 19, net, *p); ref += 1

# ---- auxiliary supplies (EV1: 0 R links so each analog/PHY supply can be isolated or filtered)
y0 = 203
sh.text('AUXILIARY SUPPLIES (0R links as EV1)', 190, y0 - 10)
res('R401', 195, y0, '+1V8', 'MPU_VDDA18ADC')
cap(f'C{ref}', 210, y0, 'MPU_VDDA18ADC', '2.2uF', '0201', 'GRM033R61A225KE47', '10V'); ref += 1
cap(f'C{ref}', 222, y0, 'MPU_VDDA18ADC', *C100N); ref += 1
res('R402', 240, y0, '+1V8', 'MPU_VREFP')
cap(f'C{ref}', 255, y0, 'MPU_VREFP', *C1U); ref += 1
cap(f'C{ref}', 267, y0, 'MPU_VREFP', *C100N); ref += 1
res('R403', 285, y0, 'VDD3V3_USB', 'MPU_VDD33USB')
cap(f'C{ref}', 300, y0, 'MPU_VDD33USB', *C100N); ref += 1
res('R404', 318, y0, 'VDDCORE', 'MPU_VDDCOMBOPHY', size='0603', mpn='RC0603JR-070RL')
for i in range(3):
    cap(f'C{ref}', 333 + i * 12, y0, 'MPU_VDDCOMBOPHY', *C100N); ref += 1
cap(f'C{ref}', 380, y0, 'MPU_V08CAP', '4.7uF', '0201', 'GRM035R60J475ME15'); ref += 1
sh.text('V08CAP: internal 0.8 V regulator cap, no other load', 365, y0 + 12, 1.27)

# ---- VBAT: diode-OR of VDDIO and an optional backup cell (EV1 D6 / CN12)
y1 = 243
sh.text('VBAT (RTC/backup domain): VDDIO or optional coin cell / supercap on J401 (DNP)', 190, y1 - 10)
res('R405', 195, y1, 'VDDIO', 'VBAT_MAIN')
sh.part('OHDSP_Discretes:BAT54C', 'D401', 225, y1, {1: 'VBAT_MAIN', 2: 'VBAT_CELL', 3: 'VBAT'},
        value='BAT54CFILM', fields={'MPN': 'BAT54CFILM'})
cap(f'C{ref}', 245, y1, 'VBAT', '100nF', '0402', 'CC0402KRX7R7BB104', '16V'); ref += 1
cap(f'C{ref}', 270, y1, 'VBAT_CELL', '2.2uF', '0402', 'GRM155R60J225KE95'); ref += 1
res('R406', 285, y1, 'VBAT_CELL', 'VBAT_IN', val='20R', mpn='RC0402FR-0720RL')
sh.part(V1 + 'CONN_2x1', 'J401', 310, y1, {1: 'VBAT_IN', 2: 'GND'}, value='BACKUP CELL', dnp=True,
        fields={'Footprint': 'OHDSP-V1-Footprints:CONN_SIL_2'})

# VBAT is driven through D401 (passive): flag it for ERC
sh.power('VBAT', 360.68, 236.22, 0); sh.wire(360.68, 236.22, 360.68, 241.3); sh.flag(360.68, 241.3, 180)
sh.write(PRJ + 'MPU_Power.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items()}, open(HERE + '/mpupwr_expected.json', 'w'), indent=0)

# ---- root: remove U1 unit 7, add sheet symbol once
rp = PRJ + 'Streamer-STM32MP257F.kicad_sch'
t = loads(open(rp, encoding='utf8').read())[0]
n0 = len(t)
t[:] = [c for c in t if not (isinstance(c, list) and c[0] == 'symbol' and kid(c, 'lib_id')
                             and kid(c, 'lib_id')[1] == 'OHDSP_IC_MCUs:STM32MP257FAI3' and kid(c, 'unit')[1] == '7')]
if len(t) != n0:
    print('removed U1 unit 7 from root')
if SHEET_UUID not in dumps(t):
    ddr = [s for s in kids(t, 'sheet') if '6a4e9cbc' in kid(s, 'uuid')[1]][0]
    new = loads(dumps(ddr))[0]
    kid(new, 'at')[1:] = ['315', '25.4']
    kid(new, 'uuid')[1] = Q(SHEET_UUID)
    for p in kids(new, 'property'):
        if p[1] == 'Sheetname': p[2] = Q('MPU_Power'); kid(p, 'at')[1] = '315'
        if p[1] == 'Sheetfile': p[2] = Q('MPU_Power.kicad_sch'); kid(p, 'at')[1] = '315'
    kid(next(walk(new, 'path')), 'page')[1] = Q('5')
    t.insert(t.index(ddr) + 1, new)
    print('added MPU_Power sheet to root')
open(rp, 'w', encoding='utf8').write(dumps(t) + '\n')
print('MPU power: connections', len(sh.expected))
