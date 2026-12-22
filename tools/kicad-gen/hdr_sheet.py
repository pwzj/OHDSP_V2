"""OHDSP V10 Streamer – SPI / I2C control headers (V1 CoreOne-xCORE200 style pinout).
SPI  2x6 boxed: 1/3/5/7/9/11 GND, 2 MISO (series R), 4 SCLK, 6 MOSI, 8 CS, 10 RST, 12 MUTE
I2C  2x4 boxed: 1/3/5/7 GND, 2 SDA, 4 SCL, 6 RST, 8 MUTE
Adds the 'Headers' sheet to the root sheet if missing."""
import os, sys, json, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sx import *
from schgen import Lib
from neat import NeatSheet as Sheet

ROOT = sys.argv[1]
LIBS = ROOT + '/kicad-libs-v10/'
PRJ = ROOT + '/OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/'
ROOT_UUID = '4adbd8ad-5cae-4740-806e-c9aba1b6a05f'
SHEET_UUID = '3f1c2b8e-5a7d-4e2b-9c61-0d4e8a1b7c20'
FILE_UUID = '8b2e4f17-6c3a-4d59-a1e8-2f7b9c0d5e64'

# header -> (peripheral, pins).  Ball refs in Design-Notes §4.
SPI = [('J301', 'SPI2'), ('J302', 'SPI4'), ('J303', 'SPI5'), ('J304', 'SPI7')]
I2C = [('J305', 'I2C1'), ('J306', 'I2C3'), ('J307', 'I2C4'), ('J308', 'I2C5')]
RST = dict(zip([h for h, _ in SPI + I2C], ['PG5', 'PG6', 'PG7', 'PG8', 'PG9', 'PG10', 'PG12', 'PG13']))
MUTE = 'CTRL_MUTE'          # shared, PI0

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym'})
sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.power_nets = {'GND', 'VDDIO'}
sh.global_nets = {f'{p}_{s}' for _, p in SPI for s in ('SCK', 'MOSI', 'MISO', 'NSS')} | \
    {f'{p}_{s}' for _, p in I2C for s in ('SDA', 'SCL')} | {f'{j}_RST' for j, _ in SPI + I2C} | {MUTE}
V1 = 'OHDSP_V1_Symbols:'
R0402 = 'OHDSP-Passives:R_0402_1005Metric'

sh.text('OHDSP V10 STREAMER - SPI / I2C CONTROL HEADERS (V1 CoreOne pinout, boxed 2.54 mm)', 20, 15, 3)
sh.text('SPI: 2x6  1/3/5/7/9/11 GND, 2 MISO, 4 SCLK, 6 MOSI, 8 CS, 10 RST, 12 MUTE', 20, 25, 1.5)
sh.text('I2C: 2x4  1/3/5/7 GND, 2 SDA, 4 SCL, 6 RST, 8 MUTE   (pull-ups 2K2 to VDDIO, 3.3 V)', 20, 30, 1.5)
sh.text('RST lines: GPIO per header, active low, 10K pull-up.  MUTE: one shared GPIO (CTRL_MUTE, PI0).', 20, 35, 1.5)

r = 301
for i, (j, p) in enumerate(SPI):
    x, y = 50 + i * 90, 70
    rst = f'{j}_RST'
    sh.part(V1 + 'CONN_02X06', j, x, y, {1: 'GND', 3: 'GND', 5: 'GND', 7: 'GND', 9: 'GND', 11: 'GND',
            2: f'{j}_MISO', 4: f'{p}_SCK', 6: f'{p}_MOSI', 8: f'{p}_NSS', 10: rst, 12: MUTE},
            value=f'{p} 2x6', fields={'Footprint': 'OHDSP-V1-Footprints:CONN_DIL_2X6_BOX_1MM'})
    sh.part(V1 + 'R', f'R{r}', x + 30, y - 15, {1: f'{p}_MISO', 2: f'{j}_MISO'}, value='33R',
            fields={'Footprint': R0402}); r += 1
    sh.part(V1 + 'R', f'R{r}', x + 45, y - 15, {1: 'VDDIO', 2: rst}, value='10K', fields={'Footprint': R0402}); r += 1
    sh.text(f'{j}: {p}, RST={RST[j]}', x - 15, y - 25, 2, near=j)

for i, (j, p) in enumerate(I2C):
    x, y = 50 + i * 90, 150
    rst = f'{j}_RST'
    sh.part(V1 + 'CONN_02X04', j, x, y, {1: 'GND', 3: 'GND', 5: 'GND', 7: 'GND',
            2: f'{p}_SDA', 4: f'{p}_SCL', 6: rst, 8: MUTE},
            value=f'{p} 2x4', fields={'Footprint': 'OHDSP-V1-Footprints:CONN_DIL_2X4_BOX_1MM'})
    sh.part(V1 + 'R', f'R{r}', x + 30, y - 15, {1: 'VDDIO', 2: f'{p}_SDA'}, value='2K2', fields={'Footprint': R0402}); r += 1
    sh.part(V1 + 'R', f'R{r}', x + 45, y - 15, {1: 'VDDIO', 2: f'{p}_SCL'}, value='2K2', fields={'Footprint': R0402}); r += 1
    sh.part(V1 + 'R', f'R{r}', x + 60, y - 15, {1: 'VDDIO', 2: rst}, value='10K', fields={'Footprint': R0402}); r += 1
    sh.text(f'{j}: {p}, RST={RST[j]}', x - 15, y - 25, 2, near=j)

sh.part(V1 + 'R', f'R{r}', 50, 215, {1: 'VDDIO', 2: MUTE}, value='10K', fields={'Footprint': R0402})
sh.text('CTRL_MUTE pull-up (muted until Linux drives PI0)', 60, 215, 1.5, near='J301')

# global labels for nets that leave this sheet (to MPU)
sh.write(PRJ + 'Headers.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items()}, open(HERE + '/hdr_expected.json', 'w'), indent=0)

# ---- add sheet symbol to root (once)
rp = PRJ + 'Streamer-STM32MP257F.kicad_sch'
t = loads(open(rp, encoding='utf8').read())[0]
if SHEET_UUID not in dumps(t):
    ddr = [s for s in kids(t, 'sheet') if '6a4e9cbc' in kid(s, 'uuid')[1]][0]
    new = loads(dumps(ddr))[0]
    kid(new, 'at')[1:] = ['264.16', '25.4']
    kid(new, 'uuid')[1] = Q(SHEET_UUID)
    for p in kids(new, 'property'):
        if p[1] == 'Sheetname': p[2] = Q('Headers'); kid(p, 'at')[1] = '264.16'
        if p[1] == 'Sheetfile': p[2] = Q('Headers.kicad_sch'); kid(p, 'at')[1] = '264.16'
    kid(next(walk(new, 'path')), 'page')[1] = Q('4')
    t.insert(t.index(ddr) + 1, new)
    open(rp, 'w', encoding='utf8').write(dumps(t) + '\n')
    print('added Headers sheet to root')
print('headers: connections', len(sh.expected))

# ---- move connector Reference/Value clear of the pin numbers
hp = PRJ + 'Headers.kicad_sch'
t = loads(open(hp, encoding='utf8').read())[0]
for s in kids(t, 'symbol'):
    props = {p[1]: p for p in kids(s, 'property')}
    if not str(props['Reference'][2]).startswith('J'):
        continue
    x, y = float(kid(s, 'at')[1]), float(kid(s, 'at')[2])
    h = 11.43 if 'X06' in str(kid(s, 'lib_id')[1]) else 8.89
    for name, dy in (('Reference', -h), ('Value', h)):
        a = kid(props[name], 'at'); a[1], a[2], a[3] = f'{x:.2f}', f'{y + dy:.2f}', '0'
open(hp, 'w', encoding='utf8').write(dumps(t) + '\n')
