"""Controller (page 6, refs 6xx): the only device that can write to the volume latches."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *
LATCHES = ['LATCH_F1', 'LATCH_C1', 'LATCH_F2', 'LATCH_C2']
GLOB = {'VOL_SCLK', 'VOL_SDI', 'VOL_SDO', 'VOL_MUTEN', 'RELAY_A', 'CTRL_TX', 'MON_TX', 'MON_OK', 'LED_STAT', 'LED_MUTE',
        'ENC_A', 'ENC_B', 'ENC_SW', 'HOST_SCL', 'HOST_SDA', 'HOST_MUTE', 'HOST_RSTN', 'CFG0', 'CFG1', 'CFG2', 'CFG3',
        'BUF1P', 'BUF1N', 'BUF2P', 'BUF2N', *LATCHES}
sh = new_drawing('Controller', power_nets=RAILS, global_nets=GLOB)
k = Kit(sh)
sh.say('Controller', 16, 16, 3)
sh.say('While the controller is in reset its pins float: R605 holds the volume at mute, R621-R624 hold the latches and R512 holds the relays released.', 16, 21)
sh.say('TIM1 clocks both latches of channel 1 (CH1, CH4) and TIM2 those of channel 2 (CH1, CH2), so the delay between fine and coarse is set by hardware.', 16, 24)
X, Y = 84, 84
pins = {11: 'ZC1N', 12: 'ZC1P', 13: 'ZC2N', 14: 'ZC2P', 16: 'M_SCLK', 17: 'M_MISO', 18: 'M_MOSI', 19: 'M_MUTEN', 20: 'RELAY_A',
        21: 'VIN_SENSE', 22: 'DBG_TX', 23: 'DBG_RX', 24: 'CFG0', 25: 'FRAM_SCL', 26: 'FRAM_SDA', 27: 'CFG1', 28: 'M_LF1', 29: 'CTRL_TX',
        30: 'CFG3', 31: 'LED_STAT', 32: 'MON_TX', 33: 'M_LC1', 34: 'CFG2', 37: 'M_LF2', 38: 'LED_MUTE', 39: 'MON_OK', 40: 'ENC_SW',
        42: 'M_LC2', 43: 'ENC_A', 44: 'ENC_B', 45: 'HOST_SCL', 46: 'HOST_SDA', 47: 'HOST_MUTE', 48: 'HOST_RSTN'}
sh.say('Supply capacitors, close to U601', 36, 146)
k.mcu('U601', pins, 601, X, Y, (36, 154), (282, 54))
sh.say('Programming', 270, 41)
for q, n in pins.items():
    x, y = sh.at('U601', q)
    s = 1 if x > X else -1
    if n in GLOB:
        sh.w(f'U601.{q}', (x + 3 * s, None)); sh.port(n, x + 3 * s, y, 'r' if s > 0 else 'l')
    elif n in ('VIN_SENSE', 'DBG_TX', 'DBG_RX', 'ZC1N', 'ZC1P', 'ZC2N', 'ZC2P'):
        e = 24 if q > 20 else 12                       # clear of the flags next to them
        sh.w(f'U601.{q}', (x + e, None)); sh.name(n, x + e, y, 'l')

# ---- to the volume latches
sh.say('To the volume latches', 146, 41)
R = 150
for q, r, a, b, v in ((16, 'R602', 'M_SCLK', 'VOL_SCLK', '330R'), (17, 'R607', 'M_MISO', 'VOL_SDO', '10K'), (18, 'R603', 'M_MOSI', 'VOL_SDI', '330R'),
                      (28, 'R611', 'M_LF1', 'LATCH_F1', '330R'), (33, 'R612', 'M_LC1', 'LATCH_C1', '330R'), (37, 'R613', 'M_LF2', 'LATCH_F2', '330R'),
                      (19, 'R604', 'M_MUTEN', 'VOL_MUTEN', '1K'), (42, 'R614', 'M_LC2', 'LATCH_C2', '330R')):
    y = sh.at('U601', q)[1]
    if r == 'R607':
        k.res(r, b, a, v, R, y, 'r', 'row'); sh.w(f'U601.{q}', f'{r}.2'); sh.w(f'{r}.1', (172, None))
    else:
        k.res(r, a, b, v, R, y, 'l', 'row'); sh.w(f'U601.{q}', f'{r}.1'); sh.w(f'{r}.2', (172, None))
    sh.name(a, 107, y); sh.port(b, 172, y)
sh.say('Held low while the controller is in reset', 200, 41)
for i, (r, n) in enumerate((('R605', 'VOL_MUTEN'), ('R621', 'LATCH_F1'), ('R622', 'LATCH_C1'), ('R623', 'LATCH_F2'), ('R624', 'LATCH_C2'))):
    y = 47 + 3 * i
    k.res(r, n, 'GND', '10K', 230, y, 'l', 'row'); sh.port(n, 216, y, 'l'); sh.w((216, y), f'{r}.1'); sh.w(f'{r}.2', (238, None))
sh.w((238, 47), (238, 62)); sh.gnd(238, 62)
sh.say('Latch data out swings to 5 V:', 200, 73); sh.say('10K/15K brings it to 3.0 V.', 200, 76)
k.res('R608', 'M_MISO', 'GND', '15K', 212, 87); sh.w((204, 82), 'R608.1'); sh.name('M_MISO', 204, 82); sh.gnd(212, 92)

# ---- zero crossing: the two inputs of a comparator see the two legs through equal networks, so the bias cancels
sh.say('Zero crossing: COMP1 (channel 1) and COMP2 (channel 2) compare', 234, 103); sh.say('the two buffered legs. 47K and 22K are 0.1 %. 200 kHz filter.', 234, 106)
for i, (n, sn) in enumerate((('BUF1P', 'ZC1P'), ('BUF1N', 'ZC1N'), ('BUF2P', 'ZC2P'), ('BUF2N', 'ZC2N'))):
    x, y = 252 + 42 * (i % 2), 124 + 30 * (i // 2)
    k.res_prec(f'R{631+2*i}', n, sn, 47e3, x, y, 'l', '0603'); sh.port(n, x - 7, y, 'l'); sh.w((x - 7, y), f'R{631+2*i}.1')
    k.res_prec(f'R{632+2*i}', sn, 'VBZ', 22e3, x + 9, y - 6, 'd', '0603'); sh.w(f'R{632+2*i}.1', (None, y)); sh.w(f'R{632+2*i}.2', (None, y - 12))
    k.cap(f'C{631+i}', sn, '47p', x + 9, y + 5); sh.w((x + 9, y), f'C{631+i}.1'); sh.gnd(x + 9, y + 9)
    sh.w(f'R{631+2*i}.2', (x + 16, None)); sh.name(sn, x + 16, y, 'l')
    if i % 2:
        sh.w((x - 46, y - 12), (x + 9, y - 12)); sh.name('VBZ', x - 46, y - 12)
k.res('R641', '+3V3', 'VBZ', '1K', 252, 177); k.res('R642', 'VBZ', 'GND', '2K7', 252, 189); sh.up('+3V3', 252, 172); sh.w('R641.2', 'R642.1')
sh.w((252, 183), (288, 183)); sh.name('VBZ', 288, 183, 'l'); sh.say('2.41 V bias', 262, 177)
k.cap('C635', 'VBZ', '10u', 262, 189); k.cap('C636', 'VBZ', '100n', 276, 189)
for c in ('C635', 'C636'):
    sh.w(f'{c}.1', (None, 183)); sh.w(f'{c}.2', (None, 194))
sh.w((252, 194), (276, 194)); sh.gnd(252, 194)

# ---- FRAM, wired to pins 25 and 26
sh.say('FRAM keeps the volume: no battery, no practical write limit.', 146, 129)
y5, y6 = sh.at('U601', 25)[1], sh.at('U601', 26)[1]
sh.ic('OHDSP_IC_Memory:FM24CL16B', 'U602', 188, y5, {4: 'GND', 5: 'FRAM_SDA', 6: 'FRAM_SCL', 7: 'GND', 8: '+3V3'}, (190, y5 - 8), 'my', value='FM24CL16B-G')
sh.w('U601.25', 'U602.6'); sh.name('FRAM_SCL', 122, y5)
sh.w('U601.26', (174, None), (None, y5 - 2), 'U602.5'); sh.name('FRAM_SDA', 122, y6)
k.res('R616', '+3V3', 'FRAM_SCL', '4K7', 152, y5 - 6); sh.w('R616.2', (None, y5))
k.res('R615', '+3V3', 'FRAM_SDA', '4K7', 158, y5 - 6); sh.w('R615.2', (None, y6))
sh.w('R616.1', 'R615.1'); sh.up('+3V3', 155, y5 - 11)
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
