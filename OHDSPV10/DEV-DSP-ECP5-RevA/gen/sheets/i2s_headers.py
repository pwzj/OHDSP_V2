"""I2S_Headers (page 9, refs 9xx): four V2 2x8 I2S headers."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

SIG = ['LRCK', 'BCLK', 'SD0', 'SD1', 'SD2', 'SD3']
G = {f'I2S{h}_{s}' for h in range(1, 5) for s in SIG} | {f'MCLK_BUF{h}' for h in range(1, 5)} | {'MCLK_EXT', 'CONV_RSTN'}
sh = new_sheet('I2S_Headers', power_nets=RAILS, global_nets=G)
k = Kit(sh)
sh.text('I2S HEADERS 1 TO 4', 20, 15, 3)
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
    c.update({2: p + 'MCLK', 4: p + 'LRCK', 6: p + 'BCLK', 8: p + 'SD0', 10: p + 'SD1', 12: p + 'SD2', 14: p + 'SD3', 16: 'CONV_RSTN'})
    sh.part(V1 + 'CONN_02X08', f'J{900 + h}', x, y, c, value=f'I2S {h}', bus=True,
            fields={'Footprint': VFP + 'CONN_DIL_2X8_BOX_1MM', 'MPN': '2x8 2.54 mm boxed header'})
    r += 8
k.res('R933', 'H1_MCLK', 'MCLK_EXT', '0R', dnp=True)
k.res('R934', 'CONV_RSTN', '+3V3', '10K', 200, 120)
finish(sh, 'I2S_Headers')
