"""Monitor (page 7, refs 7xx): independent check of all eight legs. Can only mute, never raise the volume."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *
INS, OUTS = [f'IN{c}P' for c in (1, 2, 3, 4)], [f'AO{c}{l}' for c in (1, 2, 3, 4) for l in 'PN']
GLOB = set(INS + OUTS) | {f'IN{c}N' for c in (1, 2, 3, 4)} | {'PGA_MUTEN', 'RELAY_B', 'CTRL_TX', 'MON_TX', 'MON_OK', 'LED_OK', 'LED_FAULT'}
sh = new_drawing('Monitor', power_nets=RAILS, global_nets=GLOB)
k = Kit(sh)
sh.say('Monitor', 16, 16, 3)
sh.say('Compares every output leg with its input and releases the relays if the gain is too high or rises too fast.', 16, 21)
sh.say('PB13 must be open-drain: it can pull PGA_MUTEN low but never drive it high.', 16, 24)
adc = dict(zip(INS + OUTS, (22, 21, 20, 19, 18, 17, 16, 15, 14, 13, 12, 11)))       # order chosen for the layout
pins = {**{p: 'S_' + n for n, p in adc.items()}, 23: 'S_P5A', 24: 'S_N5A', 25: 'PGA_MUTEN', 26: 'RELAY_B', 29: 'MON_TX',
        30: 'MON_OK', 31: 'LED_OK', 32: 'CTRL_TX', 38: 'LED_FAULT'}
X, Y = 74, 84
sh.say('Supply capacitors, close to U701', 26, 146)
k.mcu('U701', pins, 701, X, Y, (26, 154), (40, 188))
sh.say('Programming', 26, 176)
for q, n in pins.items():
    x, y = sh.at('U701', q)
    s = 1 if x > X else -1
    if n in GLOB:
        sh.w(f'U701.{q}', (x + 3 * s, None)); sh.port(n, x + 3 * s, y, 'r' if s > 0 else 'l')
    else:
        sh.w(f'U701.{q}', (x + 9, None)); sh.name(n, x + 9, y, 'l')

# ---- twelve identical sense networks between the VBIAS line and GND
sh.say('Signal sense: 47K/22K from a 2.41 V bias. 0 V reads 1.64 V and +/-5 V fits the 0-3.3 V converter. 22 kHz filter.', 132, 32)
for i, n in enumerate(adc):
    x, y = 146 + 44 * (i % 4), 54 + 34 * (i // 4)
    top, bot, sn = y - 12, y + 11, 'S_' + n
    k.res(f'R{711+2*i}', n, sn, '47K', x, y, 'l')
    sh.port(n, x - 7, y, 'l'); sh.w((x - 7, y), f'R{711+2*i}.1')
    k.res(f'R{712+2*i}', sn, 'VBIAS', '22K', x + 9, y - 6, 'd'); sh.w(f'R{712+2*i}.1', (None, y)); sh.w(f'R{712+2*i}.2', (None, top))
    k.cap(f'C{711+i}', sn, '470p', x + 9, y + 6); sh.w((x + 9, y), f'C{711+i}.1'); sh.w(f'C{711+i}.2', (None, bot))
    sh.w(f'R{711+2*i}.2', (x + 18, None)); sh.name(sn, x + 18, y, 'l')
    if i % 4 == 3:
        sh.w((x - 132, top), (x + 9, top)); sh.name('VBIAS', x - 132, top)
        sh.w((x - 123, bot), (x + 9, bot)); sh.gnd(x - 123, bot)

# ---- bias
sh.say('2.41 V bias', 132, 147)
k.res('R751', '+3V3', 'VBIAS', '1K', 138, 158); k.res('R752', 'VBIAS', 'GND', '2K7', 138, 170)
sh.up('+3V3', 138, 153); sh.w('R751.2', 'R752.1')
k.cap('C731', 'VBIAS', '10u', 146, 170); k.cap('C732', 'VBIAS', '100n', 160, 170)
sh.w((138, 164), (184, 164)); sh.name('VBIAS', 184, 164, 'l')
for c in ('C731', 'C732'):
    sh.w(f'{c}.1', (None, 164)); sh.w(f'{c}.2', (None, 175))
sh.w((138, 175), (160, 175)); sh.gnd(138, 175)

# ---- supplies
sh.say('Supply sense: +5VA reads 2.5 V, -5VA reads 0.7 V', 200, 147)
for x, a, b, ra, rb, va, vb, c, sn in ((206, '+5VA', 'GND', 'R753', 'R754', '22K', '22K', 'C733', 'S_P5A'), (250, '+3V3', '-5VA', 'R756', 'R755', '10K', '22K', 'C734', 'S_N5A')):
    if b == 'GND':
        k.res(ra, a, sn, va, x, 158); k.res(rb, sn, b, vb, x, 170)
    else:
        k.res(ra, sn, a, va, x, 158, 'd'); k.res(rb, b, sn, vb, x, 170, 'd')
    sh.up(a, x, 153); sh.down(b, x, 175); sh.w((x, 163), (x, 165))
    k.cap(c, sn, '10n', x + 12, 170); sh.w((x, 164), (x + 26, 164)); sh.name(sn, x + 26, 164, 'l')
    sh.w((x + 12, 164), f'{c}.1'); sh.gnd(x + 12, 174)

# ---- equal load on the - inputs
sh.say('68K on each - input matches the load that the', 132, 187); sh.say('sense network puts on the + input.', 132, 190)
for c in (1, 2, 3, 4):
    x = 146 + 20 * (c - 1)
    k.res(f'R{740+c}', f'IN{c}N', 'GND', '68K', x, 204)
    sh.port(f'IN{c}N', x - 4, 197, 'l'); sh.w((x - 4, 197), (x, None), f'R{740+c}.1'); sh.w(f'R{740+c}.2', (None, 211))
sh.w((146, 211), (206, 211)); sh.gnd(146, 211)
finish(sh, 'Monitor')
