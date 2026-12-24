"""Audio_IO (page 5, refs 5xx): audio headers with the V1 pinout and the output mute relays."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *
LEGS = [f'{c}{l}' for c in (1, 2) for l in 'PN']
sh = new_drawing('Audio_IO', power_nets=RAILS, global_nets={x + l for l in LEGS for x in ('IN', 'AO')} | {'RELAY_A', 'RELAY_B'})
k = Kit(sh)
sh.say('Audio Headers and Mute Relays', 16, 16, 3)
sh.say('Same pinout as the V1 DAC and BUF boards: 4/6 and 8/10 = channels 1 and 2, + then -. Channels 3 and 4 are not used: open on J501, GND on J502.', 16, 21)
sh.say('Relays released (power off, reset or fault): both legs of every output are connected to GND.', 16, 24)
OPEN = {12: 'NC', 14: 'NC', 16: 'NC', 18: 'NC'}
HDR = {'Footprint': VFP + 'CONN_DIL_2X10_BOX_1MM', 'MPN': '2x10 2.54 mm boxed header'}
gnd = {p: 'GND' for p in [1, 2, *range(3, 20, 2), 20]}


def header(ref, x, y, s, conns, name):
    """2x10 header; s = side of the signal pins (+1 right, -1 left). Both ground buses run down to GND."""
    sh.ic(V1 + 'CONN_02X10', ref, x, y, conns, (x - 3, y - 13), 0 if s > 0 else 'my', value=name, fields=HDR)
    for p in range(1, 20, 2):
        sh.w(f'{ref}.{p}', (x - 8 * s, None))
    for p in (2, 20) if s > 0 else (2, 12, 14, 16, 18, 20):
        sh.w(f'{ref}.{p}', (x + 8 * s, None))
    for q in (-8, 8):
        sh.w((x + q, y - 9), (x + q, y + 12)); sh.gnd(x + q, y + 12)


sh.say('Differential Inputs', 28, 38)
header('J501', 38, 54, 1, {**gnd, **OPEN, **{4 + 2 * i: f'IN{l}' for i, l in enumerate(LEGS)}}, 'FROM DAC')
for i, l in enumerate(LEGS):
    sh.w(f'J501.{4 + 2 * i}', (52, None)); sh.port(f'IN{l}', 52, 47 + 2 * i)

# ---- one relay per channel, + leg on the first contact, - leg on the second
hx, hy, KX = 296, 118, 190
sh.say('Differential Outputs', hx - 12, hy - 16)
header('J502', hx, hy, -1, {**gnd, **dict.fromkeys(OPEN, 'GND'), **{4 + 2 * i: f'OUT{l}' for i, l in enumerate(LEGS)}}, 'TO BUF / AMP')
for i in range(2):
    p, n, r, y, ref = f'{i+1}P', f'{i+1}N', 501 + 2 * i, 52 + 38 * i, f'K{501+i}'
    sh.ic('OHDSP_Discretes:Omron_G6K-2', ref, KX, y, {'A1': '+5VD', 'A2': 'COIL_N', '11': f'OUT{p}', '12': 'GND', '14': f'RLY{p}',
          '21': f'OUT{n}', '22': 'GND', '24': f'RLY{n}'}, (KX + 15, y + 2), value='G6K-2F-Y 5V')
    for leg, rr, yy, pin in ((n, r + 1, y - 19, 24), (p, r, y - 12, 14)):
        k.res_audio(f'R{rr}', f'AO{leg}', f'RLY{leg}', 142, yy)
        sh.port(f'AO{leg}', 130, yy, 'l'); sh.w((130, yy), f'R{rr}.1'); sh.name(f'RLY{leg}', 149, yy)
        sh.w(f'R{rr}.2', (sh.at(ref, pin)[0], None), f'{ref}.{pin}')
    sh.up('+5VD', *sh.at(ref, 'A1'))
    sh.w(f'{ref}.A2', (None, y + 8), (KX - 18, None)); sh.name('COIL_N', KX - 18, y + 8)
    sh.w(f'{ref}.12', (None, y - 8), (KX + 16, None), (None, y - 5)); sh.w(f'{ref}.22', (None, y - 8)); sh.gnd(KX + 16, y - 5)
    for leg, yy, pin, c in ((p, y + 8, 11, 0), (n, y + 11, 21, 1)):
        j = 2 * i + c
        lane = hx - 20 - 3 * j
        sh.w(f'{ref}.{pin}', (None, yy), (lane, None), (None, hy - 7 + 2 * j), f'J502.{4 + 2 * j}')
        sh.name(f'OUT{leg}', KX + 16, yy)

# ---- relay driver
sh.say('Relay Driver', 28, 92)
sh.say('Both transistors must be on to unmute: Q501 from the', 28, 96)
sh.say('controller, Q502 from the monitor.', 28, 99)
NM = {'Footprint': ICF + 'SOT-23-3', 'MPN': 'AO3400A (AOS)'}
for q, y, gate, drive, s, d, r in (('Q501', 144, 'RLY_GA', 'RELAY_A', 'RLY_MID', 'COIL_N', 511), ('Q502', 166, 'RLY_GB', 'RELAY_B', 'GND', 'RLY_MID', 513)):
    sh.ic(V1 + 'FET-N-GSD', q, 72, y, {1: gate, 2: s, 3: d}, (79, y - 1), 'mx', value='AO3400A', fields=NM)
    k.res(f'R{r}', drive, gate, '330R', 48, y, 'l'); k.res(f'R{r+1}', gate, 'GND', '10K', 58, y + 7)
    sh.port(drive, 39, y, 'l'); sh.w((39, y), f'R{r}.1'); sh.w(f'R{r}.2', f'{q}.1'); sh.name(gate, 60, y)
    sh.w((58, y), f'R{r+1}.1'); sh.gnd(58, y + 12)
sh.w('Q501.2', 'Q502.3'); sh.w((76, 155), (92, 155)); sh.name('RLY_MID', 78, 155); sh.pflag(92, 155)
sh.w('Q502.2', (None, 172)); sh.gnd(76, 172)
sh.part2(V1 + 'DIODE_1N4148', 'D501', 88, 128, {1: 'COIL_N', 2: 'COIL_D'}, 'd', value='1N4148W',
         fields={'Footprint': VFP + 'DIODE-SOD-123', 'MPN': '1N4148W-7-F (Diodes Inc)'})
k.res('R515', 'COIL_D', '+5VD', '47R', 88, 115, 'd')
sh.w('Q501.3', (None, 134), (88, None), 'D501.1'); sh.name('COIL_N', 78, 134)
sh.w('D501.2', 'R515.1'); sh.w((88, 122), (98, 122)); sh.name('COIL_D', 98, 122, 'l')
sh.w('R515.2', (None, 108)); sh.up('+5VD', 88, 108)
k.cap('C501', '+5VD', '10u', 104, 114); sh.w((88, 108), (104, 108), 'C501.1'); sh.gnd(104, 118)
sh.say('R515 lets the coil current fall faster,', 28, 114)
sh.say('so the relays release sooner.', 28, 117)
finish(sh, 'Audio_IO')
