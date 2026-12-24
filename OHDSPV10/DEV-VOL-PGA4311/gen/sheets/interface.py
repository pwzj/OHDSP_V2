"""Interface (page 8, refs 8xx): host and link headers, knob, switches, LEDs, mounting holes."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *
sh = new_sheet('Interface', power_nets=RAILS, global_nets={'ENC_A', 'ENC_B', 'ENC_SW', 'HOST_SCL', 'HOST_SDA', 'HOST_MUTE', 'HOST_RSTN',
               'CFG0', 'CFG1', 'CFG2', 'CFG3', 'LED_STAT', 'LED_MUTE', 'LED_OK', 'LED_FAULT'})
k = Kit(sh)
sh.text('HOST, KNOB AND SWITCHES', 20, 15, 3)
sh.text('V2 I2C header, two in parallel so boards can be chained. The host has the pull-ups; fit R801/R802 only without one.', 0, -13, 1.5)
I2C = {'Footprint': VFP + 'CONN_DIL_2X4_BOX_1MM', 'MPN': '2x4 2.54 mm boxed header'}
for j, v in (('J801', 'I2C HOST'), ('J802', 'I2C LINK')):
    sh.part(V1 + 'CONN_02X04', j, 0, 0, {1: 'GND', 3: 'GND', 5: 'GND', 7: 'GND', 2: 'X_SDA', 4: 'X_SCL', 6: 'X_RSTN', 8: 'X_MUTE'},
            value=v, bus=True, fields=I2C)
k.res('R801', '+3V3', 'X_SDA', '4K7', dnp=True); k.res('R802', '+3V3', 'X_SCL', '4K7', dnp=True)
k.res('R803', 'X_SDA', 'HOST_SDA', '47R'); k.res('R804', 'X_SCL', 'HOST_SCL', '47R')
sh.text('MUTE high = muted. RST and MUTE are read as requests to mute: a host cannot reset this board.', 0, -10, 1.5)
k.res('R805', 'X_RSTN', 'HOST_RSTN', '1K'); k.res('R806', 'HOST_RSTN', '+3V3', '100K')
k.res('R807', 'X_MUTE', 'HOST_MUTE', '1K'); k.res('R808', 'HOST_MUTE', 'GND', '100K')
sh.text('Rotary encoder with push switch (common to GND).', 200, -13, 1.5)
sh.part(V1 + 'CONN_5x1', 'J803', 0, 0, {1: 'X_V33', 2: 'GND', 3: 'X_A', 4: 'X_B', 5: 'X_SW'}, value='KNOB',
        fields={'Footprint': VFP + 'CONN_SIL_5', 'MPN': '5-way 2.54 mm header'})
k.res('R811', '+3V3', 'X_V33', '47R')
for i, s in enumerate(('A', 'B', 'SW')):
    k.res(f'R{812+2*i}', f'X_{s}', f'ENC_{s}', '1K'); k.res(f'R{813+2*i}', f'ENC_{s}', '+3V3', '10K'); k.cap(f'C{801+i}', f'ENC_{s}', '10n')
sh.text('1-2: board address. 3: follow the link. 4: spare. On = low; the controller uses its own pull-ups.', 200, 60, 1.5)
sh.part('OHDSP_Discretes:SW_DIP_x04', 'SW801', 0, 0, {1: 'CFG0', 2: 'CFG1', 3: 'CFG2', 4: 'CFG3', 5: 'GND', 6: 'GND', 7: 'GND', 8: 'GND'},
        value='CONFIG', fields={'Footprint': 'OHDSP-Electromech:SW_DIP_SPSTx04_Slide_9.78x12.34mm_W7.62mm_P2.54mm', 'MPN': '4-way DIP switch'})
k.led(821, '+3V3', 'Green'); k.led(822, 'LED_STAT', 'Green'); k.led(823, 'LED_MUTE', 'Yellow'); k.led(824, 'LED_OK', 'Green'); k.led(825, 'LED_FAULT', 'Red')
for i in range(4):
    sh.part(V1 + 'MNT_HOLE', f'H{801+i}', 0, 0, {}, value='3.2mm', fields={'Footprint': VFP + 'MNT_HOLE_3.2mm'})
finish(sh, 'Interface')
