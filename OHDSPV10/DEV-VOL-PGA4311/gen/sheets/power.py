"""Power (page 2, refs 2xx): +/-9 V input as on the V1 BUF board, +/-5 V analogue, 5 V relay/logic and 3.3 V."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *
sh = new_sheet('Power', power_nets=RAILS)
k = Kit(sh)
sh.text('POWER', 20, 15, 3)
SCREW = {'Footprint': VFP + 'CONN-SCREW-2WAY-5mm-5.08mm', 'MPN': '2-way 5.08 mm screw terminal'}
SOD = {'Footprint': VFP + 'DIODE-SOD-123', 'MPN': 'SS14L (V1 part)'}

sh.text('Input +/-8 V to +/-12 V, normally the +/-9 V of PSU-5V-6V-Dual9V. Series diodes protect against reversed wires.', 0, -13, 1.5)
sh.part(V1 + 'CONN_2x1', 'J201', 0, 0, {1: 'P9_IN', 2: 'GND'}, value='+9V IN', fields=SCREW)
sh.part(V1 + 'SCHOTTKY_DIODE', 'D201', 0, 0, {1: 'P9_IN', 2: 'P9_D'}, value='SS14L', fields=SOD)
k.elec('C201', 'P9_D', 'GND', '220u'); k.cap('C202', 'P9_D', '100n')
k.bead('FB201', 'P9_D', '+9VA')
k.elec('C203', '+9VA', 'GND', '220u'); k.cap('C204', '+9VA', '10u25')
sh.part(V1 + 'CONN_2x1', 'J202', 0, 0, {1: 'GND', 2: 'N9_IN'}, value='-9V IN', fields=SCREW)
sh.part(V1 + 'SCHOTTKY_DIODE', 'D202', 0, 0, {1: 'N9_D', 2: 'N9_IN'}, value='SS14L', fields=SOD)
k.elec('C205', 'GND', 'N9_D', '220u'); k.cap('C206', 'N9_D', '100n')
k.bead('FB202', 'N9_D', '-9VA')
k.elec('C207', 'GND', '-9VA', '220u'); k.cap('C208', '-9VA', '10u25')

sh.text('+5VA: the V1 DAC board circuit. 1.21 x (1 + 6K8/2K2) = 4.97 V.', 200, -13, 1.5)
sh.part(V1 + 'IC-REG-POS-TPS7A45xx', 'U201', 0, 0, {1: '+9VA', 2: '+9VA', 3: 'GND', 4: '+5VA', 5: 'P5A_ADJ'}, value='TPS7A4501DCQ',
        fields={'Footprint': VFP + 'IC-SOT223-6', 'MPN': 'TPS7A4501DCQR (TI)'})
k.cap('C211', '+9VA', '10u25', near='U201')
k.res('R201', '+5VA', 'P5A_ADJ', '6K8'); k.res('R202', 'P5A_ADJ', 'GND', '2K2')
k.elec('C212', '+5VA', 'GND', '47u', near='U201'); k.cap('C213', '+5VA', '10u', near='U201')

sh.text('-5VA: LM337. 1.25 x (1 + 360/120) = 5.0 V. The divider is also its minimum load.', 200, -10, 1.5)
sh.part('OHDSP_IC_Power:LM337_SOT223', 'U202', 0, 0, {1: 'N5A_ADJ', 2: '-9VA', 3: '-5VA'}, value='LM337IMP')
k.cap('C221', '-9VA', '10u25', near='U202')
k.res('R211', '-5VA', 'N5A_ADJ', '120R'); k.res('R212', 'N5A_ADJ', 'GND', '360R')
k.cap('C222', 'N5A_ADJ', '10u')
k.elec('C223', 'GND', '-5VA', '47u', near='U202'); k.cap('C224', '-5VA', '100n', near='U202')

sh.text('+5VD: relays and logic, kept apart from +5VA. 5.0 V.', 200, 90, 1.5)
sh.part(V1 + 'IC-REG-LM317MDCYR', 'U203', 0, 0, {1: 'P5D_ADJ', 2: '+5VD', 3: '+9VA'}, value='LM317MDCY',
        fields={'Footprint': VFP + 'IC-SOT-223', 'MPN': 'LM317MDCYR (TI)'})
k.cap('C231', '+9VA', '10u25', near='U203')
k.res('R221', '+5VD', 'P5D_ADJ', '120R'); k.res('R222', 'P5D_ADJ', 'GND', '360R')
k.elec('C232', '+5VD', 'GND', '47u', near='U203'); k.cap('C233', '+5VD', '100n', near='U203')

sh.text('+3V3: the V1 regulator.', 200, 93, 1.5)
sh.part(V1 + 'IC-REG-TLV1117LV', 'U204', 0, 0, {1: 'GND', 2: '+3V3', 3: '+5VD'}, value='TLV1117LV33',
        fields={'Footprint': VFP + 'IC-SOT-223', 'MPN': 'TLV1117LV33DCYR (TI)'})
k.cap('C241', '+5VD', '10u', near='U204'); k.cap('C242', '+3V3', '10u', near='U204'); k.cap('C243', '+3V3', '100n', near='U204')
for i, n in enumerate(('GND', '+5VA', '-5VA', '+5VD', '+3V3')):
    k.tp(f'TP{201+i}', n)
for n in ('GND', '+9VA', '-9VA', '+5VA', '+3V3'):
    sh.pwr_flag(n)
finish(sh, 'Power')
