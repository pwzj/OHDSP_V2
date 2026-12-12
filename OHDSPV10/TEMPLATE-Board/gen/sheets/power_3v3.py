"""EXAMPLE SHEET - Power_3V3 (page 2, refs 2xx): one ST1S40 3.3 V / 3 A buck from VIN_DC.

Same circuit as the Streamer's Power_3V3 (V1 CoreOne 3V3: ST1S40IPUR, 3.3 uH WE-LQS 5040, 36K / 11K5 -> 3.30 V).
Copy this file as a starting point for any regulator sheet, or delete it (and its board.SHEETS entry).

Run through gen/generate.py, or alone:  python gen/sheets/power_3v3.py [--force]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import new_sheet, finish

NAME = 'Power_3V3'
sh = new_sheet(NAME,
               power_nets={'GND', 'VIN_DC', '+3V3'},     # drawn as power symbols (must exist in OHDSP_PWR_V10)
               global_nets={'PWR_EN_3V3'})               # drawn as global labels (shared with other sheets)

V1 = 'OHDSP_V1_Symbols:'
PFP = 'OHDSP-Passives:'


def res(ref, val, size, mpn, a, b, dnp=False):
    fp = {'0402': 'R_0402_1005Metric', '0805': 'R_0805_2012Metric'}[size]
    sh.part(V1 + 'R', ref, 0, 0, {1: a, 2: b}, value=val, dnp=dnp, fields={'Footprint': PFP + fp, 'MPN': mpn})


def cap(ref, val, size, mpn, a, volt, b='GND', dnp=False):
    fp = {'0402': 'C_0402_1005Metric', '0805': 'C_0805_2012Metric'}[size]
    sh.part(V1 + 'C', ref, 0, 0, {1: a, 2: b}, value=f'{val}/{volt}', dnp=dnp, fields={'Footprint': PFP + fp, 'MPN': mpn})


# First note with size >= 2.5 becomes the sheet title (top left). Other notes travel with the nearest block.
sh.text('3.3 V SUPPLY - ST1S40 BUCK, 3 A, FROM VIN_DC (EXAMPLE)', 20, 15, 3)
sh.text('VIN_DC 4-18 V. 36K / 11K5 sets 3.30 V (Vfb 0.8 V). C204 feed-forward is not fitted (as V1).', 20, 25, 1.5)

# Positions (0, 0) are fine: neat.py places everything. Part order is only reading order.
cap('C201', '10uF', '0805', 'CC0805KRX5R8BB106', 'B_VIN', '25V')
cap('C202', '10uF', '0805', 'CC0805KRX5R8BB106', 'B_VIN', '25V')
cap('C203', '100nF', '0402', 'CC0402KRX7R7BB104', 'B_VIN', '50V')
res('R201', '0R', '0805', 'RC0805JR-070RL', 'VIN_DC', 'B_VIN')            # input link / current-measure point
sh.part('OHDSP_IC_Power:ST1S40IPUR', 'U201', 0, 0,
        {1: 'B_VIN', 6: 'B_VIN', 2: 'B_EN', 7: 'B_SW', 3: 'B_FB', 5: 'NC', 4: 'GND', 8: 'GND', 9: 'GND'},
        value='ST1S40IPUR', bus=True, fields={'MPN': 'ST1S40IPUR (ST, LCSC C2688660)'})
sh.part(V1 + 'INDUCTOR', 'L201', 0, 0, {1: 'B_SW', 2: '+3V3'}, value='3.3uH',
        fields={'Footprint': PFP + 'L_Wurth_WE-LQS_5040', 'MPN': '74404054033 (Wurth)'})
res('R203', '36K 1%', '0402', 'RC0402FR-0736KL', '+3V3', 'B_FB')
cap('C204', '100pF', '0402', 'CC0402JRNPO9BN101', '+3V3', '50V', b='B_FB', dnp=True)
res('R204', '11K5 1%', '0402', 'RC0402FR-0711K5L', 'B_FB', 'GND')
cap('C205', '47uF', '0805', 'GRM21BR61A476ME15', '+3V3', '10V')
cap('C206', '47uF', '0805', 'GRM21BR61A476ME15', '+3V3', '10V')
cap('C207', '100nF', '0402', 'CC0402KRX7R7BB104', '+3V3', '50V')

# Enable: GPIO controlled (off at reset), or fit R207 for always-on.
res('R205', '1K', '0402', 'RC0402FR-071KL', 'PWR_EN_3V3', 'B_EN')
res('R206', '100K', '0402', 'RC0402FR-07100KL', 'B_EN', 'GND')
res('R207', '100K', '0402', 'RC0402FR-07100KL', 'B_VIN', 'B_EN', dnp=True)
sh.text('EN: PWR_EN_3V3 from a GPIO, 100K pull-down = off at reset. Always-on: fit R207, omit R205.', 20, 30, 1.25)

# Nets driven only by passives (no IC output pin) need a PWR_FLAG for ERC.
# GND and VIN_DC are flagged here because this template has no input-connector sheet; on a real board flag them
# once, on the sheet with the DC input connector.
for net in ['+3V3', 'B_VIN', 'VIN_DC', 'GND']:
    sh.pwr_flag(net)

finish(sh, NAME)
