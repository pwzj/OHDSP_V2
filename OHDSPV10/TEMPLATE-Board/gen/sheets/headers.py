"""EXAMPLE SHEET - Headers (page 3, refs 3xx): one V2 I2S header, one SPI and one I2C control header.

I2S  2x8 (V2 definition, Streamer Design-Notes section 3):
     odd pins GND, 2 MCLK, 4 LRCLK, 6 BCLK, 8/10/12/14 SD0-SD3, 16 RSTn (open-drain, 10K pull-up)
     33R source resistor on every clock and data line; each clock reaches the header through 0R links from
     every possible source, so the clock master is chosen by which links are fitted (no respin).
SPI  2x6 boxed (V1 CoreOne P405): odd pins GND, 2 MISO (33R), 4 SCLK, 6 MOSI, 8 CS, 10 RST, 12 MUTE
I2C  2x4 boxed (V1 CoreOne P404): odd pins GND, 2 SDA, 4 SCL, 6 RST, 8 MUTE  (2K2 pull-ups)

Signal nets that come from the MCU/MPU sheet are global labels (global_nets). Copy blocks to add headers.
Run through gen/generate.py, or alone:  python gen/sheets/headers.py [--force]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import new_sheet, finish

NAME = 'Headers'
V1 = 'OHDSP_V1_Symbols:'
R0402 = 'OHDSP-Passives:R_0402_1005Metric'

# ---- I2S header H1: clock sources -> (net, fitted by default); data sources SD0..SD3
I2S = {
    'mclk':  [('MCLK_BUF1', True), ('SAI1_MCLK_A', False)],   # clock fan-out buffer, or the SAI's own MCLK
    'lrclk': [('SAI1_FS_A', True), ('SAI4_FS_A', False)],      # master SAI, or second SAI on external pins
    'bclk':  [('SAI1_SCK_A', True), ('SAI4_SCK_A', False)],
    'sd':    ['SAI1_SD_A', 'SAI1_SD_B', 'SAI4_SD_A', 'SAI4_SD_B'],
}
SPI = ('J302', 'SPI2')
I2C = ('J303', 'I2C1')
MUTE = 'CTRL_MUTE'

globs = {n for k in ('mclk', 'lrclk', 'bclk') for n, _ in I2S[k]} | set(I2S['sd']) | {'I2S_H1_RSTn', MUTE}
globs |= {f'{SPI[1]}_{s}' for s in ('SCK', 'MOSI', 'MISO', 'NSS')} | {f'{I2C[1]}_{s}' for s in ('SDA', 'SCL')}
globs |= {f'{SPI[0]}_RST', f'{I2C[0]}_RST'}
sh = new_sheet(NAME, power_nets={'GND', 'VDDIO'}, global_nets=globs)


def res(ref, a, b, val, dnp=False):
    sh.part(V1 + 'R', ref, 0, 0, {1: a, 2: b}, value=val, dnp=dnp, fields={'Footprint': R0402})


sh.text('AUDIO AND CONTROL HEADERS (EXAMPLE: 1 x I2S, 1 x SPI, 1 x I2C)', 20, 15, 3)

# ---------------- I2S H1 (J301)
sh.text('I2S H1: fit ONE 0R per clock for the chosen master (DNP = alternative source). 33R at the source side.', 20, 25, 1.5)
ref = 301
for sig in ('mclk', 'lrclk', 'bclk'):
    node = f'H1_{sig.upper()}_J'                                # junction of the 0R links
    for net, fit in I2S[sig]:
        res(f'R{ref}', net, node, '0R', dnp=not fit); ref += 1
    res(f'R{ref}', node, f'H1_{sig.upper()}', '33R'); ref += 1
for i, net in enumerate(I2S['sd']):
    res(f'R{ref}', net, f'H1_SD{i}', '33R'); ref += 1
res(f'R{ref}', 'I2S_H1_RSTn', 'VDDIO', '10K'); ref += 1
J = {p: 'GND' for p in range(1, 16, 2)}
J.update({2: 'H1_MCLK', 4: 'H1_LRCLK', 6: 'H1_BCLK', 8: 'H1_SD0', 10: 'H1_SD1', 12: 'H1_SD2', 14: 'H1_SD3',
          16: 'I2S_H1_RSTn'})
sh.part(V1 + 'CONN_02X08', 'J301', 0, 0, J, value='I2S H1', bus=True,
        fields={'Footprint': 'OHDSP-V1-Footprints:CONN_DIL_2X08', 'MPN': '2x8 2.54 mm boxed header'})

# ---------------- SPI (J302)
j, p = SPI
sh.part(V1 + 'CONN_02X06', j, 0, 0, {1: 'GND', 3: 'GND', 5: 'GND', 7: 'GND', 9: 'GND', 11: 'GND',
        2: f'{j}_MISO', 4: f'{p}_SCK', 6: f'{p}_MOSI', 8: f'{p}_NSS', 10: f'{j}_RST', 12: MUTE},
        value=f'{p} 2x6', bus=True, fields={'Footprint': 'OHDSP-V1-Footprints:CONN_DIL_2X6_BOX_1MM'})
res(f'R{ref}', f'{p}_MISO', f'{j}_MISO', '33R'); ref += 1
res(f'R{ref}', 'VDDIO', f'{j}_RST', '10K'); ref += 1

# ---------------- I2C (J303)
j, p = I2C
sh.part(V1 + 'CONN_02X04', j, 0, 0, {1: 'GND', 3: 'GND', 5: 'GND', 7: 'GND',
        2: f'{p}_SDA', 4: f'{p}_SCL', 6: f'{j}_RST', 8: MUTE},
        value=f'{p} 2x4', bus=True, fields={'Footprint': 'OHDSP-V1-Footprints:CONN_DIL_2X4_BOX_1MM'})
res(f'R{ref}', 'VDDIO', f'{p}_SDA', '2K2'); ref += 1
res(f'R{ref}', 'VDDIO', f'{p}_SCL', '2K2'); ref += 1
res(f'R{ref}', 'VDDIO', f'{j}_RST', '10K'); ref += 1

# shared MUTE: pulled up so external boards stay muted until software drives it
res(f'R{ref}', 'VDDIO', MUTE, '10K'); ref += 1
sh.text('CTRL_MUTE: one GPIO shared by all control headers, 10K pull-up = muted at reset.', 20, 30, 1.25)

# VDDIO comes from the MCU/PMIC sheet on a real board; flagged here only so the template passes ERC.
# Remove this line once a sheet drives VDDIO.
sh.pwr_flag('VDDIO')

finish(sh, NAME)
