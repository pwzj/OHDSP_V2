"""SDRAM (page 6, refs 6xx): 32 MB, 16-bit, 3.3 V SDRAM."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

nets = {n for _, n, r in fpga_pins() if r['Sheet'] == 'SDRAM'}
sh = new_sheet('SDRAM', power_nets=RAILS, global_nets=nets)
k = Kit(sh)
sh.text('SDRAM, 16M x 16', 20, 15, 3)
sh.text('Standard TSOP-54 pinout: AS4C16M16SA-6TCN or IS42S16160J-6TLI. Put R601 at the FPGA.', 0, -10, 1.5)
c = {1: '+3V3', 3: '+3V3', 28: 'GND', 6: 'GND', 38: 'SDRAM_CLK_R', 37: 'SDRAM_CKE', 19: 'SDRAM_CSN', 18: 'SDRAM_RASN',
     17: 'SDRAM_CASN', 16: 'SDRAM_WEN', 15: 'SDRAM_DQM0', 39: 'SDRAM_DQM1', 20: 'SDRAM_BA0', 21: 'SDRAM_BA1'}
c.update(zip([23, 24, 25, 26, 29, 30, 31, 32, 33, 34, 22, 35, 36], [f'SDRAM_A{i}' for i in range(13)]))
c.update(zip([2, 4, 5, 7, 8, 10, 11, 13, 42, 44, 45, 47, 48, 50, 51, 53], [f'SDRAM_DQ{i}' for i in range(16)]))
assert set(c.values()) - {'+3V3', 'GND', 'SDRAM_CLK_R'} | {'SDRAM_CLK'} == nets
sh.part('OHDSP_IC_Memory:MT48LC16M16A2TG', 'U601', 0, 0, c, value='AS4C16M16SA-6TCN')
for p, n in {14: '+3V3', 27: '+3V3', 9: '+3V3', 43: '+3V3', 49: '+3V3', 41: 'GND', 54: 'GND', 12: 'GND', 46: 'GND', 52: 'GND'}.items():
    sh.expected['U601', str(p)] = n             # hidden pins stacked on the drawn supply pins
k.res('R601', 'SDRAM_CLK', 'SDRAM_CLK_R', '33R')
k.res('R602', 'SDRAM_CKE', 'GND', '10K')
for i in range(7):
    k.cap(f'C{601 + i}', '+3V3', '100n', near='U601')
for i in range(2):
    k.cap(f'C{608 + i}', '+3V3', '10u', near='U601')
finish(sh, 'SDRAM')
