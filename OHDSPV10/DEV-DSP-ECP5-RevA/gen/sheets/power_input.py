"""Power_Input (page 2, refs 2xx): DC input, 5 V buck, external 5 V input and the +5V source jumper."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

sh = new_sheet('Power_Input', power_nets=RAILS)
k = Kit(sh)
sh.text('POWER INPUT AND 5 V SUPPLY', 20, 15, 3)

# ---- 7-18 V input (Streamer circuit)
sh.text('DC input 7-18 V: resettable fuse, then a series diode against reversed polarity.', 0, -10, 1.5)
sh.part(V1 + 'CONN_2x1', 'J201', 0, 0, {1: 'VIN_RAW', 2: 'GND'}, value='VIN 7-18V',
        fields={'Footprint': VFP + 'CONN-SCREW-2WAY-5mm-5.08mm', 'MPN': '2-way 5.08 mm screw terminal'})
sh.part(V1 + 'FUSE_20MM', 'F201', 0, 0, {1: 'VIN_RAW', 2: 'VIN_FUSED'}, value='PTC 2A 24V',
        fields={'Footprint': PFP + 'Fuse_1812_4532Metric', 'MPN': 'TBD: 1812 PTC, Ihold>=2A, Vmax>=24V'})
sh.part(V1 + 'SCHOTTKY_DIODE', 'D201', 0, 0, {1: 'VIN_FUSED', 2: 'VIN_DC'}, value='B340A',
        fields={'Footprint': VFP + 'DIODE-SMA', 'MPN': 'B340A-13-F (Diodes Inc)'})

# ---- 5.2 V buck
sh.text('5.2 V / 3 A, 500 kHz (RT open). EN: on at 5.4 V, off at 4.8 V. EN is 5.5 V max: never tie it to VIN_DC.', 200, -10, 1.5)
k.tps62933('U201', 200, 0, '5V', 'VIN_DC', '5V_EN', 'NC',
           ('6.8uH', '74439346068 (Wurth)', 'L_Wuerth_XHMI-6060'), '110K', '20K', ['22u16'] * 3, ('10u25', '100n50'))
k.res('R203', 'VIN_DC', '5V_EN', '300K', 200, 0)
k.res('R204', '5V_EN', 'GND', '82K', 200, 0)
sh.part(V1 + 'CP1', 'C210', 200, 0, {1: 'VIN_DC', 2: 'GND'}, value='100uF/35V', near='U201',
        fields={'Footprint': PFP + 'CP_Elec_8x10.5', 'MPN': '865060553006 (Wurth)'})

# ---- external 5 V and source select
sh.text('+5V source: jumper 1-2 = external 5 V on J202, 2-3 = on-board buck.', 0, 90, 1.5)
sh.part(V1 + 'CONN_2x1', 'J202', 0, 60, {1: '5V_EXT', 2: 'GND'}, value='5V IN (alt.)',
        fields={'Footprint': VFP + 'CONN-SCREW-2WAY-5mm-5.08mm', 'MPN': '2-way 5.08 mm screw terminal'})
sh.part(V1 + 'CONN_3x1', 'JP201', 0, 100, {1: '5V_EXT', 2: '+5V', 3: '5V_REG'}, value='5V SEL',
        fields={'Footprint': VFP + 'CONN_SIL_3', 'MPN': '3-way 2.54 mm header + shunt, 3 A'})
k.tp('TP201', '5V_REG', 100, 100)
k.tp('TP202', 'GND', 150, 100)
for n in ('GND', 'VIN_DC', '+5V'):
    sh.pwr_flag(n)
finish(sh, 'Power_Input')
