"""OHDSP V10 Streamer – Power_3V3 sheet: two dedicated 3.3 V / 3 A ST1S40 bucks (V1 CoreOne 3V3 circuit, same
part + inductor as the board's 5 V buck), fed from VIN_DC so they do not load PMIC BUCK7 or the 5 V rail.
  U1301 -> +3V3_M2  : M.2 Wi-Fi card only; EN from M2_PWR_EN (PH3), off until Linux enables it.
  U1302 -> +3V3_AUX : Ethernet PHY, audio clocks/SPDIF, PCIe refclk, Pi header 3V3; EN follows VDDIO."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from schgen import Lib, Sheet
from rootsheet import add_sheet

ROOT = sys.argv[1]
LIBS = ROOT + '/kicad-libs-v10/'
PRJ = ROOT + '/OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/'
ROOT_UUID = '4adbd8ad-5cae-4740-806e-c9aba1b6a05f'
SHEET_UUID = '7b4e2c96-3a1f-4d58-b9e3-5c2a8f1d6e47'
FILE_UUID = 'b2d4f6a8-0c3e-4a5b-9d7f-1e3a5c7e9b28'

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym',
           'OHDSP_IC_Power': LIBS + 'OHDSP_IC_Power/OHDSP_IC_Power.kicad_sym'})
sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.power_nets = {'GND', 'VIN_DC', '+5V', 'VDDIO', '+3V3_M2', '+3V3_AUX'}
sh.global_nets = {'M2_PWR_EN'}
V1 = 'OHDSP_V1_Symbols:'
PFP = 'OHDSP-Passives:'

def res(ref, x, y, val, size, mpn, a, b, dnp=False):
    fp = {'0402': 'R_0402_1005Metric', '0805': 'R_0805_2012Metric'}[size]
    sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, dnp=dnp, fields={'Footprint': PFP + fp, 'MPN': mpn})

def cap(ref, x, y, val, size, mpn, a, volt, dnp=False):
    fp = {'0402': 'C_0402_1005Metric', '0805': 'C_0805_2012Metric'}[size]
    sh.part(V1 + 'C', ref, x, y, {1: a, 2: 'GND'}, value=f'{val}/{volt}', dnp=dnp, fields={'Footprint': PFP + fp, 'MPN': mpn})

sh.text('OHDSP V10 STREAMER - DEDICATED 3.3 V SUPPLIES (2 x ST1S40, 3 A each, from VIN_DC)', 20, 15, 3)
sh.text('Why: PMIC BUCK7 (+3V3) and the 5 V buck are shared with the MPU/PMIC. Wi-Fi peaks (1-2 A) and HAT loads get their own bucks.', 20, 25, 1.5)
sh.text('Circuit = V1 CoreOne 3V3 ST1S40 (36K / 11K5 -> 3.30 V) with the board\'s 5 V-buck parts (ST1S40IPUR, 3.3 uH WE-LQS 5040, 2 x 47 uF).', 20, 29, 1.5)
sh.text('Input: VIN_DC (R13x1 fitted). If the board runs from 5 V only (JP101 = external 5 V), fit R13x2 from +5V instead.', 20, 33, 1.5)


def buck(n, y, out, en_note):
    """n = 1 or 2 -> refs U130n, R13n1.., C13n1.. ; out = output rail."""
    p = f'B{n}_'
    sh.text(f'U130{n}: {out}   ({en_note})', 20, y - 12, 2)
    res(f'R13{n}1', 25, y + 5, '0R', '0805', 'RC0805JR-070RL', 'VIN_DC', p + 'VIN')
    res(f'R13{n}2', 40, y + 5, '0R', '0805', 'RC0805JR-070RL', '+5V', p + 'VIN', dnp=True)
    cap(f'C13{n}1', 55, y + 5, '10uF', '0805', 'CC0805KRX5R8BB106', p + 'VIN', '25V')
    cap(f'C13{n}2', 70, y + 5, '10uF', '0805', 'CC0805KRX5R8BB106', p + 'VIN', '25V')
    cap(f'C13{n}3', 85, y + 5, '100nF', '0402', 'CC0402KRX7R7BB104', p + 'VIN', '50V')
    sh.part('OHDSP_IC_Power:ST1S40IPUR', f'U130{n}', 125, y + 10,
            {1: p + 'VIN', 6: p + 'VIN', 2: p + 'EN', 7: p + 'SW', 3: p + 'FB', 5: 'NC', 4: 'GND', 8: 'GND', 9: 'GND'},
            value='ST1S40IPUR', bus=True, side_labels=True, fields={'MPN': 'ST1S40IPUR (ST, LCSC C2688660)'})
    sh.part(V1 + 'INDUCTOR', f'L130{n}', 170, y + 5, {1: p + 'SW', 2: out}, value='3.3uH',
            fields={'Footprint': PFP + 'L_Wurth_WE-LQS_5040', 'MPN': '74404054033 (Wurth)'})
    res(f'R13{n}3', 190, y + 5, '36K 1%', '0402', 'RC0402FR-0736KL', out, p + 'FB')
    sh.part(V1 + 'C', f'C13{n}4', 205, y + 5, {1: out, 2: p + 'FB'}, value='100pF/50V', dnp=True,
            fields={'Footprint': PFP + 'C_0402_1005Metric', 'MPN': 'CC0402JRNPO9BN101'})   # feed-forward option (V1: N/F)
    res(f'R13{n}4', 220, y + 5, '11K5 1%', '0402', 'RC0402FR-0711K5L', p + 'FB', 'GND')
    cap(f'C13{n}5', 240, y + 5, '47uF', '0805', 'GRM21BR61A476ME15', out, '10V')
    cap(f'C13{n}6', 255, y + 5, '47uF', '0805', 'GRM21BR61A476ME15', out, '10V')
    cap(f'C13{n}7', 270, y + 5, '100nF', '0402', 'CC0402KRX7R7BB104', out, '50V')
    return p + 'EN'


# ---- U1301: Wi-Fi rail, GPIO controlled
Y1 = 60
en = buck(1, Y1, '+3V3_M2', 'EN = M2_PWR_EN, PH3; 100K pull-down = off at reset')
res('R1305', 300, Y1 + 5, '1K', '0402', 'RC0402FR-071KL', 'M2_PWR_EN', en)
res('R1306', 315, Y1 + 5, '100K', '0402', 'RC0402FR-07100KL', en, 'GND')
res('R1307', 330, Y1 + 5, '0R', '0402', 'RC0402JR-070RL', 'VDDIO', en, dnp=True)
sh.text('Fit R1307 (and omit R1305) to power the card whenever VDDIO is up.', 295, Y1 + 25, 1.25)
sh.text('Linux: regulator-fixed on PH3 (startup delay ~5 ms), used as the M.2 slot vpcie3v3 supply.', 295, Y1 + 28.5, 1.25)

# ---- U1302: aux rail, follows VDDIO (sequenced after the MPU I/O supply, off with it)
Y2 = 150
en = buck(2, Y2, '+3V3_AUX', 'EN follows VDDIO: on after the PMIC brings up MPU I/O, off with it')
res('R1308', 300, Y2 + 5, '10K', '0402', 'RC0402FR-0710KL', 'VDDIO', en)
cap('C1308', 315, Y2 + 5, '100nF', '0402', 'CC0402KRX7R7BB104', en, '50V')
res('R1309', 330, Y2 + 5, '100K', '0402', 'RC0402FR-07100KL', en, 'GND')
sh.text('Ties the aux loads (Ethernet PHY, audio clocks, Pi HATs) to the MPU I/O domain: no back-powering of MPU pins.', 295, Y2 + 25, 1.25)

# ---- budget note
sh.text('BUDGET (VIN_DC): 5 V buck <= 15 W (PMIC rails, USB-A 0.5 A, Pi 5 V pins) + 3V3_M2 <= 6.6 W + 3V3_AUX <= 4 W typ.', 20, 215, 1.5)
sh.text('At 7 V input the worst case exceeds the 2 A PTC: use a 12 V supply, or fit a 3 A-hold PTC (F101) for 7-9 V inputs.', 20, 219, 1.5)

# flags: outputs are driven through inductors (passive) - flag for ERC
for k, net in enumerate(['+3V3_M2', '+3V3_AUX', 'B1_VIN', 'B2_VIN']):
    fx, fy = 300.0 + k * 20.32, 238.76
    if net.startswith('+'):
        sh.power(net, fx, fy, 0)
    else:
        sh.label(net, fx, fy, 0)
    sh.wire(fx, fy, fx, fy + 5.08); sh.flag(fx, fy + 5.08, 180)

sh.write(PRJ + 'Power_3V3.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items()}, open(HERE + '/pwr3v3_expected.json', 'w'), indent=0)
add_sheet(PRJ, 'Power_3V3', SHEET_UUID, 15, 30, 30)
print('Power_3V3: connections', len(sh.expected))
