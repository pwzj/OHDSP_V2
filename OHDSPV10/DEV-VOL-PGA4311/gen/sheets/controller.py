"""Controller (page 6, refs 6xx): the only device that can write to the volume chips."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *
GLOB = {'PGA_SCLK', 'PGA_CSN', 'PGA_SDI', 'PGA_SDO', 'PGA_MUTEN', 'RELAY_A', 'CTRL_TX', 'MON_TX', 'MON_OK', 'LED_STAT', 'LED_MUTE',
        'ENC_A', 'ENC_B', 'ENC_SW', 'HOST_SCL', 'HOST_SDA', 'HOST_MUTE', 'HOST_RSTN', 'CFG0', 'CFG1', 'CFG2', 'CFG3'}
sh = new_drawing('Controller', power_nets=RAILS, global_nets=GLOB)
k = Kit(sh)
sh.say('Controller', 16, 16, 3)
sh.say('While the controller is in reset its pins float: R605 holds the volume chips muted and R512 holds the relays released.', 16, 21)
X, Y = 84, 84
pins = {11: 'VIN_SENSE', 13: 'DBG_TX', 14: 'DBG_RX', 15: 'M_CSN', 16: 'M_SCLK', 17: 'M_MISO', 18: 'M_MOSI', 19: 'M_MUTEN',
        20: 'RELAY_A', 24: 'CFG0', 25: 'FRAM_SCL', 26: 'FRAM_SDA', 27: 'CFG1', 28: 'CFG2', 29: 'CTRL_TX', 30: 'CFG3',
        31: 'LED_STAT', 32: 'MON_TX', 38: 'LED_MUTE', 39: 'MON_OK', 42: 'ENC_SW', 43: 'ENC_A', 44: 'ENC_B',
        45: 'HOST_SCL', 46: 'HOST_SDA', 47: 'HOST_MUTE', 48: 'HOST_RSTN'}
sh.say('Supply capacitors, close to U601', 36, 146)
k.mcu('U601', pins, 601, X, Y, (36, 154), (282, 54))
sh.say('Programming', 270, 41)
for q, n in pins.items():
    x, y = sh.at('U601', q)
    s = 1 if x > X else -1
    if n in GLOB:
        sh.w(f'U601.{q}', (x + 3 * s, None)); sh.port(n, x + 3 * s, y, 'r' if s > 0 else 'l')
    elif n in ('VIN_SENSE', 'DBG_TX', 'DBG_RX'):
        sh.w(f'U601.{q}', (x + 12, None)); sh.name(n, x + 12, y, 'l')

# ---- to the volume chips
sh.say('To the volume chips', 146, 41)
R = 150
for q, r, a, b, v in ((15, 'R601', 'M_CSN', 'PGA_CSN', '330R'), (16, 'R602', 'M_SCLK', 'PGA_SCLK', '330R'),
                      (17, 'R607', 'M_MISO', 'PGA_SDO', '10K'), (18, 'R603', 'M_MOSI', 'PGA_SDI', '330R'), (19, 'R604', 'M_MUTEN', 'PGA_MUTEN', '1K')):
    y = sh.at('U601', q)[1]
    if r == 'R607':
        k.res(r, b, a, v, R, y, 'r', 'row'); sh.w(f'U601.{q}', f'{r}.2'); sh.w(f'{r}.1', (172, None))
    else:
        k.res(r, a, b, v, R, y, 'l', 'row'); sh.w(f'U601.{q}', f'{r}.1'); sh.w(f'{r}.2', (172, None))
    sh.name(a, 107, y); sh.port(b, 172, y)
yc, ym, yi = sh.at('U601', 15)[1], sh.at('U601', 19)[1], sh.at('U601', 17)[1]
k.res('R606', 'PGA_CSN', '+3V3', '10K', 165, yc - 7, 'd'); sh.w('R606.1', (165, yc)); sh.up('+3V3', 165, yc - 12)
k.res('R605', 'PGA_MUTEN', 'GND', '10K', 165, ym + 7); sh.w('R605.1', (165, ym)); sh.gnd(165, ym + 12)
k.res('R608', 'M_MISO', 'GND', '15K', 138, yi + 9); sh.w('R608.1', (138, yi)); sh.gnd(138, yi + 14)
sh.say('PGA4311 data out swings to 5 V:', 186, yi + 6); sh.say('10K/15K brings it to 3.0 V.', 186, yi + 9)

# ---- FRAM, wired to pins 25 and 26
sh.say('FRAM keeps the volume: no battery, no practical write limit.', 146, 129)
y5, y6 = sh.at('U601', 25)[1], sh.at('U601', 26)[1]
sh.ic('OHDSP_IC_Memory:FM24CL16B', 'U602', 188, y5, {4: 'GND', 5: 'FRAM_SDA', 6: 'FRAM_SCL', 7: 'GND', 8: '+3V3'}, (190, y5 - 8), 'my', value='FM24CL16B-G')
sh.w('U601.25', 'U602.6'); sh.name('FRAM_SCL', 122, y5)
sh.w('U601.26', (174, None), (None, y5 - 2), 'U602.5'); sh.name('FRAM_SDA', 122, y6)
k.res('R612', '+3V3', 'FRAM_SCL', '4K7', 152, y5 - 6); sh.w('R612.2', (None, y5))
k.res('R611', '+3V3', 'FRAM_SDA', '4K7', 158, y5 - 6); sh.w('R611.2', (None, y6))
sh.w('R612.1', 'R611.1'); sh.up('+3V3', 155, y5 - 11)
sh.w('U602.7', (178, None), (None, y5 + 8)); sh.gnd(178, y5 + 8); sh.w('U602.4', (None, y5 + 8)); sh.gnd(188, y5 + 8)
sh.w('U602.8', (None, y5 - 8)); sh.up('+3V3', 188, y5 - 8)
k.ladder([('C607', '100n')], 208, y5 - 4, '+3V3', 'GND')

# ---- supply sense and debug
sh.say('+9 V sense: 9 V reads 1.58 V. Lets the controller', 146, 143); sh.say('mute before the supplies fail.', 146, 146)
k.res('R609', '+9VA', 'VIN_SENSE', '47K', 152, 157); k.res('R610', 'VIN_SENSE', 'GND', '10K', 152, 169); k.cap('C606', 'VIN_SENSE', '10n', 160, 170)
sh.up('+9VA', 152, 152); sh.w('R609.2', 'R610.1'); sh.w((152, 163), (190, 163)); sh.name('VIN_SENSE', 190, 163, 'l')
sh.w((160, 163), 'C606.1'); sh.w('R610.2', (160, None)); sh.gnd(152, 174)
sh.say('Debug UART', 270, 77)
sh.ic(V1 + 'CONN_3x1', 'J602', 288, 86, {1: 'GND', 2: 'DBG_TX', 3: 'DBG_RX'}, (286, 81), value='DEBUG UART',
      fields={'Footprint': VFP + 'CONN_SIL_3', 'MPN': '3-way 2.54 mm header'})
sh.w('J602.1', (274, None), (None, 94)); sh.gnd(274, 94)
for q, n in ((2, 'DBG_TX'), (3, 'DBG_RX')):
    sh.w(f'J602.{q}', (276, None)); sh.name(n, 276, sh.at('J602', q)[1])
finish(sh, 'Controller')
