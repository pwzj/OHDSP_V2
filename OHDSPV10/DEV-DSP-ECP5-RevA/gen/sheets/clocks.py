"""Clocks (page 8, refs 8xx): two audio oscillators, one selected at a time, and the clock buffers (Streamer circuit)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

CLK = {f'MCLK_BUF{i}' for i in range(1, 9)} | {'MCLK', 'MCLK_SEL'}
sh = new_sheet('Clocks', power_nets=RAILS, global_nets=CLK)
k = Kit(sh)
sh.text('AUDIO CLOCKS', 20, 15, 3)
sh.text('MCLK_SEL low = 22.5792 MHz, high = 24.576 MHz. The disabled oscillator goes high-impedance (needs the "E" version).', 0, -10, 1.5)


def osc(ref, x, freq, mpn, en, n):
    v = f'{ref}_VDD'
    sh.part(V1 + 'XTAL-OSC-4PIN', ref, x, 0, {1: en, 2: 'GND', 3: f'{ref}_OUT', 4: v}, value=freq,
            fields={'Footprint': VFP + 'XTAL_3.2x2.5_4PIN', 'MPN': mpn})
    k.res(f'R{n}', f'{ref}_OUT', 'MCLK_MUX', '33R', x)
    k.bead(f'FB{n}', '+3.3VA', v, 600, x)
    k.cap(f'C{n}', v, '1u', x)
    k.cap(f'C{n + 1}', v, '100n', x)


osc('X801', 0, '22.5792MHz', 'SiT8008BI-22-33E-22.579200 (SiTime)', 'MCLK_SELN', 801)
osc('X802', 120, '24.576MHz', 'SiT8008BI-22-33E-24.576000 (SiTime)', 'MCLK_SEL', 803)
sh.part(V1 + 'IC-LOGIC-NC7SZU04M5X', 'U801', 240, 0, {1: 'NC', 2: 'MCLK_SEL', 3: 'GND', 4: 'MCLK_SELN', 5: '+3.3VA'},
        value='NC7SZU04', fields={'Footprint': VFP + 'IC-SOT23-5', 'MPN': 'NC7SZU04M5X (onsemi)'})
k.res('R805', 'MCLK_SEL', 'GND', '10K', 240)
k.cap('C805', '+3.3VA', '100n', 240, near='U801')

sh.text('Clock buffers: MCLK_BUF1 to 8 go to the I2S headers, one output each. U803 feeds the FPGA and a test point.', 0, 110, 1.5)
for u, x, outs in (('U802', 0, ['MCLK_BUF1', 'MCLK_BUF2', 'MCLK_BUF3', 'MCLK_BUF4']),
                   ('U803', 120, ['MCLK_FPGA', 'MCLK_TEST', 'NC', 'NC']),
                   ('U804', 240, ['MCLK_BUF5', 'MCLK_BUF6', 'MCLK_BUF7', 'MCLK_BUF8'])):
    sh.part(V1 + 'IC-CLK-FANOUT-NB3L553', u, x, 120, {1: '+3.3VA', 2: outs[0], 3: outs[1], 4: 'GND', 5: 'MCLK_MUX', 6: outs[2],
            7: outs[3], 8: '+3.3VA'}, value='NB3L553', fields={'Footprint': VFP + 'IC_SOIC_8', 'MPN': 'NB3L553DR2G (onsemi)'})
    k.cap(f'C{804 + int(u[1:]) - 800}', '+3.3VA', '100n', x, 120, near=u)
k.res('R806', 'MCLK_FPGA', 'MCLK', '33R', 120, 120)
k.tp('TP801', 'MCLK_TEST', 360, 120)
finish(sh, 'Clocks')
