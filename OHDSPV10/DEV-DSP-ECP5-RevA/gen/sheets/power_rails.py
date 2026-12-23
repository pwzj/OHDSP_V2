"""Power_Rails (page 3, refs 3xx): +3V3, +1V1, +2V5, +3.3VA, the supply links and the start-up supervisor."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

sh = new_sheet('Power_Rails', power_nets=RAILS, global_nets={'PWR_OK'})
k = Kit(sh)
sh.text('3.3 V, 1.1 V, 2.5 V AND CLEAN 3.3 V SUPPLIES', 20, 15, 3)

sh.text('+3V3, 3 A, 1.2 MHz (RT to GND). EN: on at 4.2 V, off at 3.75 V. R390 is NOT fitted at the factory.', 0, -10, 1.5)
k.tps62933('U301', 0, 0, '3V3', '+5V', '3V3_EN', 'GND',
           ('2.2uH', '74438357022 (Wurth)', 'L_Wuerth_MAPI-4030'), '36K', '11K5', ['22u10'] * 3, ('10u25', '100n50'))
k.res('R303', '+5V', '3V3_EN', '240K', 0, 0)
k.res('R304', '3V3_EN', 'GND', '91K', 0, 0)
k.link('R390', '3V3_REG', '+3V3', '0R link', '1206', 'RC1206JR-070RL')

sh.text('+1V1 (FPGA core), 3 A, 1.2 MHz. Feedback must be 0.1 %. R391 is NOT fitted at the factory; 2 mV per amp.', 200, -10, 1.5)
k.tps62933('U302', 200, 0, '1V1', '+5V', 'PWR_OK', 'GND',
           ('1.5uH', '74438357015 (Wurth)', 'L_Wuerth_MAPI-4030'), '7K5 0.1%', '20K 0.1%', ['47u'] * 2, ('10u25', '100n50'))
k.link('R391', '1V1_REG', '+1V1', '2mR 1% link', '1206', 'TBD: 2 mOhm 1 % 1206, >=0.5 W', 200, 0)

sh.text('Supervisor: PWR_OK goes high about 200 ms after +3V3 passes 2.93 V, and starts +1V1 and +2V5.', 0, 80, 1.5)
sh.part('OHDSP_IC_Power:TPS3839DBZ', 'U305', 0, 90, {1: 'GND', 2: 'PWR_OK', 3: '+3V3'}, value='TPS3839K33',
        fields={'MPN': 'TPS3839K33DBZR (TI)'})
k.res('R321', 'PWR_OK', 'GND', '100K', 0, 90)
k.cap('C330', '+3V3', '100n', 0, 90, near='U305')

sh.text('+2V5 (FPGA auxiliary). R392 is NOT fitted at the factory. Place FB301 at the FPGA.', 120, 80, 1.5)
sh.part('OHDSP_IC_Power:TLV75725PDBV', 'U303', 120, 90, {1: '+3V3', 2: 'GND', 3: 'PWR_OK', 4: 'NC', 5: '2V5_REG'}, value='TLV75725P')
k.cap('C331', '+3V3', '1u', 120, 90, near='U303')
k.cap('C332', '2V5_REG', '1u', 120, 90)
k.link('R392', '2V5_REG', '2V5_LINK', '0R link', '0805', 'RC0805JR-070RL', 120, 90)
k.bead('FB301', '2V5_LINK', '+2V5', 120, 120, 90)

sh.text('+3.3VA: clean supply for the oscillators and clock buffers. 5.5 V maximum input.', 240, 80, 1.5)
sh.part('OHDSP_IC_Power:LP5907MFX-3.3', 'U304', 240, 90, {1: '+5V', 2: 'GND', 3: '+5V', 4: 'NC', 5: '+3.3VA'}, value='LP5907MFX-3.3')
k.cap('C333', '+5V', '1u', 240, 90, near='U304')
k.cap('C334', '+3.3VA', '1u', 240, 90, near='U304')

sh.text('Power light and test points. TP302/TP303 measure across R391.', 0, 170, 1.5)
k.led(330, '+3V3', 'Green', 0, 180)
for i, n in enumerate(['3V3_REG', '1V1_REG', '+1V1', '2V5_REG', '+3V3', '+2V5', '+3.3VA', 'PWR_OK', 'GND']):
    k.tp(f'TP{301 + i}', n, i * 30, 180)
for n in ('+3V3', '+1V1', '+2V5'):
    sh.pwr_flag(n)
finish(sh, 'Power_Rails')
