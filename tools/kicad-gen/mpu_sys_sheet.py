"""OHDSP V10 Streamer – MPU system sheet: U1 unit 10 (clocks, reset, boot, debug, PMIC control).
Circuits copied from ST MB1936 (STM32MP257F-EV1) sheets MP257_18x18 / Peripherals.
Adds a UART console header.  Moves U1 unit 10 off the root sheet and adds the 'MPU_System' sheet symbol once."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sx import *
from schgen import Lib
from neat import NeatSheet as Sheet

ROOT = sys.argv[1]
LIBS = ROOT + '/kicad-libs-v10/'
PRJ = ROOT + '/OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/'
ROOT_UUID = '4adbd8ad-5cae-4740-806e-c9aba1b6a05f'
SHEET_UUID = '7e2a4c90-3b5d-4a18-9f6e-2c8d1b0a3e55'
FILE_UUID = 'c3d5e7f9-1a2b-4c6d-8e0f-9a8b7c6d5e41'

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym',
           'OHDSP_Discretes': LIBS + 'OHDSP_Discretes/OHDSP_Discretes.kicad_sym',
           'OHDSP_IC_MCUs': LIBS + 'OHDSP_IC_MCUs/OHDSP_IC_MCUs.kicad_sym'})

MPU = {'AA1': 'JTCK_SWCLK', 'Y1': 'JTMS_SWDIO', 'AB2': 'JTDI', 'W1': 'JTDO_SWO', 'AA2': 'NJTRST',
       'R1': 'OSC32_IN', 'R2': 'OSC32_OUT', 'V3': 'HSE_IN', 'V2': 'HSE_OUT',
       'R4': 'BOOT0', 'R3': 'BOOT1', 'T2': 'BOOT2', 'T1': 'BOOT3',
       'T3': 'NRSTC1MS', 'T5': 'PWR_ON', 'T6': 'PWR_CPU_ON', 'T7': 'VDDA1V8_AON', 'U3': 'NRST', 'U4': 'PWR_LP'}
assert set(MPU) == set(lib.pins('OHDSP_IC_MCUs:STM32MP257FAI3', 10))

sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.power_nets = {'GND', 'VDDIO', 'VDDA1V8_AON'}
sh.global_nets = {'NRST', 'PWR_ON', 'PWR_CPU_ON', 'NRSTC1MS', 'USART2_TX', 'USART2_RX'}
V1 = 'OHDSP_V1_Symbols:'
FP = {'C0402': 'OHDSP-Passives:C_0402_1005Metric', 'R0402': 'OHDSP-Passives:R_0402_1005Metric'}

def res(ref, x, y, a, b, val, mpn, dnp=False):
    sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, dnp=dnp, fields={'Footprint': FP['R0402'], 'MPN': mpn})

def cap(ref, x, y, net, val, mpn, dnp=False, volt='50V'):
    sh.part(V1 + 'C', ref, x, y, {1: net, 2: 'GND'}, value=f'{val}/{volt}', dnp=dnp,
            fields={'Footprint': FP['C0402'], 'MPN': mpn})

def tp(ref, x, y, net):
    sh.part(V1 + 'CONN_1', ref, x, y, {1: net}, value='TP ' + net, fields={'Footprint': 'OHDSP-V1-Footprints:TP-1mm'})

R0, R10K, R1K = 'RC0402JR-070RL', 'RC0402FR-0710KL', 'RC0402FR-071KL'
C6P8, C10N = 'CC0402CRNPO9BN6R8', 'CC0402KRX7R7BB103'

sh.text('OHDSP V10 STREAMER - STM32MP257F SYSTEM: CLOCKS, RESET, BOOT, DEBUG (U1 unit 10; as ST MB1936)', 20, 15, 3)
sh.part('OHDSP_IC_MCUs:STM32MP257FAI3', 'U1', 120, 80, MPU, unit=10, value='STM32MP257FAI3',
        fields={'Footprint': 'OHDSP-ICs-Semis:TFBGA436_STM'})

# ---- HSE 40 MHz: 1.8 V SPXO fitted; crystal option pads DNP (EV1 X2 dual footprint)
X, Y = 200, 45
sh.text('HSE 40 MHz: SPXO fitted (EN from PWR_ON, VDD from VDDA1V8_AON).', X, Y - 17, 1.5)
sh.text('Crystal option: fit R503 + C501/C502, omit R501/R502/C503 (EV1 dual footprint).', X, Y - 13, 1.5)
sh.part(V1 + 'XTAL-OSC-4PIN', 'X501', X + 20, Y + 22, {1: 'HSE_EN', 2: 'GND', 3: 'HSE_IN', 4: 'HSE_VDD'},
        value='40MHz 1.8V', fields={'Footprint': 'OHDSP-ICs-Semis:Oscillator_NDK_NZ1612SH_1.6x1.2mm',
                                     'MPN': 'NZ1612SH-40MHz-END5951A (NDK) or equiv. 1.8 V CMOS SPXO'})
res('R501', X + 50, Y + 12, 'VDDA1V8_AON', 'HSE_VDD', '10R', 'RC0402FR-0710RL')
cap('C503', X + 65, Y + 12, 'HSE_VDD', '10nF', C10N)
res('R502', X + 80, Y + 12, 'HSE_EN', 'PWR_ON', '10K', R10K)
res('R503', X + 95, Y + 12, 'HSE_EN', 'HSE_OUT', '0R', R0, dnp=True)
cap('C501', X + 110, Y + 12, 'HSE_IN', '6.8pF', C6P8, dnp=True)
cap('C502', X + 125, Y + 12, 'HSE_EN', '6.8pF', C6P8, dnp=True)
res('R504', X + 140, Y + 12, 'HSE_OUT', 'GND', '1K', R1K)

# ---- LSE 32.768 kHz crystal
Y = 97
sh.text('LSE 32.768 kHz crystal (RTC)', X, Y - 16, 1.5)
sh.part(V1 + 'CRYSTAL', 'X502', X + 20, Y + 10, {1: 'LSE_X1', 2: 'OSC32_IN'}, value='32.768kHz 6pF',
        fields={'Footprint': 'OHDSP-ICs-Semis:Crystal_NDK_NX2012SA_2.0x1.2mm', 'MPN': 'NX2012SA-32.768KHZ-EXS00A-MU00527'})
res('R505', X + 50, Y + 10, 'OSC32_OUT', 'LSE_X1', '0R', R0)
cap('C504', X + 65, Y + 10, 'OSC32_IN', '6.8pF', C6P8)
cap('C505', X + 80, Y + 10, 'LSE_X1', '6.8pF', C6P8)

# ---- reset / PMIC control
Y = 140
sh.text('RESET and PMIC control (NRST, PWR_ON, PWR_CPU_ON, NRSTC1MS go to the Power sheet)', X, Y - 16, 1.5)
sh.part(V1 + 'SWITCH', 'SW502', X + 10, Y + 10, {1: 'NRST', 2: 'GND'}, value='RESET',
        fields={'Footprint': 'OHDSP-V1-Footprints:SW_TACT_SMD', 'MPN': 'TSS644S (or V1 tact switch)'})
cap('C506', X + 35, Y + 10, 'NRST', '10nF', C10N)
res('R506', X + 50, Y + 10, 'NRSTC1MS', 'VDDIO', '10K', R10K)
res('R507', X + 65, Y + 10, 'NRSTC1MS', 'PWR_CPU_ON', '10K', R10K)
tp('TP501', X + 85, Y + 10, 'PWR_LP')
tp('TP502', X + 100, Y + 10, 'NJTRST')

# ---- boot switch
Y = 190
sh.text('BOOT[3:0] switch: ON = 1 (1K to VDDIO), OFF = 0 (internal pull-down). See boot table in Design-Notes.', X, Y - 10, 1.5)
sh.part('OHDSP_Discretes:SW_DIP_x04', 'SW501', X + 30, Y + 15,
        {1: 'BOOT0_PU', 2: 'BOOT1_PU', 3: 'BOOT2_PU', 4: 'BOOT3_PU', 8: 'BOOT0', 7: 'BOOT1', 6: 'BOOT2', 5: 'BOOT3'},
        value='BOOT', fields={'MPN': '76SB04ST (Grayhill) or equiv. 4-way DIP'})
for i in range(4):
    res(f'R{508 + i}', X + 60 + i * 15, Y + 15, f'BOOT{i}_PU', 'VDDIO', '1K', R1K)

# ---- debug + console
Y = 235
sh.text('DEBUG: ARM Cortex 10-pin SWD/JTAG, 1.27 mm (pin 7 = key, NC)', 40, Y - 6, 1.5)
sh.part(V1 + 'CONN_02X05', 'J501', 60, Y + 12,
        {1: 'VDDIO', 2: 'JTMS_SWDIO', 3: 'GND', 4: 'JTCK_SWCLK', 5: 'GND', 6: 'JTDO_SWO', 7: 'NC', 8: 'JTDI', 9: 'GND', 10: 'NRST'},
        value='SWD/JTAG', fields={'Footprint': 'OHDSP-Electromech:PinHeader_2x05_P1.27mm_Vertical_SMD',
                                  'MPN': 'FTSH-105-01-L-DV-K-A (Samtec)'})
sh.text('CONSOLE: USART2 (PA4 TX / PA8 RX), 3.3 V, 1 GND - 2 TX (from MPU) - 3 RX (to MPU)', X, Y - 14, 1.5)
sh.part(V1 + 'CONN_3x1', 'J502', X + 20, Y + 12, {1: 'GND', 2: 'USART2_TX', 3: 'USART2_RX'}, value='CONSOLE',
        fields={'Footprint': 'OHDSP-V1-Footprints:CONN_SIL_3'})
res('R512', X + 50, Y + 12, 'USART2_RX', 'VDDIO', '10K', R10K)

sh.write(PRJ + 'MPU_System.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items()}, open(HERE + '/mpusys_expected.json', 'w'), indent=0)

# ---- root: remove U1 unit 10, add sheet symbol once
rp = PRJ + 'Streamer-STM32MP257F.kicad_sch'
t = loads(open(rp, encoding='utf8').read())[0]
n0 = len(t)
t[:] = [c for c in t if not (isinstance(c, list) and c[0] == 'symbol' and kid(c, 'lib_id')
                             and kid(c, 'lib_id')[1] == 'OHDSP_IC_MCUs:STM32MP257FAI3' and kid(c, 'unit')[1] == '10')]
if len(t) != n0:
    print('removed U1 unit 10 from root')
if SHEET_UUID not in dumps(t):
    ddr = [s for s in kids(t, 'sheet') if '6a4e9cbc' in kid(s, 'uuid')[1]][0]
    new = loads(dumps(ddr))[0]
    kid(new, 'at')[1:] = ['365.76', '25.4']
    kid(new, 'uuid')[1] = Q(SHEET_UUID)
    for p in kids(new, 'property'):
        if p[1] == 'Sheetname': p[2] = Q('MPU_System'); kid(p, 'at')[1] = '365.76'
        if p[1] == 'Sheetfile': p[2] = Q('MPU_System.kicad_sch'); kid(p, 'at')[1] = '365.76'
    kid(next(walk(new, 'path')), 'page')[1] = Q('6')
    t.insert(t.index(ddr) + 1, new)
    print('added MPU_System sheet to root')
open(rp, 'w', encoding='utf8').write(dumps(t) + '\n')
print('MPU system: connections', len(sh.expected))
