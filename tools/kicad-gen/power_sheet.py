"""OHDSP V10 Streamer – Power sheet (DC input, 5 V buck, STPMIC25 PMIC).
Circuit follows ST MB1936 (STM32MP257F-EV1) Power_PMIC sheet, simplified:
no current-sense shunts / measurement header, no PCIe LDO, no ST-LINK 5 V."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from schgen import Lib, Sheet

ROOT = sys.argv[1]               # worktree root
LIBS = ROOT + '/kicad-libs-v10/'
PRJ = ROOT + '/OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/'
ROOT_UUID = '4adbd8ad-5cae-4740-806e-c9aba1b6a05f'
SHEET_UUID = '1880c06b-7e5e-41c9-95b2-584cc2c68cfc'   # sheet symbol "Power" in root
FILE_UUID = '1092dbb2-9bf8-4de3-8d03-e78f7a3bea12'    # Power.kicad_sch own uuid

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym',
           'OHDSP_IC_Power': LIBS + 'OHDSP_IC_Power/OHDSP_IC_Power.kicad_sym'})
sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')

RAILS = ['GND', '+5V', 'VIN_DC', 'VDDCPU', 'VDDCORE', 'VDDGPU', 'VDDIO', '+1V8', 'VDD_DDR', 'VPP_DDR', 'VTT_DDR',
         'VREF_DDR', '+3V3', 'VDDA1V8_AON', 'VDD3V3_USB', 'VDD_SDCARD', 'VDDIO_SDCARD', 'VDD_EMMC', 'VDD_LDO6']
sh.power_nets = set(RAILS)
sh.global_nets = {'I2C7_SCL', 'I2C7_SDA', 'PMIC_INTn', 'WAKEUPn', 'NRST', 'PWR_ON', 'PWR_CPU_ON', 'NRSTC1MS'}

V1 = 'OHDSP_V1_Symbols:'
PFP = 'OHDSP-Passives:'
V1FP = 'OHDSP-V1-Footprints:'

def cap(ref, x, y, val, size, mpn, top, bot='GND', volt=None, dnp=False):
    fp = {'0201': 'C_0201_0603Metric', '0402': 'C_0402_1005Metric', '0603': 'C_0603_1608Metric',
          '0805': 'C_0805_2012Metric', '1206': 'C_1206_3216Metric'}[size]
    sh.part(V1 + 'C', ref, x, y, {1: top, 2: bot}, value=f'{val}' + (f'/{volt}' if volt else ''),
            fields={'Footprint': PFP + fp, 'MPN': mpn}, dnp=dnp)

def res(ref, x, y, val, size, mpn, top, bot, dnp=False):
    fp = {'0402': 'R_0402_1005Metric', '0603': 'R_0603_1608Metric', '0805': 'R_0805_2012Metric'}[size]
    sh.part(V1 + 'R', ref, x, y, {1: top, 2: bot}, value=val, fields={'Footprint': PFP + fp, 'MPN': mpn}, dnp=dnp)

def ind(ref, x, y, val, fp, mpn, a, b):
    sh.part(V1 + 'INDUCTOR', ref, x, y, {1: a, 2: b}, value=val, fields={'Footprint': PFP + fp, 'MPN': mpn})

def row(x0, y, step, items, fn):
    for i, it in enumerate(items):
        fn(*it[:1], x0 + i * step, y, *it[1:])

# ------------------------------------------------------------------ titles
sh.text('OHDSP V10 STREAMER - POWER (based on ST MB1936 / STM32MP257F-EV1)', 20, 15, 3)
sh.text('DC INPUT 7-18 V  ->  ST1S40 5.2 V / 3 A BUCK', 20, 28)
sh.text('5 V SELECT (JP101: 1-2 = external 5 V, 2-3 = on-board buck)', 20, 112)
sh.text('STPMIC25APQR PMIC', 185, 28)
sh.text('BUCK OUTPUTS', 285, 28)
sh.text('LDO OUTPUTS / DDR', 285, 165)
sh.text('PMIC INPUT DECOUPLING (+5V, one 10uF per BUCKxIN pin)', 20, 160)
sh.text('PMIC CONTROL', 20, 210)
sh.text('POWER FLAGS (ERC)', 20, 255)

# ------------------------------------------------------------------ DC input + 5 V buck
SCREW = {'Footprint': V1FP + 'CONN-SCREW-2WAY-5mm-5.08mm', 'MPN': '2-way 5.08 mm screw terminal'}
sh.part(V1 + 'CONN_2x1', 'J101', 25, 45, {1: 'VIN_J', 2: 'GND'}, value='VIN 7-18V', fields=SCREW)
sh.part(V1 + 'FUSE_20MM', 'F101', 45, 45, {1: 'VIN_J', 2: 'VIN_F'}, value='PTC 2A hold / >=24V',
        fields={'Footprint': PFP + 'Fuse_1812_4532Metric', 'MPN': 'TBD: 1812 PTC, Ihold>=2A, Vmax>=24V'})
sh.part(V1 + 'SCHOTTKY_DIODE', 'D101', 62, 45, {1: 'VIN_F', 2: 'VIN_DC'}, value='B340A',
        fields={'Footprint': V1FP + 'DIODE-SMA', 'MPN': 'B340A-13-F', 'Description': 'Reverse polarity protection'})
sh.part(V1 + 'CP1', 'C101', 80, 45, {1: 'VIN_DC', 2: 'GND'}, value='100uF/35V',
        fields={'Footprint': PFP + 'CP_Elec_8x10.5', 'MPN': '865060553006'})
row(95, 45, 15.24, [('C102', '10uF', '0805', 'CC0805KRX5R8BB106', 'VIN_DC', 'GND', '25V'),
                    ('C103', '10uF', '0805', 'CC0805KRX5R8BB106', 'VIN_DC', 'GND', '25V'),
                    ('C104', '100nF', '0805', 'CC0805KRX7R9BB104', 'VIN_DC', 'GND', '50V'),
                    ('C105', '22pF', '0402', 'C1005NP01H220J050BA', 'VIN_DC', 'GND', '50V')], cap)
sh.part('OHDSP_IC_Power:ST1S40IPUR', 'U102', 55, 82,
        {1: 'VIN_DC', 6: 'VIN_DC', 2: 'VIN_DC', 7: 'BUCK_SW', 3: 'BUCK_FB', 5: 'NC', 4: 'GND', 8: 'GND', 9: 'GND'},
        bus=True, side_labels=True)
ind('L101', 90, 80, '3.3uH', 'L_Wurth_WE-LQS_5040', '74404054033', 'BUCK_SW', '5V_BUCK')
res('R101', 105, 80, '110K', '0402', 'RC0402FR-07110KL', '5V_BUCK', 'BUCK_FB')
cap('C106', 120.24, 80, '100pF', '0402', 'CC0402JRNPO9BN101', '5V_BUCK', 'BUCK_FB', '50V')
res('R102', 135.48, 80, '20K', '0402', 'RC0402FR-0720KL', 'BUCK_FB', 'GND')
cap('C107', 150.72, 80, '47uF', '0805', 'GRM21BR61A476ME15', '5V_BUCK', 'GND', '10V')
cap('C108', 165.96, 80, '47uF', '0805', 'GRM21BR61A476ME15', '5V_BUCK', 'GND', '10V')

sh.part(V1 + 'CONN_2x1', 'J102', 25, 125, {1: '5V_EXT', 2: 'GND'}, value='5V IN (alt.)', fields=SCREW)
sh.part(V1 + 'CONN_3x1', 'JP101', 50, 125, {1: '5V_EXT', 2: '+5V', 3: '5V_BUCK'}, value='5V SEL',
        fields={'Footprint': V1FP + 'CONN_SIL_3', 'MPN': '3-way 2.54 mm header + shunt'})
sh.part(V1 + 'CP1', 'C109', 75, 130, {1: '+5V', 2: 'GND'}, value='100uF/6V3',
        fields={'Footprint': PFP + 'CP_EIA-3528-21_Kemet-B', 'MPN': 'TCJB107M006R0040E'})
sh.part(V1 + 'CP1', 'C110', 90.24, 130, {1: '+5V', 2: 'GND'}, value='100uF/6V3',
        fields={'Footprint': PFP + 'CP_EIA-3528-21_Kemet-B', 'MPN': 'TCJB107M006R0040E'})
res('R103', 108, 128, '270R', '0402', 'RC0402FR-07270RL', '+5V', 'LED_PWR')
sh.part(V1 + 'LED', 'D102', 118, 140, {1: 'LED_PWR', 2: 'GND'}, value='GREEN',
        fields={'Footprint': V1FP + 'SMD-0603-LED', 'MPN': '19-217/G7C-AN1P2/6T'})

# ------------------------------------------------------------------ PMIC
P = {11: '+5V', 39: '+5V', 25: '+5V', 24: '+5V', 20: '+5V', 38: '+5V', 49: '+5V', 50: '+5V', 15: '+5V', 6: '+5V',
     43: 'VDD_DDR', 3: 'LDO78IN', 29: 'VDDIO', 12: 'PMIC_VBUS',
     1: 'PONKEYn', 30: 'PMIC_WAKEUPn', 56: 'PWRCTRL1', 55: 'PWRCTRL2', 54: 'PWRCTRL3',
     33: 'I2C7_SCL', 34: 'I2C7_SDA', 32: 'PMIC_INTn', 31: 'PMIC_RSTn',
     40: 'VLX1', 42: 'VDDCPU', 26: 'VLX2', 28: 'VDDCORE', 23: 'VLX3', 21: 'VDDGPU', 19: 'VLX4', 17: 'VDDIO',
     37: 'VLX5', 35: '+1V8', 48: 'VLX6', 46: 'VDD_DDR', 51: 'VLX7', 53: '+3V3',
     14: 'LDO1OUT', 16: 'VDD_EMMC', 44: 'VTT_DDR', 45: 'REFDDR', 13: 'VDD3V3_USB', 7: 'VPP_DDR', 5: 'VDD_LDO6',
     4: 'VDD_SDCARD', 2: 'VDDIO_SDCARD', 8: 'INTLDO',
     9: 'GND', 10: 'GND', 41: 'GND', 27: 'GND', 22: 'GND', 18: 'GND', 36: 'GND', 47: 'GND', 52: 'GND', 57: 'GND'}
sh.part('OHDSP_IC_Power:STPMIC25APQR', 'U101', 215, 100, P, stub=5.08, bus=True, side_labels=True)

# ------------------------------------------------------------------ buck outputs
C22_0603 = ('22uF', '0603', 'GRM188R60J226MEA0', '6V3')
C22_0805 = ('22uF', '0805', 'GRM21BR61A226ME51', '10V')
bucks = [  # (inductor ref, L value, fp, mpn, VLX, rail, [cap spec,...])
    ('L102', '0.68uH', 'L_Murata_DFE201610E', 'DFE201610E-R68M=P2', 'VLX1', 'VDDCPU', [C22_0603] * 4),
    ('L103', '0.68uH', 'L_Murata_DFE252012F', 'DFE252012F-R68M=P2', 'VLX2', 'VDDCORE', [C22_0603] * 5),
    ('L104', '0.68uH', 'L_Murata_DFE252012F', 'DFE252012F-R68M=P2', 'VLX3', 'VDDGPU', [C22_0603] * 5),
    ('L105', '2.2uH', 'L_Murata_DFE201610E', 'DFE201610E-2R2M=P2', 'VLX4', 'VDDIO', [C22_0805] * 3 + [C22_0603]),
    ('L106', '2.2uH', 'L_Murata_DFE201610E', 'DFE201610E-2R2M=P2', 'VLX5', '+1V8', [C22_0805] * 3 + [C22_0603]),
    ('L107', '0.68uH', 'L_Murata_DFE201610E', 'DFE201610E-R68M=P2', 'VLX6', 'VDD_DDR', [C22_0603] * 4),
    ('L108', '0.68uH', 'L_Murata_DFE201610E', 'DFE201610E-R68M=P2', 'VLX7', '+3V3', [C22_0805] * 4)]
cref = 111
for i, (lr, lv, lfp, lmpn, vlx, rail, caps) in enumerate(bucks):
    y = 45 + i * 15.24 if i < 4 else 45 + (i - 4) * 15.24
    x0 = 285 if i < 4 else 285
    y = 45 + i * 16.51
    ind(lr, x0, y, lv, lfp, lmpn, vlx, rail)
    for j, (v, size, mpn, volt) in enumerate(caps):
        cap(f'C{cref}', x0 + 15.24 + j * 15.24, y, v, size, mpn, rail, 'GND', volt)
        cref += 1

# ------------------------------------------------------------------ LDO outputs
C47 = ('4.7uF', '0402', 'GRM155R60J475ME47', '6V3')
ldos = [('LDO1OUT', C47), ('VDD_EMMC', C47), ('VDD3V3_USB', C47), ('VPP_DDR', C47), ('VDD_LDO6', C47),
        ('VDD_SDCARD', C47), ('VDDIO_SDCARD', C47), ('INTLDO', C47),
        ('VDD_DDR', ('10uF', '0402', 'GRM155R60J106ME05', '6V3')),      # LDO3IN
        ('VTT_DDR', ('10uF', '0402', 'GRM155R60J106ME05', '6V3')),      # LDO3OUT
        ('REFDDR', ('1uF', '0402', 'CC0402KRX5R6BB105', '10V'))]
for j, (net, (v, size, mpn, volt)) in enumerate(ldos):
    cap(f'C{cref}', 285 + (j % 6) * 20.32, 178 + (j // 6) * 22.86, v, size, mpn, net, 'GND', volt)
    cref += 1
res('R104', 285, 232, '0R', '0402', 'RC0402JR-070RL', 'REFDDR', 'VREF_DDR')
res('R105', 300.24, 232, '0R', '0603', 'PMR03EZPJ000', 'LDO1OUT', 'VDDA1V8_AON')
res('R106', 315.48, 232, '0R', '0402', 'RC0402JR-070RL', '+5V', 'LDO78IN')
res('R107', 330.72, 232, '0R', '0402', 'RC0402JR-070RL', '+3V3', 'LDO78IN', dnp=True)
cap(f'C{cref}', 345.96, 232, '1uF', '0402', 'GRM155R61E105KA12', 'LDO78IN', 'GND', '25V'); cref += 1
cap(f'C{cref}', 361.2, 232, '4.7uF', '0603', 'GRM188R61C475KE11', 'PMIC_VBUS', 'GND', '16V'); cref += 1
sh.text('R106 fitted: LDO7/8 from +5V. Fit R107 instead to run LDO7/8 from +3V3.', 285, 252, 1.5)

# ------------------------------------------------------------------ PMIC input decoupling
dec = [('10uF', '0603', 'GRM188R61A106KE69', '10V')] * 7 + [('1uF', '0402', 'GRM155R61E105KA12', '25V')] * 2 + \
      [('4.7uF', '0402', 'GRM155R61A475MEAA', '10V')]
for j, (v, size, mpn, volt) in enumerate(dec):
    cap(f'C{cref}', 25 + j * 15.24, 178, v, size, mpn, '+5V', 'GND', volt)
    cref += 1

# ------------------------------------------------------------------ PMIC control
sh.part(V1 + 'SWITCH', 'SW101', 25, 228, {1: 'PONKEYn', 2: 'GND'}, value='POWER',
        fields={'Footprint': V1FP + 'SW_TACT_SMD', 'MPN': 'TSS644S (or V1 tact switch)'})
cap(f'C{cref}', 50, 228, '10nF', '0402', 'CC0402KRX7R9BB103', 'PONKEYn', 'GND', '50V'); cref += 1
ctl = [('R108', 'PMIC_WAKEUPn', 'WAKEUPn'), ('R109', 'PWRCTRL1', 'PWR_ON'), ('R110', 'PWRCTRL2', 'PWR_CPU_ON'),
       ('R111', 'PWRCTRL3', 'NRSTC1MS'), ('R112', 'PMIC_RSTn', 'NRST')]
for j, (r, a, b) in enumerate(ctl):
    res(r, 75 + j * 22.86, 228, '0R', '0402', 'RC0402JR-070RL', a, b)
res('R113', 190, 228, '1K5', '0402', 'RC0402FR-071K5L', 'VDDIO', 'I2C7_SCL')
res('R114', 212, 228, '1K5', '0402', 'RC0402FR-071K5L', 'VDDIO', 'I2C7_SDA')

# ------------------------------------------------------------------ power flags
flag_nets = ['GND', '+5V', 'VIN_DC', 'VDDCPU', 'VDDCORE', 'VDDGPU', 'VDDIO', '+1V8', 'VDD_DDR', '+3V3',
             'VREF_DDR', 'VDDA1V8_AON']
for j, net in enumerate(flag_nets):
    x, y = 25.4 + j * 12.7, 269.24
    if net == 'GND':
        sh.power(net, x, y + 5.08, 0)
    else:
        sh.power(net, x, y, 0)
    sh.wire(x, y, x, y + 5.08)
    sh.flag(x, y + 5.08 if net != 'GND' else y, 180 if net != 'GND' else 0)

# local net driven only through a 0R link
x, y = 25.4 + len(flag_nets) * 12.7, 269.24
sh.wire(x, y, x, y + 5.08)
sh.label('LDO78IN', x, y, 90)
sh.flag(x, y + 5.08, 180)

sh.write(PRJ + 'Power.kicad_sch', FILE_UUID)
json.dump({f'{r}.{p}': n for (r, p), n in sh.expected.items()}, open(os.path.dirname(os.path.abspath(__file__)) + '/power_expected.json', 'w'), indent=0)
print('placed', len(sh.items), 'items; expected connections', len(sh.expected))
