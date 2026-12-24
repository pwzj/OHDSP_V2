"""I2S_Headers (page 9, refs 9xx): four V2 2x8 and four V1-style 2x5 I2S headers, and the reset buffer."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

SIG = ['LRCK', 'BCLK', 'SD0', 'SD1', 'SD2', 'SD3']
G = {f'I2S{h}_{s}' for h in range(1, 5) for s in SIG} | {f'MCLK_BUF{h}' for h in range(1, 9)} | {
    f'I2S{h}_{s}' for h in range(5, 9) for s in ('LRCK', 'BCLK', 'SD')} | {'MCLK_EXT', 'I2S_RSTN'}
sh = new_sheet('I2S_Headers', power_nets=RAILS, global_nets=G)
k = Kit(sh)
sh.text('I2S HEADERS AND RESET BUFFER', 20, 15, 3)
r = 901
for h in range(1, 5):
    x, y = ((h - 1) % 2) * 200, ((h - 1) // 2) * 120
    p = f'H{h}_'
    if h == 1:
        sh.text('To run from another board\'s clock: remove R901, fit R933. Put every 33R close to the FPGA.', x, y - 13, 1.5)
    sh.text(f'I2S {h}. Remove R{r} before joining a board that also drives MCLK (the Streamer does).', x, y - 10, 1.5)
    k.res(f'R{r}', f'MCLK_BUF{h}', p + 'MCLK_J', '0R', x, y)
    k.res(f'R{r + 1}', p + 'MCLK_J', p + 'MCLK', '33R', x, y)
    for i, s in enumerate(SIG):
        k.res(f'R{r + 2 + i}', f'I2S{h}_{s}', p + s, '33R', x, y)
    c = {q: 'GND' for q in range(1, 16, 2)}
    c.update({2: p + 'MCLK', 4: p + 'LRCK', 6: p + 'BCLK', 8: p + 'SD0', 10: p + 'SD1', 12: p + 'SD2', 14: p + 'SD3', 16: p + 'RSTN'})
    k.res(f'R{933 + h}', f'RSTN_BUF{h}', p + 'RSTN', '1K', x, y)
    sh.part(V1 + 'CONN_02X08', f'J{900 + h}', x, y, c, value=f'I2S {h}', bus=True,
            fields={'Footprint': VFP + 'CONN_DIL_2X8_BOX_1MM', 'MPN': '2x8 2.54 mm boxed header'})
    r += 8
k.res('R933', 'H1_MCLK', 'MCLK_EXT', '0R', dnp=True)

# ---- V1-style headers. Pin 10 is GND on V1 boards
r = 941
for h in range(5, 9):
    x, y = (h - 5) * 120, 240
    p = f'H{h}_'
    if h == 5:
        sh.text('V1 pinout, except pin 10: reset (1K fitted), or GND as on V1 (remove the 1K, fit the 0R). No GND with CoreOne 2.1.', x, y - 13, 1.5)
    sh.text(f'I2S {h}, V1 style. Pin 10: R{r + 5} = reset, R{r + 6} = GND.', x, y - 10, 1.5)
    k.res(f'R{r}', f'MCLK_BUF{h}', p + 'MCLK_J', '0R', x, y)
    k.res(f'R{r + 1}', p + 'MCLK_J', p + 'MCLK', '33R', x, y)
    for i, s in enumerate(['LRCK', 'BCLK', 'SD']):
        k.res(f'R{r + 2 + i}', f'I2S{h}_{s}', p + s, '33R', x, y)
    k.res(f'R{r + 5}', f'RSTN_BUF{h}', p + 'P10', '1K', x, y)
    k.res(f'R{r + 6}', p + 'P10', 'GND', '0R', x, y, dnp=True)
    sh.part(V1 + 'CONN_02X05', f'J{900 + h}', x, y, {**{q: 'GND' for q in range(1, 10, 2)}, 2: p + 'MCLK', 4: p + 'LRCK',
            6: p + 'BCLK', 8: p + 'SD', 10: p + 'P10'}, value=f'I2S {h}', bus=True,
            fields={'Footprint': VFP + 'CONN_DIL_2X5_BOX_1MM', 'MPN': '2x5 2.54 mm boxed header'})
    r += 7

# ---- reset: one buffer output and one 1K per header, so a shorted or unpowered board only affects its own
sh.text('One reset from the FPGA, eight separate outputs. R938 holds every converter in reset until the FPGA has loaded.', 0, 350, 1.5)
sh.part('OHDSP_IC_Interface:SN74LVC244A', 'U901', 0, 360,
        {**{q: 'I2S_RSTN' for q in (2, 4, 6, 8, 17, 15, 13, 11)}, 1: 'GND', 19: 'GND', 10: 'GND', 20: '+3V3',
         18: 'RSTN_BUF1', 16: 'RSTN_BUF2', 14: 'RSTN_BUF3', 12: 'RSTN_BUF4',
         3: 'RSTN_BUF5', 5: 'RSTN_BUF6', 7: 'RSTN_BUF7', 9: 'RSTN_BUF8'}, value='SN74LVC244A')
k.res('R938', 'I2S_RSTN', 'GND', '10K', 0, 360)
k.cap('C901', '+3V3', '100n', 0, 360, near='U901')
finish(sh, 'I2S_Headers')
