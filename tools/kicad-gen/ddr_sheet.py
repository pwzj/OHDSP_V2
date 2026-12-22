"""OHDSP V10 Streamer – DDR4 sheet: one MT40A1G16 (x16) on STM32MP257F byte lanes 0/1.
Ball/net mapping copied from ST MB1936 (STM32MP257F-EV1) U29, which sits on lanes 0/1.
Also removes MPU unit 6 (DDR) from the root sheet so it lives here."""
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
SHEET_UUID = '6a4e9cbc-1878-4b66-b4aa-974c3ae723b9'
FILE_UUID = 'd0a5ca3e-904c-470d-943a-512e7b453aa0'

# ---- MPU DDR ball -> net (EV1).  Lanes 2/3 unused in 16-bit mode.
MPU = {
 'M16': 'DDR_CKE', 'N18': 'DDR_A12', 'N17': 'DDR_RASN', 'K19': 'DDR_A6', 'K18': 'DDR_A0', 'L18': 'DDR_A2',
 'L17': 'DDR_A8', 'H18': 'DDR_ACTN', 'H19': 'DDR_BG0', 'N16': 'DDR_CSN', 'G18': 'DDR_WEN', 'J19': 'DDR_BA0',
 'H17': 'DDR_A4', 'J17': 'DDR_A10', 'R17': 'DDR_A13', 'R19': 'DDR_A5', 'R18': 'DDR_A9', 'M18': 'DDR_A11',
 'T19': 'DDR_A7', 'M17': 'DDR_ODT', 'P17': 'DDR_CASN', 'P16': 'DDR_A1', 'N19': 'DDR_CLK_P', 'M19': 'DDR_CLK_N',
 'P19': 'DDR_A3', 'P18': 'DDR_BA1',
 'U18': 'NC', 'J18': 'NC', 'K17': 'NC', 'T18': 'NC', 'U19': 'NC',            # DDR_A1/A16/A19/A6/A7 unused (as EV1)
 'W22': 'DDR_DQ0', 'Y21': 'DDR_DQ1', 'Y22': 'DDR_DQ2', 'AA22': 'DDR_DQ3', 'T21': 'DDR_DQ4', 'T20': 'DDR_DQ5',
 'U21': 'DDR_DQ6', 'U20': 'DDR_DQ7', 'M21': 'DDR_DQ8', 'M22': 'DDR_DQ9', 'L21': 'DDR_DQ10', 'L22': 'DDR_DQ11',
 'T22': 'DDR_DQ12', 'R20': 'DDR_DQ13', 'R21': 'DDR_DQ14', 'R22': 'DDR_DQ15',
 'W21': 'DDR_DQM0', 'P20': 'DDR_DQM1', 'W20': 'DDR_DQS0_N', 'V20': 'DDR_DQS0_P', 'N21': 'DDR_DQS1_N', 'N20': 'DDR_DQS1_P',
 'F18': 'DDR_RESETN', 'L20': 'DDR_VREF_MPU', 'K16': 'DDR_ZQ_MPU'}
for b in ['D20', 'C22', 'C21', 'B22', 'F20', 'F19', 'E19', 'E20', 'G19', 'G22', 'G21', 'G20', 'J21', 'J20', 'K20', 'L19',
          'E21', 'H20', 'D22', 'D21', 'H21', 'H22']:
    MPU[b] = 'NC'                                                            # DQ16-31, DQM2/3, DQS2/3: lanes 2/3 unused

# ---- DDR4 ball -> net (EV1 U29)
MEM = {
 'A3': 'DDR_DQ15', 'A7': 'DDR_DQS1_N', 'B7': 'DDR_DQS1_P', 'B8': 'DDR_DQ8', 'C2': 'DDR_DQ14', 'C3': 'DDR_DQ13',
 'C7': 'DDR_DQ10', 'C8': 'DDR_DQ11', 'D3': 'DDR_DQ12', 'D7': 'DDR_DQ9', 'E2': 'DDR_DQM1', 'E7': 'DDR_DQM0',
 'F3': 'DDR_DQS0_N', 'F7': 'DDR_DQ0', 'F9': 'DDR_ZQ_MEM', 'G2': 'DDR_DQ7', 'G3': 'DDR_DQS0_P', 'H2': 'DDR_DQ5',
 'H3': 'DDR_DQ6', 'H7': 'DDR_DQ1', 'H8': 'DDR_DQ3', 'J3': 'DDR_DQ4', 'J7': 'DDR_DQ2',
 'K2': 'DDR_CKE', 'K3': 'DDR_ODT', 'K7': 'DDR_CLK_P', 'K8': 'DDR_CLK_N', 'L2': 'DDR_WEN', 'L3': 'DDR_ACTN',
 'L7': 'DDR_CSN', 'L8': 'DDR_RASN', 'M1': 'VREF_DDR', 'M2': 'DDR_BG0', 'M3': 'DDR_A10', 'M7': 'DDR_A12',
 'M8': 'DDR_CASN', 'N2': 'DDR_BA0', 'N3': 'DDR_A4', 'N7': 'DDR_A3', 'N8': 'DDR_BA1', 'N9': 'GND', 'P1': 'DDR_RESETN',
 'P2': 'DDR_A6', 'P3': 'DDR_A0', 'P7': 'DDR_A1', 'P8': 'DDR_A5', 'P9': 'NC', 'R2': 'DDR_A8', 'R3': 'DDR_A2',
 'R7': 'DDR_A9', 'R8': 'DDR_A7', 'T2': 'DDR_A11', 'T3': 'GND', 'T7': 'NC', 'T8': 'DDR_A13'}
PWR = {'VDD': 'VDD_DDR', 'VDDQ': 'VDD_DDR', 'VPP': 'VPP_DDR', 'VSS': 'GND', 'VSSQ': 'GND'}

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym',
           'OHDSP_IC_Memory': LIBS + 'OHDSP_IC_Memory/OHDSP_IC_Memory.kicad_sym',
           'OHDSP_IC_MCUs': LIBS + 'OHDSP_IC_MCUs/OHDSP_IC_MCUs.kicad_sym'})
for name, ball in [(v[3], k) for k, v in lib.pins('OHDSP_IC_Memory:MT40A1G16TB-062E').items()]:
    if name in PWR:
        MEM[ball] = PWR[name]
assert len(MEM) == 96, len(MEM)
assert set(MPU) == set(lib.pins('OHDSP_IC_MCUs:STM32MP257FAI3', 6)), set(lib.pins('OHDSP_IC_MCUs:STM32MP257FAI3', 6)) ^ set(MPU)

sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.power_nets = {'GND', 'VDD_DDR', 'VPP_DDR', 'VTT_DDR', 'VREF_DDR'}
V1 = 'OHDSP_V1_Symbols:'
PFP = 'OHDSP-Passives:'

def cap(ref, x, y, val, size, mpn, top, volt):
    fp = {'0402': 'C_0402_1005Metric', '0603': 'C_0603_1608Metric'}[size]
    sh.part(V1 + 'C', ref, x, y, {1: top, 2: 'GND'}, value=f'{val}/{volt}', fields={'Footprint': PFP + fp, 'MPN': mpn})

def res(ref, x, y, val, size, mpn, a, b):
    fp = {'0201': 'R_0201_0603Metric', '0402': 'R_0402_1005Metric'}[size]
    sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, fields={'Footprint': PFP + fp, 'MPN': mpn})

sh.text('OHDSP V10 STREAMER - DDR4 (1 x MT40A1G16, 16-bit, byte lanes 0/1; mapping from ST MB1936 U29)', 20, 15, 3)
sh.text('STM32MP257F DDR PHY (U1 unit 6)', 35, 35)
sh.text('DDR4 SDRAM 2 GB x16', 165, 35)
sh.text('Address / command termination to VTT: 56R, as EV1.', 260, 35, 1.5, near='U1')
sh.text('MPU VREF TEST POINT', 260, 128, near='TP201')
sh.text('Decoupling: place at the DDR4 balls.', 35, 192, 1.5, near='U201')
sh.text('Lanes 2/3 (DQ16-31, DQM2/3, DQS2/3) left unconnected for 16-bit mode - confirm against ST DDR guidelines.', 35, 185, 1.5, near='U1')

sh.part('OHDSP_IC_MCUs:STM32MP257FAI3', 'U1', 45.72, 50.8, MPU, unit=6, value='STM32MP257FAI3',
        fields={'Footprint': 'OHDSP-ICs-Semis:TFBGA436_STM'})
sh.part('OHDSP_IC_Memory:MT40A1G16TB-062E', 'U201', 200.66, 110.49, MEM, bus=True, side_labels=True,
        fields={'MPN': 'MT40A1G16TB-062E IT:F'})

TERM = ['DDR_BA0', 'DDR_A10', 'DDR_BG0', 'DDR_ACTN', 'DDR_WEN', 'DDR_ODT', 'DDR_CKE', 'DDR_A4', 'DDR_A6', 'DDR_A0',
        'DDR_A8', 'DDR_A2', 'DDR_A11', 'DDR_CSN', 'DDR_A7', 'DDR_RASN', 'DDR_A12', 'DDR_CASN', 'DDR_A3', 'DDR_BA1',
        'DDR_A1', 'DDR_A5', 'DDR_A9', 'DDR_A13']
for i, net in enumerate(TERM):
    res(f'R{205 + i}', 270 + (i % 8) * 15.24, 50 + (i // 8) * 25.4, '56R', '0402', 'RC0402FR-0756RL', net, 'VTT_DDR')

res('R201', 270, 145, '240R', '0201', 'RC0201FR-07240RL', 'DDR_ZQ_MEM', 'GND')
res('R202', 285.24, 145, '240R', '0201', 'RC0201FR-07240RL', 'DDR_ZQ_MPU', 'GND')
res('R203', 300.48, 145, '10K', '0402', 'RC0402FR-0710KL', 'DDR_RESETN', 'GND')
res('R204', 315.72, 145, '100R', '0402', 'RC0402DR-07100RL', 'DDR_CLK_P', 'DDR_CLK_N')
sh.part(V1 + 'CONN_1', 'TP201', 335, 140, {1: 'DDR_VREF_MPU'}, value='TP DDR_VREF',
        fields={'Footprint': 'OHDSP-V1-Footprints:TP-1mm', 'Description': 'MPU internal DDR VREF test point (as EV1)'})

C100N = ('100nF', '0402', 'CC0402KRX7R7BB104', '16V')
C10U = ('10uF', '0603', 'GRM188R60J106ME47', '6V3')
caps = [('VDD_DDR', C100N)] * 8 + [('VDD_DDR', C10U)] * 3 + [('VPP_DDR', C100N)] * 2 + [('VREF_DDR', C100N)] * 2 + \
       [('VTT_DDR', C100N)] * 10 + [('VTT_DDR', ('10uF', '0603', 'GRM188R61A106KE69', '10V'))] * 2
for i, (net, (v, size, mpn, volt)) in enumerate(caps):
    cap(f'C{201 + i}', 45 + (i % 14) * 15.24, 210 + (i // 14) * 25.4, v, size, mpn, net, volt)

sh.write(PRJ + 'DDR.kicad_sch', FILE_UUID)
json.dump({f'{r}.{p}': n for (r, p), n in sh.expected.items()}, open(HERE + '/ddr_expected.json', 'w'), indent=0)

# ---- remove U1 unit 6 from the root sheet
rp = PRJ + 'Streamer-STM32MP257F.kicad_sch'
t = loads(open(rp, encoding='utf8').read())[0]
before = len(t)
t[:] = [c for c in t if not (isinstance(c, list) and c[0] == 'symbol' and kid(c, 'lib_id')
                             and kid(c, 'lib_id')[1] == 'OHDSP_IC_MCUs:STM32MP257FAI3' and kid(c, 'unit')[1] == '6')]
if len(t) != before:
    open(rp, 'w', encoding='utf8').write(dumps(t) + '\n')
    print('removed U1 unit 6 from root')
print('DDR sheet: items', len(sh.items), 'connections', len(sh.expected))
