"""Power (page 2, refs 2xx): +/-9 V input as on the V1 BUF board, +/-5 V analogue, 5 V relay/logic and 3.3 V.
Drawn as on V1: each supply is a ladder from input to output, the negative supplies upside down."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *
sh = new_drawing('Power', power_nets=RAILS)
k = Kit(sh)
SCREW = {'Footprint': VFP + 'CONN-SCREW-2WAY-5mm-5.08mm', 'MPN': '2-way 5.08 mm screw terminal'}
SOD = {'Footprint': VFP + 'DIODE-SOD-123', 'MPN': 'SS14L (V1 part)'}
sh.say('Power Supplies', 16, 16, 3)
sh.say('Input +/-8 V to +/-12 V, normally the +/-9 V of PSU-5V-6V-Dual9V. Series diodes protect against reversed wires.', 16, 21)

# ---- +9 V input filter
T, B = 40, 60
sh.say('+9V Input', 18, 43)
sh.ic(V1 + 'CONN_2x1', 'J201', 24, 48, {1: 'P9_IN', 2: 'GND'}, (17, 53.5), 'my', value='+9V IN', fields=SCREW)
sh.w('J201.1', (30, None), (None, T), (36, None)); sh.name('P9_IN', 30, T)
sh.w('J201.2', (30, None), (None, B), (122, None))
sh.part2(V1 + 'SCHOTTKY_DIODE', 'D201', 40, T, {1: 'P9_IN', 2: 'P9_D'}, 'l', value='SS14L', fields=SOD)
k.elec('C201', 'P9_D', 'GND', '220u', 52, 50); k.cap('C202', 'P9_D', '100n', 64, 50)
k.bead('FB201', 'P9_D', '+9VA', 82, T)
sh.w('D201.2', 'FB201.1'); sh.name('P9_D', 45, T)
k.elec('C203', '+9VA', 'GND', '220u', 91, 50); k.cap('C204', '+9VA', '10u25', 103, 50)
sh.w('FB201.2', (122, None)); sh.up('+9VA', 122, T); sh.gnd(122, B); sh.pflag(114, T)
for r in ('C201', 'C202', 'C203', 'C204'):
    sh.vert(r, sh.at(r, 1)[0], T, B)
sh.say('Filtered +9V', 114, 34)

# ---- -9 V input filter
T, B = 80, 100
sh.say('-9V Input', 18, 83)
sh.ic(V1 + 'CONN_2x1', 'J202', 24, 88, {1: 'GND', 2: 'N9_IN'}, (17, 93.5), 'my', value='-9V IN', fields=SCREW)
sh.w('J202.1', (30, None), (None, T), (122, None))
sh.w('J202.2', (30, None), (None, B), (36, None)); sh.name('N9_IN', 30, B)
sh.part2(V1 + 'SCHOTTKY_DIODE', 'D202', 40, B, {1: 'N9_D', 2: 'N9_IN'}, 'r', value='SS14L', fields=SOD)
k.elec('C205', 'GND', 'N9_D', '220u', 52, 90); k.cap('C206', 'N9_D', '100n', 64, 90, 'd')
k.bead('FB202', 'N9_D', '-9VA', 82, B)
sh.w('D202.1', 'FB202.1'); sh.name('N9_D', 45, B)
k.elec('C207', 'GND', '-9VA', '220u', 91, 90); k.cap('C208', '-9VA', '10u25', 103, 90, 'd')
sh.w('FB202.2', (122, None)); sh.down('-9VA', 122, B); sh.gnd(122, T); sh.pflag(114, B); sh.pflag(114, T)
for r in ('C205', 'C206', 'C207', 'C208'):
    sh.vert(r, sh.at(r, 1)[0], T, B)
sh.say('Filtered -9V', 114, 106)

# ---- +5 V analogue
T, B = 40, 62
sh.say('+5VA: the V1 DAC board circuit. 1.21 x (1 + 6K8/2K2) = 4.97 V', 158, 33)
sh.ic(V1 + 'IC-REG-POS-TPS7A45xx', 'U201', 188, T, {1: '+9VA', 2: '+9VA', 3: 'GND', 4: '+5VA', 5: 'P5A_ADJ'}, value='TPS7A4501DCQ',
      fields={'Footprint': VFP + 'IC-SOT223-6', 'MPN': 'TPS7A4501DCQR (TI)'})
sh.up('+9VA', 158, T); sh.w((158, T), 'U201.2'); sh.w('U201.1', (184, None), (None, T))
k.cap('C211', '+9VA', '10u25', 166, 51)
k.res('R201', '+5VA', 'P5A_ADJ', '6K8', 219, 45); k.res('R202', 'P5A_ADJ', 'GND', '2K2', 219, 57)
sh.w('U201.5', (213, None), (None, 51), (219, None), (229, None)); sh.name('P5A_ADJ', 229, 51, 'l'); sh.w('R201.2', 'R202.1')
k.elec('C212', '+5VA', 'GND', '47u', 234, 51); k.cap('C213', '+5VA', '10u', 246, 51)
sh.w('U201.4', (264, T)); sh.up('+5VA', 264, T); sh.pflag(257, T)
sh.w((166, B), (264, B)); sh.gnd(264, B); sh.w('U201.3', (None, B))
for r in ('C211', 'C212', 'C213'):
    sh.vert(r, sh.at(r, 1)[0], T, B)

# ---- -5 V analogue
T, B = 80, 106
sh.say('-5VA: LM337. 1.25 x (1 + 360/120) = 5.0 V. The divider is also its minimum load.', 158, 75)
sh.ic('OHDSP_IC_Power:LM337_SOT223', 'U202', 194, B, {1: 'N5A_ADJ', 2: '-9VA', 3: '-5VA'}, (190, B + 5), value='LM337IMP')
sh.down('-9VA', 158, B); sh.w((158, B), 'U202.2')
k.cap('C221', '-9VA', '10u25', 166, 93, 'd')
k.res('R211', '-5VA', 'N5A_ADJ', '120R', 212, 101, 'd'); k.res('R212', 'N5A_ADJ', 'GND', '360R', 212, 88, 'd')
k.cap('C222', 'N5A_ADJ', '10u', 222, 88, 'd')
sh.w('U202.1', (None, 95), (212, None), (222, None), 'C222.1'); sh.name('N5A_ADJ', 196, 95); sh.w('R211.2', 'R212.1')
sh.w('C222.2', (None, T)); sh.w('R212.2', (None, T))
k.elec('C223', 'GND', '-5VA', '47u', 238, 93); k.cap('C224', '-5VA', '100n', 250, 93, 'd')
sh.w('U202.3', (266, B)); sh.down('-5VA', 266, B); sh.w((166, T), (266, T)); sh.gnd(266, T)
for r in ('C221', 'C223', 'C224'):
    sh.vert(r, sh.at(r, 1)[0], T, B)

# ---- +5 V relays and logic, then 3.3 V
T, B = 130, 154
sh.say('+5VD: relays and logic, kept apart from +5VA. 1.25 x (1 + 360/120) = 5.0 V', 18, 123)
sh.up('+9VA', 24, T)
sh.ic(V1 + 'IC-REG-LM317MDCYR', 'U203', 50, T, {1: 'P5D_ADJ', 2: '+5VD', 3: '+9VA'}, value='LM317MDCY',
      fields={'Footprint': VFP + 'IC-SOT-223', 'MPN': 'LM317MDCYR (TI)'})
sh.w((24, T), 'U203.3'); k.cap('C231', '+9VA', '10u25', 31, 142)
k.res('R221', '+5VD', 'P5D_ADJ', '120R', 78, 135); k.res('R222', 'P5D_ADJ', 'GND', '360R', 78, 149)
sh.w('U203.1', (None, 142), (78, None)); sh.name('P5D_ADJ', 60, 142); sh.w('R221.2', 'R222.1')
k.elec('C232', '+5VD', 'GND', '47u', 90, 142); k.cap('C233', '+5VD', '100n', 102, 142)
sh.say('+3V3: the V1 regulator', 138, 123)
sh.up('+5VD', 120, T); k.cap('C241', '+5VD', '10u', 126, 142)
sh.ic(V1 + 'IC-REG-TLV1117LV', 'U204', 144, T, {1: 'GND', 2: '+3V3', 3: '+5VD'}, value='TLV1117LV33',
      fields={'Footprint': VFP + 'IC-SOT-223', 'MPN': 'TLV1117LV33DCYR (TI)'})
sh.w('U203.2', 'U204.3'); sh.w('U204.1', (None, B))
k.cap('C242', '+3V3', '10u', 172, 142); k.cap('C243', '+3V3', '100n', 186, 142)
sh.w('U204.2', (206, T)); sh.up('+3V3', 206, T); sh.pflag(199, T)
sh.w((31, B), (206, B)); sh.gnd(206, B)
for r in ('C231', 'C232', 'C233', 'C241', 'C242', 'C243'):
    sh.vert(r, sh.at(r, 1)[0], T, B)

# ---- test points
sh.say('Test Points', 18, 172)
for i, n in enumerate(('GND', '+5VA', '-5VA', '+5VD', '+3V3')):
    x = 22 + 22 * i
    k.tp(f'TP{201+i}', n, x + 5, 184); sh.w((x, 184), f'TP{201+i}.1')
    (sh.down if n in ('GND', '-5VA') else sh.up)(n, x, 184)
finish(sh, 'Power')
