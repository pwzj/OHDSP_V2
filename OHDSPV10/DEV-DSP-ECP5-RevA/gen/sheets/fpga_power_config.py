"""FPGA_Power_Config (page 4, refs 4xx): FPGA core and ground, configuration, flash, JTAG and all FPGA decoupling."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

FLASH = ['FLASH_CSN', 'FLASH_MISO', 'FLASH_WPN', 'FLASH_MOSI', 'FLASH_HOLDN']
JTAG = ['JTAG_TCK', 'JTAG_TMS', 'JTAG_TDI', 'JTAG_TDO']
CONF = ['FPGA_PROGRAMN', 'FPGA_INITN', 'FPGA_DONE']
sh = new_sheet('FPGA_Power_Config', power_nets=RAILS, global_nets=set(JTAG + CONF))
k = Kit(sh)
sh.text('FPGA POWER, CONFIGURATION AND FLASH', 20, 15, 3)

# ---- configuration (unit 9). Values from Lattice FPGA-TN-02038 v2.1 and FPGA-TN-02039 v2.6
sh.text('Straps 010 = load from SPI flash. CCLK: 33R at the FPGA, 1K pull-up at the flash.', 0, -10, 1.5)
left = fpga_unit(sh, 9, {'R4': 'GND', 'T4': 'CFG_1', 'U4': 'GND', 'W3': 'FPGA_PROGRAMN', 'V3': 'FPGA_INITN',
                         'Y3': 'FPGA_DONE', 'U3': 'FPGA_CCLK', 'T5': 'JTAG_TCK', 'U5': 'JTAG_TMS', 'R5': 'JTAG_TDI',
                         'V4': 'JTAG_TDO'}, 0, 0)
assert not left, left
k.res('R401', 'CFG_1', '+3V3', '4K7')
k.res('R402', 'FPGA_PROGRAMN', '+3V3', '4K7')
k.res('R403', 'FPGA_INITN', '+3V3', '4K7')
k.res('R404', 'FPGA_DONE', '+3V3', '4K7')
k.res('R405', 'FPGA_CCLK', 'FLASH_CLK', '33R')
k.res('R406', 'JTAG_TCK', 'GND', '4K7')
k.res('R407', 'JTAG_TMS', '+3V3', '4K7')
k.res('R408', 'JTAG_TDI', '+3V3', '4K7')
k.res('R409', 'JTAG_TDO', '+3V3', '4K7')

# ---- flash and its FPGA bank (unit 8)
nets8 = {b: n for b, n, r in fpga_pins() if r['Bank'] == '8'}
assert sorted(nets8.values()) == sorted(FLASH)
sh.text('Bank 8: flash data and chip select.', 200, -10, 1.5)
assert not fpga_unit(sh, 8, nets8, 200, 0)
sh.text('16 MB configuration flash.', 300, -10, 1.5)
sh.part('OHDSP_IC_Memory:W25Q128JVS', 'U402', 300, 0,
        {1: 'FLASH_CSN', 2: 'FLASH_MISO', 3: 'FLASH_WPN', 4: 'GND', 5: 'FLASH_MOSI', 6: 'FLASH_CLK', 7: 'FLASH_HOLDN', 8: '+3V3'},
        value='W25Q128JVSIQ')
k.res('R410', 'FLASH_CSN', '+3V3', '4K7', 300)
k.res('R411', 'FLASH_MISO', '+3V3', '10K', 300)
k.res('R412', 'FLASH_WPN', '+3V3', '10K', 300)
k.res('R413', 'FLASH_MOSI', '+3V3', '10K', 300)
k.res('R414', 'FLASH_HOLDN', '+3V3', '10K', 300)
k.res('R415', 'FLASH_CLK', '+3V3', '1K', 300)
k.cap('C460', '+3V3', '100n', 300, near='U402')
k.cap('C461', '+3V3', '1u', 300, near='U402')

# ---- JTAG header and test points
sh.text('FPGA JTAG, shared with the STM32.', 0, 110, 1.5)
sh.part(V1 + 'CONN_6x1', 'J401', 0, 120, {1: '+3V3', 2: 'JTAG_TCK', 3: 'JTAG_TDI', 4: 'JTAG_TDO', 5: 'JTAG_TMS', 6: 'GND'},
        value='FPGA JTAG', fields={'Footprint': VFP + 'CONN_SIL_6', 'MPN': '6-way 2.54 mm header'})
for i, n in enumerate(CONF):
    k.tp(f'TP{401 + i}', n, 40 + 40 * i, 120)

# ---- core supply and ground (unit 1) with the decoupling for the whole FPGA
sh.text('Core, auxiliary and ground: 20 + 4 + 113 balls stacked on three pins. One 100 nF per supply ball.', 200, 170, 1.5)
sh.text('Leave the ten RESERVED balls open (Lattice FPGA-TN-02038).', 200, 173, 1.5)
fpga_unit(sh, 1, {}, 200, 180)
n = 401
for rail, small, big in (('+1V1', 20, ['10u'] * 3), ('+2V5', 4, ['10u']),
                         ('+3V3', 18, ['10u'] * 5 + ['22u6'] * 2)):           # the two 22 uF belong to banks 2 and 3
    for v in ['100n'] * small + big:
        k.cap(f'C{n}', rail, v, 200, 180, near='U401')
        n += 1
finish(sh, 'FPGA_Power_Config')
