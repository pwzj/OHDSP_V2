"""Controller (page 6, refs 6xx): the only device that can write to the volume chips."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *
GLOB = {'PGA_SCLK', 'PGA_CSN', 'PGA_SDI', 'PGA_SDO', 'PGA_MUTEN', 'RELAY_A', 'CTRL_TX', 'MON_TX', 'MON_OK', 'LED_STAT', 'LED_MUTE',
        'ENC_A', 'ENC_B', 'ENC_SW', 'HOST_SCL', 'HOST_SDA', 'HOST_MUTE', 'HOST_RSTN', 'CFG0', 'CFG1', 'CFG2', 'CFG3'}
sh = new_sheet('Controller', power_nets=RAILS, global_nets=GLOB)
k = Kit(sh)
sh.text('CONTROLLER', 20, 15, 3)
sh.text('While the controller is in reset its pins float: R605 holds the volume chips muted and R512 holds the relays released.', 0, -13, 1.5)
k.mcu('U601', {11: 'VIN_SENSE', 13: 'DBG_TX', 14: 'DBG_RX', 15: 'M_CSN', 16: 'M_SCLK', 17: 'M_MISO', 18: 'M_MOSI', 19: 'M_MUTEN',
               20: 'RELAY_A', 24: 'CFG0', 25: 'FRAM_SCL', 26: 'FRAM_SDA', 27: 'CFG1', 28: 'CFG2', 29: 'CTRL_TX', 30: 'CFG3',
               31: 'LED_STAT', 32: 'MON_TX', 38: 'LED_MUTE', 39: 'MON_OK', 42: 'ENC_SW', 43: 'ENC_A', 44: 'ENC_B',
               45: 'HOST_SCL', 46: 'HOST_SDA', 47: 'HOST_MUTE', 48: 'HOST_RSTN'}, 601)
k.res('R601', 'M_CSN', 'PGA_CSN', '330R'); k.res('R602', 'M_SCLK', 'PGA_SCLK', '330R'); k.res('R603', 'M_MOSI', 'PGA_SDI', '330R')
k.res('R604', 'M_MUTEN', 'PGA_MUTEN', '1K'); k.res('R605', 'PGA_MUTEN', 'GND', '10K'); k.res('R606', 'PGA_CSN', '+3V3', '10K')
sh.text('PGA4311 data out swings to 5 V: 10K/15K brings it to 3.0 V.', 200, -13, 1.5)
k.res('R607', 'PGA_SDO', 'M_MISO', '10K'); k.res('R608', 'M_MISO', 'GND', '15K')
sh.text('+9 V sense: 9 V reads 1.58 V. Lets the controller mute before the supplies fail.', 200, -10, 1.5)
k.res('R609', '+9VA', 'VIN_SENSE', '47K'); k.res('R610', 'VIN_SENSE', 'GND', '10K'); k.cap('C606', 'VIN_SENSE', '10n')
sh.text('FRAM keeps the volume: no battery, no practical write limit.', 200, 90, 1.5)
sh.part('OHDSP_IC_Memory:FM24CL16B', 'U602', 0, 0, {4: 'GND', 5: 'FRAM_SDA', 6: 'FRAM_SCL', 7: 'GND', 8: '+3V3'}, value='FM24CL16B-G')
k.res('R611', '+3V3', 'FRAM_SDA', '4K7'); k.res('R612', '+3V3', 'FRAM_SCL', '4K7'); k.cap('C607', '+3V3', '100n', near='U602')
sh.part(V1 + 'CONN_3x1', 'J602', 0, 0, {1: 'GND', 2: 'DBG_TX', 3: 'DBG_RX'}, value='DEBUG UART',
        fields={'Footprint': VFP + 'CONN_SIL_3', 'MPN': '3-way 2.54 mm header'})
finish(sh, 'Controller')
