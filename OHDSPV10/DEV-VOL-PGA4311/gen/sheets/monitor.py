"""Monitor (page 7, refs 7xx): independent check of all eight legs. Can only mute, never raise the volume."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *
INS, OUTS = [f'IN{c}P' for c in (1, 2, 3, 4)], [f'AO{c}{l}' for c in (1, 2, 3, 4) for l in 'PN']
sh = new_sheet('Monitor', power_nets=RAILS, global_nets=set(INS + OUTS) | {f'IN{c}N' for c in (1, 2, 3, 4)} |
               {'PGA_MUTEN', 'RELAY_B', 'CTRL_TX', 'MON_TX', 'MON_OK', 'LED_OK', 'LED_FAULT'})
k = Kit(sh)
sh.text('MONITOR', 20, 15, 3)
sh.text('Compares every output leg with its input and releases the relays if the gain is too high or rises too fast.', 0, -13, 1.5)
sh.text('PB13 must be open-drain: it can pull PGA_MUTEN low but never drive it high.', 0, -10, 1.5)
adc = dict(zip(INS + OUTS, (22, 21, 20, 19, 18, 17, 16, 15, 14, 13, 12, 11)))       # order chosen for the layout
k.mcu('U701', {**{p: 'S_' + n for n, p in adc.items()}, 23: 'S_P5A', 24: 'S_N5A', 25: 'PGA_MUTEN', 26: 'RELAY_B', 29: 'MON_TX',
               30: 'MON_OK', 31: 'LED_OK', 32: 'CTRL_TX', 38: 'LED_FAULT'}, 701)
sh.text('Sense: 47K/22K from a 2.41 V bias: 0 V reads 1.64 V and +/-5 V fits the 0-3.3 V converter. 22 kHz filter.', 200, -13, 1.5)
for i, n in enumerate(adc):
    k.res(f'R{711+2*i}', n, 'S_' + n, '47K'); k.res(f'R{712+2*i}', 'S_' + n, 'VBIAS', '22K'); k.cap(f'C{711+i}', 'S_' + n, '470p')
sh.text('68K on each - input matches the load that the sense network puts on the + input.', 200, -10, 1.5)
for c in (1, 2, 3, 4):
    k.res(f'R{740+c}', f'IN{c}N', 'GND', '68K')
k.res('R751', '+3V3', 'VBIAS', '1K'); k.res('R752', 'VBIAS', 'GND', '2K7'); k.cap('C731', 'VBIAS', '10u'); k.cap('C732', 'VBIAS', '100n')
sh.text('Supply sense: +5VA reads 2.5 V, -5VA reads 0.7 V.', 200, 100, 1.5)
k.res('R753', '+5VA', 'S_P5A', '22K'); k.res('R754', 'S_P5A', 'GND', '22K'); k.cap('C733', 'S_P5A', '10n')
k.res('R755', '-5VA', 'S_N5A', '22K'); k.res('R756', 'S_N5A', '+3V3', '10K'); k.cap('C734', 'S_N5A', '10n')
finish(sh, 'Monitor')
