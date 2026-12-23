"""FPGA_IO (page 5): FPGA banks 0-3, 6 and 7. Every net comes from ../DEV-DSP-ECP5/FPGA-Pins-RevA.csv."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

pins = [(b, n, r['Bank']) for b, n, r in fpga_pins() if r['Bank'] != '8']
sh = new_sheet('FPGA_IO', power_nets=RAILS, global_nets={n for _, n, _ in pins})
sh.text('FPGA INPUTS AND OUTPUTS', 20, 15, 3)
USE = {'0': 'I2S 1 and 2, SPI host, mute', '1': 'I2S 3 and 4, expansion', '2': 'SDRAM address and control',
       '3': 'SDRAM data', '6': 'audio clock, STM32', '7': 'LEDs'}
for i, (unit, bank) in enumerate(zip(range(2, 8), '012367')):
    x, y = (i % 3) * 200, (i // 3) * 200
    sh.text(f'Bank {bank}: {USE[bank]}', x, y - 10, 1.5)
    left = fpga_unit(sh, unit, {b: n for b, n, k in pins if k == bank}, x, y)
    assert not left, (bank, left)
finish(sh, 'FPGA_IO')
