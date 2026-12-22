"""OHDSP V10 Streamer – Audio sheet: 3 x V2 I2S headers (2x8, signal-ground, 4 data + reset) with 0R clock-link options,
dual audio master oscillators (44.1k / 48k families) selected by MCLK_SEL, NB3L553 MCLK fan-out, optical SPDIF input."""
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
SHEET_UUID = '6d3b8f25-1e7a-4c49-b2f6-9a4e1c7d5b38'
FILE_UUID = 'e5a7c9e1-3f5b-4d7c-9e1a-5b7d9f1c3e84'

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym'})
sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.power_nets = {'GND', '+3V3_AUX', 'VDDIO'}
V1 = 'OHDSP_V1_Symbols:'
FP = {'R0402': 'OHDSP-Passives:R_0402_1005Metric', 'C0402': 'OHDSP-Passives:C_0402_1005Metric'}

def res(ref, x, y, a, b, val, mpn, dnp=False):
    sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, dnp=dnp, fields={'Footprint': FP['R0402'], 'MPN': mpn})

def cap(ref, x, y, net, val, mpn, volt='10V'):
    sh.part(V1 + 'C', ref, x, y, {1: net, 2: 'GND'}, value=f'{val}/{volt}', fields={'Footprint': FP['C0402'], 'MPN': mpn})

R0, R33, R10K, C100N = 'RC0402JR-070RL', 'RC0402FR-0733RL', 'RC0402FR-0710KL', 'CC0402KRX7R7BB104'

# header definitions: (MCLK sources, BCLK sources, LRCLK sources, SD0..3); each source = (net, fitted)
HDR = {
    1: dict(mclk=[('MCLK_BUF1', True), ('SAI1_MCLK_A', False)], bclk=[('SAI1_SCK_A', True), ('SAI4_SCK_A', False)],
            lrclk=[('SAI1_FS_A', True), ('SAI4_FS_A', False)], sd=['SAI1_SD_A', 'SAI1_SD_B', 'SAI4_SD_A', 'SAI4_SD_B']),
    2: dict(mclk=[('MCLK_BUF2', True), ('SAI2_MCLK_A', False)], bclk=[('SAI2_SCK_A', True), ('SAI3_SCK_B', False)],
            lrclk=[('SAI2_FS_A', True), ('SAI3_FS_B', False)], sd=['SAI2_SD_A', 'SAI2_SD_B', 'SAI3_SD_A', 'SAI3_SD_B']),
    3: dict(mclk=[('MCLK_BUF3', True), ('I2S3_MCK', False)], bclk=[('I2S3_CK', True), ('I2S1_CK', True)],
            lrclk=[('I2S3_WS', True), ('I2S1_WS', True)], sd=['I2S3_SDO', 'I2S1_SDO', 'I2S3_SDI', 'I2S1_SDI']),
}
mpu = set()
for h in HDR.values():
    mpu |= {n for n, _ in h['mclk'] + h['bclk'] + h['lrclk'] if not n.startswith('MCLK_BUF')} | set(h['sd'])
sh.rail_nets = {'SPDIF_VCC'}
sh.global_nets = mpu | {'I2S_H1_RSTn', 'I2S_H2_RSTn', 'I2S_H3_RSTn', 'AUDIOCLK', 'MCLK_SEL', 'SPDIFRX_IN0',
                        'H3_BCLK', 'H3_LRCLK', 'H3_SD0', 'H3_SD2'}

sh.text('OHDSP V10 STREAMER - AUDIO: 3 x I2S HEADERS (V2 2x8), MASTER CLOCKS, MCLK FAN-OUT, SPDIF IN', 20, 15, 3)

# ---------------- master clocks ----------------
Y = 55
sh.text('Master clock: 22.5792 MHz (44.1k family) or 24.576 MHz (48k family), selected by MCLK_SEL (PI4, high = 24.576).', 20, 27, 1.5)
sh.text('Oscillators must have tri-state OE: the disabled one releases MCLK_MUX. Q0 feeds AUDIOCLK (SAI kernel clock).', 20, 30.5, 1.5)
OSC = {'Footprint': 'OHDSP-V1-Footprints:XTAL_3.2x2.5_4PIN'}
sh.part(V1 + 'XTAL-OSC-4PIN', 'X901', 40, Y, {1: 'MCLK_SELn', 2: 'GND', 3: 'OSC44_OUT', 4: '+3V3_AUX'}, value='22.5792MHz',
        fields=dict(OSC, MPN='SiT8008BI-12-33E-22.579200 (SiTime, OE) or equiv. 3.3 V CMOS tri-state'))
sh.part(V1 + 'XTAL-OSC-4PIN', 'X902', 100, Y, {1: 'MCLK_SEL', 2: 'GND', 3: 'OSC48_OUT', 4: '+3V3_AUX'}, value='24.576MHz',
        fields=dict(OSC, MPN='SiT8008BI-12-33E-24.576000 (SiTime, OE) or equiv. 3.3 V CMOS tri-state'))
cap('C901', 40, Y + 25, '+3V3_AUX', '100nF', C100N)
cap('C902', 100, Y + 25, '+3V3_AUX', '100nF', C100N)
res('R901', 65, Y + 25, 'OSC44_OUT', 'MCLK_MUX', '33R', R33)
res('R902', 125, Y + 25, 'OSC48_OUT', 'MCLK_MUX', '33R', R33)
sh.part(V1 + 'IC-LOGIC-NC7SZU04M5X', 'U901', 160, Y, {1: 'NC', 2: 'MCLK_SEL', 3: 'GND', 4: 'MCLK_SELn', 5: '+3V3_AUX'},
        value='NC7SZU04', fields={'Footprint': 'OHDSP-V1-Footprints:IC-SOT23-5', 'MPN': 'NC7SZU04M5X (onsemi)'})
cap('C903', 150, Y + 25, '+3V3_AUX', '100nF', C100N)
res('R903', 170, Y + 25, 'MCLK_SEL', 'GND', '10K', R10K)
sh.part(V1 + 'IC-CLK-FANOUT-NB3L553', 'U902', 225, Y, {1: '+3V3_AUX', 2: 'MCLK_Q0', 3: 'MCLK_BUF1', 4: 'GND',
        5: 'MCLK_MUX', 6: 'MCLK_BUF2', 7: 'MCLK_BUF3', 8: 'MCLK_OE'}, value='NB3L553',
        fields={'Footprint': 'OHDSP-V1-Footprints:IC_SOIC_8', 'MPN': 'NB3L553DR2G (onsemi)'})
cap('C904', 205, Y + 25, '+3V3_AUX', '100nF', C100N)
res('R904', 245, Y + 25, 'MCLK_OE', '+3V3_AUX', '10K', R10K)
res('R905', 260, Y + 25, 'MCLK_Q0', 'AUDIOCLK', '33R', R33)

# ---------------- SPDIF optical input ----------------
sh.text('Clock/SPDIF parts run from +3V3_AUX. SPDIF in: 3.3 V TOSLINK receiver -> SPDIFRX_IN0 (PI10).', 300, 27, 1.5)
sh.part(V1 + 'IC-SPDIF-RX-OPTO', 'U903', 320, Y, {1: 'SPDIF_VCC', 2: 'GND', 3: 'SPDIF_OUT'}, value='TOSLINK RX',
        fields={'Footprint': 'OHDSP-V1-Footprints:IC_SPDIF_OPTO', 'MPN': 'PLR135/T10 (Everlight, 3.3 V) or equiv.'})
res('R906', 345, Y + 25, '+3V3_AUX', 'SPDIF_VCC', '47R', 'RC0402FR-0747RL')
cap('C905', 360, Y + 25, 'SPDIF_VCC', '100nF', C100N)
res('R907', 375, Y + 25, 'SPDIF_OUT', 'SPDIFRX_IN0', '33R', R33)

# ---------------- headers ----------------
sh.text('I2S headers (V2 2x8): odd pins GND; 2 MCLK, 4 LRCLK, 6 BCLK, 8-14 SD0-SD3, 16 /RST (open-drain, 10K pull-up).', 20, 102, 1.5, near='J901')
sh.text('Clock nets: each possible source joins a junction through its own 0R (fitted = solid, DNP = crossed); 33R to the header.', 20, 105.5, 1.5, near='J901')
sh.text('H3: SD0/SD1 = out (I2S3_SDO / I2S1_SDO), SD2/SD3 = in (I2S3_SDI / I2S1_SDI); I2S1 is a slave on H3 BCLK/LRCLK.', 20, 109, 1.5, near='J903')
ref = 910
for h, d in HDR.items():
    X0 = 25 + (h - 1) * 130
    sh.text(f'HEADER H{h}', X0, 212, 2)
    col = 0
    # clock junctions
    for row, (sig, srcs) in enumerate([('MCLK', d['mclk']), ('LRCLK', d['lrclk']), ('BCLK', d['bclk'])]):
        y = 137 + row * 25
        for i, (net, fit) in enumerate(srcs):
            res(f'R{ref}', X0 + i * 13, y, net, f'H{h}_{sig}_J', '0R', R0, dnp=not fit); ref += 1
        res(f'R{ref}', X0 + 30, y, f'H{h}_{sig}_J', f'H{h}_{sig}', '33R', R33); ref += 1
    # data
    for i, net in enumerate(d['sd']):
        res(f'R{ref}', X0 + 60 + (i % 2) * 15, 137 + (i // 2) * 25, net, f'H{h}_SD{i}', '33R', R33); ref += 1
    res(f'R{ref}', X0 + 60, 187, f'I2S_H{h}_RSTn', 'VDDIO', '10K', R10K); ref += 1
    J = {p: 'GND' for p in range(1, 16, 2)}
    J.update({2: f'H{h}_MCLK', 4: f'H{h}_LRCLK', 6: f'H{h}_BCLK', 8: f'H{h}_SD0', 10: f'H{h}_SD1', 12: f'H{h}_SD2',
              14: f'H{h}_SD3', 16: f'I2S_H{h}_RSTn'})
    sh.part(V1 + 'CONN_02X08', f'J{900 + h}', X0 + 40, 233, J, value=f'I2S H{h}', bus=True,
            fields={'Footprint': 'OHDSP-V1-Footprints:CONN_DIL_2X08', 'MPN': '2x8 2.54 mm boxed header (boxed footprint TBD)'})

sh.write(PRJ + 'Audio.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items()}, open(HERE + '/audio_expected.json', 'w'), indent=0)
add_sheet(PRJ, 'Audio', SHEET_UUID, 11, 264.16, 76.2)
print('Audio: connections', len(sh.expected), 'last ref', ref - 1)
