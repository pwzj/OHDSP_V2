"""OHDSP V10 Streamer – MPU_Video_Unused: U1 units 4 (DSI), 8 (LVDS), 9 (CSI). Not used on this board: all lanes are
no-connects; the PHY REXT bias resistors are kept as on ST MB1936 (200R to GND). Removes the units from the root."""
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
SHEET_UUID = '9e1c5a83-4f2d-4b6e-8a7c-3d5f1b9e7c26'
FILE_UUID = 'a9c1e3f5-7b9d-4f1a-8c3e-7a9c1e3f5b17'
MPU = 'OHDSP_IC_MCUs:STM32MP257FAI3'

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym',
           'OHDSP_IC_MCUs': LIBS + 'OHDSP_IC_MCUs/OHDSP_IC_MCUs.kicad_sym'})
sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.power_nets = {'GND'}
sh.global_nets = set()
FPR = 'OHDSP-Passives:R_0402_1005Metric'

sh.text('OHDSP V10 STREAMER - UNUSED MPU VIDEO PHYS: DSI (unit 4), LVDS (unit 8), CSI (unit 9)', 20, 15, 3)
sh.text('Lanes left unconnected. DSI/CSI REXT keep EV1\'s 200R 1% to GND; their supplies stay on MPU_Power as on EV1.', 20, 25, 1.5)
for unit, x, y in [(4, 60, 70), (8, 200, 70), (9, 60, 160)]:
    conns = {}
    for b, p in lib.pins(MPU, unit).items():
        conns[b] = p[3] if p[3] in ('DSI_REXT', 'CSI_REXT') else 'NC'
    sh.part(MPU, 'U1', x, y, conns, unit=unit, value='STM32MP257FAI3', fields={'Footprint': 'OHDSP-ICs-Semis:TFBGA436_STM'})
sh.part('OHDSP_V1_Symbols:R', 'R1201', 160, 150, {1: 'DSI_REXT', 2: 'GND'}, value='200R 1%',
        fields={'Footprint': FPR, 'MPN': 'RC0402FR-07200RL'})
sh.part('OHDSP_V1_Symbols:R', 'R1202', 175, 150, {1: 'CSI_REXT', 2: 'GND'}, value='200R 1%',
        fields={'Footprint': FPR, 'MPN': 'RC0402FR-07200RL'})

sh.write(PRJ + 'MPU_Video_Unused.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items()}, open(HERE + '/unused_expected.json', 'w'), indent=0)
add_sheet(PRJ, 'MPU_Video_Unused', SHEET_UUID, 14, 315, 127, remove_units=(4, 8, 9))
print('MPU_Video_Unused: connections', len(sh.expected))
