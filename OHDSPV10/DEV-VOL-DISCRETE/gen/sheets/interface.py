"""Interface (page 8, refs 8xx): host and link headers, knob, switches, LEDs, mounting holes."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *
sh = new_drawing('Interface', power_nets=RAILS, global_nets={'ENC_A', 'ENC_B', 'ENC_SW', 'HOST_SCL', 'HOST_SDA', 'HOST_MUTE', 'HOST_RSTN',
                 'CFG0', 'CFG1', 'CFG2', 'CFG3', 'LED_STAT', 'LED_MUTE', 'LED_OK', 'LED_FAULT'})
k = Kit(sh)
sh.say('Host, Knob and Switches', 16, 16, 3)

# ---- I2C
sh.say('I2C Host and Link', 28, 30)
sh.say('V2 I2C header, two in parallel so boards can be chained. The host has the pull-ups; fit R801/R802 only without one.', 28, 34)
sh.say('MUTE high = muted. RST and MUTE are read as requests to mute: a host cannot reset this board.', 28, 37)
I2C = {'Footprint': VFP + 'CONN_DIL_2X4_BOX_1MM', 'MPN': '2x4 2.54 mm boxed header'}
SIG = ('X_SDA', 'X_SCL', 'X_RSTN', 'X_MUTE')
for j, v, y in (('J801', 'I2C HOST', 64), ('J802', 'I2C LINK', 94)):
    sh.ic(V1 + 'CONN_02X04', j, 38, y, {**{p: 'GND' for p in (1, 3, 5, 7)}, **{2 + 2 * i: n for i, n in enumerate(SIG)}}, (35, y - 7), value=v, fields=I2C)
    for p in (1, 3, 5, 7):
        sh.w(f'{j}.{p}', (30, None))
    sh.w((30, y - 3), (30, y + 6)); sh.gnd(30, y + 6)
    for i, n in enumerate(SIG):
        sh.name(n, 44, y - 3 + 2 * i)
# the link header joins the host header line by line
for i in range(4):
    x = 53 + 2 * i
    sh.w(f'J802.{2 + 2 * i}', (x, None), (None, 61 + 2 * i))
for i, (r, h, v) in enumerate((('R803', 'HOST_SDA', '47R'), ('R804', 'HOST_SCL', '47R'), ('R805', 'HOST_RSTN', '1K'), ('R807', 'HOST_MUTE', '1K'))):
    y = 61 + 2 * i
    k.res(r, SIG[i], h, v, 92, y, 'l', 'row'); sh.w(f'J801.{2 + 2 * i}', f'{r}.1'); sh.w(f'{r}.2', (112, None)); sh.port(h, 112, y)
for r, x, y in (('R801', 68, 61), ('R802', 76, 63)):
    k.res(r, '+3V3', SIG[0 if r == 'R801' else 1], '4K7', x, 53, dnp=True); sh.w(f'{r}.2', (None, y))
sh.w('R801.1', 'R802.1'); sh.up('+3V3', 72, 48)
k.res('R806', 'HOST_RSTN', '+3V3', '100K', 102, 53, 'd'); sh.w('R806.1', (None, 65)); sh.up('+3V3', 102, 48)
k.res('R808', 'HOST_MUTE', 'GND', '100K', 106, 75); sh.w('R808.1', (None, 67)); sh.gnd(106, 80)

# ---- knob
sh.say('Knob', 170, 30); sh.say('Rotary encoder with push switch (common to GND).', 170, 34)
sh.ic(V1 + 'CONN_5x1', 'J803', 280, 57, {1: 'X_V33', 2: 'GND', 3: 'X_A', 4: 'X_B', 5: 'X_SW'}, (279, 52), value='KNOB',
      fields={'Footprint': VFP + 'CONN_SIL_5', 'MPN': '5-way 2.54 mm header'})
k.res('R811', '+3V3', 'X_V33', '47R', 274, 50); sh.up('+3V3', 274, 45); sh.w('R811.2', (None, 57), 'J803.1')
sh.w('J803.2', (272, None), (None, 76)); sh.gnd(272, 76)
for i, s in enumerate(('A', 'B', 'SW')):
    y, n, up, cx = 61 + 2 * i, f'ENC_{s}', 194 + 8 * i, 218 + 14 * i
    k.res(f'R{812+2*i}', f'X_{s}', n, '1K', 262, y, 'r', 'row'); sh.w(f'J803.{3+i}', f'R{812+2*i}.1')
    sh.w(f'R{812+2*i}.2', (182, None)); sh.port(n, 182, y, 'l')
    k.res(f'R{813+2*i}', n, '+3V3', '10K', up, 53, 'd'); sh.w(f'R{813+2*i}.1', (None, y))
    k.cap(f'C{801+i}', n, '10n', cx, 74); sh.w(f'C{801+i}.1', (None, y))
sh.w((194, 48), (210, 48)); sh.up('+3V3', 202, 48); sh.w((218, 78), (246, 78)); sh.gnd(218, 78)

# ---- switches
sh.say('Configuration', 170, 98)
sh.say('1-2: board address. 3: follow the link. 4: spare.', 170, 102); sh.say('On = low; the controller uses its own pull-ups.', 170, 105)
sh.ic('OHDSP_Discretes:SW_DIP_x04', 'SW801', 198, 120, {1: 'CFG0', 2: 'CFG1', 3: 'CFG2', 4: 'CFG3', 5: 'GND', 6: 'GND', 7: 'GND', 8: 'GND'},
      value='CONFIG', fields={'Footprint': 'OHDSP-Electromech:SW_DIP_SPSTx04_Slide_9.78x12.34mm_W7.62mm_P2.54mm', 'MPN': '4-way DIP switch'})
for i in range(4):
    sh.w(f'SW801.{1+i}', (188, None)); sh.port(f'CFG{i}', 188, sh.at('SW801', 1 + i)[1], 'l')
    sh.w(f'SW801.{5+i}', (208, None))
sh.w((208, 116), (208, 126)); sh.gnd(208, 126)

# ---- LEDs
sh.say('Status LEDs', 28, 144)
for i, (n, drive, colour, what) in enumerate(((821, '+3V3', 'Green', 'Power'), (822, 'LED_STAT', 'Green', 'Status'), (823, 'LED_MUTE', 'Yellow', 'Muted'),
                                             (824, 'LED_OK', 'Green', 'Monitor OK'), (825, 'LED_FAULT', 'Red', 'Fault'))):
    x = 42 + 38 * i
    sh.say(what, x + 1, 148)
    k.res(f'R{n}', drive, f'D{n}_A', '1K', x + 6, 156, 'l'); sh.w((x, 156), f'R{n}.1')
    sh.up(drive, x, 156) if drive == '+3V3' else sh.port(drive, x, 156, 'l')
    sh.part2(V1 + 'LED', f'D{n}', x + 14, 164, {1: f'D{n}_A', 2: 'GND'}, 'u', value=colour, fields={'Footprint': VFP + 'SMD-0603-LED', 'MPN': f'{colour} 0603 LED'})
    sh.w(f'R{n}.2', (x + 22, None)); sh.w((x + 14, 156), f'D{n}.1'); sh.name(f'D{n}_A', x + 22, 156, 'l'); sh.gnd(x + 14, 168)

sh.say('Mounting Holes', 28, 188)
for i in range(4):
    sh.ic(V1 + 'MNT_HOLE', f'H{801+i}', 32 + 14 * i, 200, {}, (29 + 14 * i, 194), value='3.2mm', fields={'Footprint': VFP + 'MNT_HOLE_3.2mm'})
finish(sh, 'Interface')
