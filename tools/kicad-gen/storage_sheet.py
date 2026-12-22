"""OHDSP V10 Streamer – Storage sheet: microSD on SDMMC1 (as ST MB1936 SDcard_eMMC sheet) and 8-bit eMMC on SDMMC2."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from schgen import Lib
from neat import NeatSheet as Sheet
from rootsheet import add_sheet

ROOT = sys.argv[1]
LIBS = ROOT + '/kicad-libs-v10/'
PRJ = ROOT + '/OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/'
ROOT_UUID = '4adbd8ad-5cae-4740-806e-c9aba1b6a05f'
SHEET_UUID = '5c1e8a37-2d4f-4b69-8e0a-7f3b9c2d6e18'
FILE_UUID = 'a8f2c4e6-3b1d-4f7a-9c5e-1d3f5b7a9c20'

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym',
           'OHDSP_Discretes': LIBS + 'OHDSP_Discretes/OHDSP_Discretes.kicad_sym',
           'OHDSP_Connectors': LIBS + 'OHDSP_Connectors/OHDSP_Connectors.kicad_sym',
           'OHDSP_IC_Memory': LIBS + 'OHDSP_IC_Memory/OHDSP_IC_Memory.kicad_sym'})
sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.power_nets = {'GND', 'VDDIO', 'VDD_SDCARD', 'VDDIO_SDCARD', 'VDD_EMMC', '+1V8'}
SD = ['SDMMC1_D0', 'SDMMC1_D1', 'SDMMC1_D2', 'SDMMC1_D3', 'SDMMC1_CMD', 'SDMMC1_CK']
EM = [f'SDMMC2_D{i}' for i in range(8)] + ['SDMMC2_CMD', 'SDMMC2_CK']
sh.global_nets = set(SD + EM + ['SD_DETECTn', 'EMMC_RSTn'])
V1 = 'OHDSP_V1_Symbols:'
FP = {'C0402': 'OHDSP-Passives:C_0402_1005Metric', 'R0402': 'OHDSP-Passives:R_0402_1005Metric'}

def res(ref, x, y, a, b, val, mpn, dnp=False):
    sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, dnp=dnp, fields={'Footprint': FP['R0402'], 'MPN': mpn})

def cap(ref, x, y, net, val, mpn, volt='10V'):
    sh.part(V1 + 'C', ref, x, y, {1: net, 2: 'GND'}, value=f'{val}/{volt}', fields={'Footprint': FP['C0402'], 'MPN': mpn})

R0, R10K, R22, R47K = 'RC0402JR-070RL', 'RC0402FR-0710KL', 'RC0201FR-0722RL', 'RC0402FR-0747KL'
C100N, C4U7, C1U = 'CC0402KRX7R7BB104', 'GRM155R60J475ME47', 'GRM155R61A105KE15'

sh.text('OHDSP V10 STREAMER - STORAGE: microSD (SDMMC1) + eMMC (SDMMC2)', 20, 15, 3)

# ================= microSD (EV1 CN1 circuit, Hirose DM3AT push-push socket) =================
X, Y = 30, 40
sh.text('microSD on SDMMC1 (as ST MB1936). VDD_SDCARD = PMIC LDO7, I/O = VDDIO_SDCARD (LDO8, 1.8/3.3 V for UHS-I).', X, Y - 8, 1.5)
sh.text('47K pull-ups on CMD/DAT0-3, 22R series on CLK at the MPU end, TPD4E05U06 ESD at the socket.', X, Y - 4.5, 1.5)
sh.part('OHDSP_Connectors:Micro_SD_Card_Det_Hirose_DM3AT', 'J601', X + 60, Y + 55,
        {1: 'SDMMC1_D2', 2: 'SDMMC1_D3', 3: 'SDMMC1_CMD', 4: 'VDD_SDCARD', 5: 'SD_CLK', 6: 'GND',
         7: 'SDMMC1_D0', 8: 'SDMMC1_D1', 9: 'GND', 10: 'SD_DET', 'SH': 'GND'},
        value='DM3AT-SF-PEJM5')
for i, net in enumerate(['SDMMC1_D0', 'SDMMC1_D1', 'SDMMC1_D2', 'SDMMC1_D3', 'SDMMC1_CMD']):
    res(f'R{601 + i}', X + 140 + i * 18, Y + 10, net, 'VDDIO_SDCARD', '47K', R47K)
res('R606', X + 140, Y + 40, 'SDMMC1_CK', 'SD_CLK', '22R', R22)
res('R607', X + 158, Y + 40, 'SD_CLK', 'VDDIO_SDCARD', '10K', R10K)
res('R608', X + 176, Y + 40, 'SD_DET', 'SD_DETECTn', '0R', R0)
res('R609', X + 194, Y + 40, 'SD_DETECTn', 'VDDIO', '47K', R47K)
sh.text('Card detect switch closes to GND with a card inserted: SD_DETECTn low = card present (PD12).', X + 135, Y + 60, 1.5, near='J601')
cap('C601', X + 140, Y + 75, 'VDD_SDCARD', '4.7uF', C4U7, '6V3')
cap('C602', X + 158, Y + 75, 'VDD_SDCARD', '100nF', C100N)
cap('C603', X + 176, Y + 75, 'VDDIO_SDCARD', '100nF', C100N)
ESD = {'Footprint': 'OHDSP-ICs-Semis:USON-10_2.5x1.0mm_P0.5mm', 'MPN': 'TPD4E05U06DQAR (TI)'}
sh.part('OHDSP_Discretes:TPD4E05U06DQA', 'U601', X + 30, Y + 125,
        {1: 'SDMMC1_D2', 2: 'SDMMC1_D3', 4: 'SDMMC1_CMD', 5: 'SD_CLK', 3: 'GND', 8: 'GND',
         6: 'NC', 7: 'NC', 9: 'NC', 10: 'NC'}, value='TPD4E05U06', fields=ESD)
sh.part('OHDSP_Discretes:TPD4E05U06DQA', 'U602', X + 100, Y + 125,
        {1: 'SDMMC1_D0', 2: 'SDMMC1_D1', 4: 'SD_DET', 5: 'NC', 3: 'GND', 8: 'GND',
         6: 'NC', 7: 'NC', 9: 'NC', 10: 'NC'}, value='TPD4E05U06', fields=ESD)

# ================= eMMC on SDMMC2 (8-bit, 1.8 V I/O on VDDIO2) =================
X, Y = 262, 40
sh.text('eMMC 5.1 on SDMMC2, 8-bit. VCC = VDD_EMMC (PMIC LDO2, 3.3 V); VCCQ = +1V8 (matches VDDIO2 bank).', X, Y - 19, 1.5)
sh.text('Boot from eMMC: BOOT[3:0] DIP per RM0457. 22R series on CLK at the MPU end.', X, Y - 15.5, 1.5)
EMMC = {'M6': 'EMMC_CLK', 'M5': 'SDMMC2_CMD', 'K5': 'EMMC_RST', 'H5': 'NC', 'C2': 'EMMC_VDDI',
        'A3': 'SDMMC2_D0', 'A4': 'SDMMC2_D1', 'A5': 'SDMMC2_D2', 'B2': 'SDMMC2_D3',
        'B3': 'SDMMC2_D4', 'B4': 'SDMMC2_D5', 'B5': 'SDMMC2_D6', 'B6': 'SDMMC2_D7'}
for b in ['E6', 'F5', 'J10', 'K9']: EMMC[b] = 'VDD_EMMC'
for b in ['C6', 'M4', 'N4', 'P3', 'P5']: EMMC[b] = '+1V8'
for b in ['E7', 'G5', 'H10', 'K8', 'C4', 'N2', 'N5', 'P4', 'P6']: EMMC[b] = 'GND'
sh.part('OHDSP_IC_Memory:eMMC_JEDEC_153', 'U603', X + 30, Y + 80, EMMC, value='eMMC 8GB', bus=True,
        fields={'MPN': 'MTFC8GAKAJCN-4M IT (Micron) or EMMC08G-MV28 (Kingston), 153-ball 11.5x13'})
res('R610', X + 90, Y + 10, 'SDMMC2_CK', 'EMMC_CLK', '22R', R22)
res('R611', X + 108, Y + 10, 'SDMMC2_CMD', '+1V8', '10K', R10K)
for i in range(8):
    res(f'R{612 + i}', X + 90 + (i % 4) * 18, Y + 35 + (i // 4) * 22, f'SDMMC2_D{i}', '+1V8', '47K', R47K)
res('R620', X + 90, Y + 90, 'EMMC_RSTn', 'EMMC_RST', '0R', R0)
res('R621', X + 108, Y + 90, 'EMMC_RST', '+1V8', '10K', R10K)
sh.text('EMMC_RSTn (PI8, 3.3 V bank): configure OPEN-DRAIN; R621 pulls RST_n to VCCQ 1.8 V.', X + 40, Y + 113, 1.5)
cap('C604', X + 0, Y + 135, 'VDD_EMMC', '4.7uF', C4U7, '6V3')
cap('C605', X + 13, Y + 135, 'VDD_EMMC', '100nF', C100N)
cap('C606', X + 26, Y + 135, 'VDD_EMMC', '100nF', C100N)
cap('C607', X + 39, Y + 135, '+1V8', '4.7uF', C4U7, '6V3')
cap('C608', X + 52, Y + 135, '+1V8', '100nF', C100N)
cap('C609', X + 65, Y + 135, '+1V8', '100nF', C100N)
cap('C610', X + 78, Y + 135, 'EMMC_VDDI', '1uF', C1U)
sh.text('C610 on VDDi (internal core regulator): 0.1-2.2 uF per eMMC vendor; place at ball C2.', X, Y + 150, 1.5)

for i, n in enumerate(['VDD_SDCARD', 'VDDIO_SDCARD', 'VDD_EMMC']):
    pass  # rails are driven on the Power sheet (PWR_FLAGs there)

sh.write(PRJ + 'Storage.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items()}, open(HERE + '/storage_expected.json', 'w'), indent=0)
add_sheet(PRJ, 'Storage', SHEET_UUID, 8, 213.36, 127)
print('Storage: connections', len(sh.expected))
