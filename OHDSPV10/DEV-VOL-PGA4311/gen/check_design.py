"""Check the exported netlist against facts written down separately from the sheet scripts. Run gen/check.sh first.

  1. PGA4311 pins against the TI data sheet (SBOS230A); both legs of a channel in one chip; audio path continuous per leg
  2. audio headers: V1 DAC pinout in, the same pinout out
  3. STM32 pins: each used function exists on that pin in KiCad's STM32G0B1CETx symbol
  4. every part has a footprint in our libraries and its pads match the symbol pins
  5. regulator dividers and sense networks give the intended voltages
"""
import collections, os, re, sys
G = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, G)
from sx import loads, kid, kids, walk
LIBS = os.path.join(G, '..', '..', '..', 'kicad-libs-v10')
t = loads(open(os.path.join(G, 'out', 'board.net'), encoding='utf8').read())[0]
errs = []
def expect(ok, msg):
    if not ok: errs.append(msg)
net, members = {}, collections.defaultdict(set)
for n in walk(t, 'net'):
    if not kid(n, 'name'): continue
    name = kid(n, 'name')[1]; name = name if name.startswith('unconnected') else name.split('/')[-1]
    for nd in kids(n, 'node'):
        k = kid(nd, 'ref')[1], kid(nd, 'pin')[1]; net[k] = name; members[name].add(k)
comps = {kid(c, 'ref')[1]: c for c in kids(kid(t, 'components'), 'comp')}
val = {r: kid(c, 'value')[1] for r, c in comps.items()}
def across(ref, n):
    a, b = net[ref, '1'], net[ref, '2']; return b if a == n else a if b == n else None
# 1, 2
AIN, AOUT = (3, 26, 10, 19), (5, 24, 8, 21)
for u, (a, b) in (('U301', (1, 2)), ('U401', (3, 4))):
    for pins, want in (((2, 4, 9, 11, 17, 18, 20, 25, 27), 'GND'), ((7, 22), '+5VA'), ((6, 23), '-5VA'), ((1,), 'PGA_MUTEN'), ((14,), 'PGA_CSN'), ((15,), 'PGA_SCLK')):
        for p in pins: expect(net[u, str(p)] == want, f'{u}.{p} is {net[u, str(p)]}, want {want}')
    expect(net[u, '12'] == net[u, '28'], f'{u} ZCEN not tied to VD+')
expect(net['U301', '16'] == net['U401', '13'], 'PGA daisy chain broken')
HP = {f'{c}{l}': str(4 + 4 * (c - 1) + 2 * (l == 'N')) for c in (1, 2, 3, 4) for l in 'PN'}
for leg, pin in HP.items():
    c = [m for m in members[net['J501', pin]] if m[0][0] == 'C']; expect(len(c) == 1, f'{leg}: input capacitor')
    n = across(c[0][0], net['J501', pin]); chip = [m for m in members[n] if m[0][0] == 'U']; expect(len(chip) == 1 and int(chip[0][1]) in AIN, f'{leg}: capacitor to chip')
    u, p = chip[0]; o = net[u, str(AOUT[AIN.index(int(p))])]
    r = [m[0] for m in members[o] if m[0].startswith('R5')]; expect(len(r) == 1, f'{leg}: output resistor')
    rl = [m for m in members[across(r[0], o)] if m[0][0] == 'K']; k, no = rl[0]
    expect(no in ('14', '24') and net[k, no[0] + '1'] == net['J502', pin] and net[k, no[0] + '2'] == 'GND', f'{leg}: relay')
    expect(u == ('U301' if leg[0] in '12' else 'U401'), f'{leg} in the wrong chip')
for j in ('J501', 'J502'):
    for p in range(1, 21):
        if str(p) not in HP.values(): expect(net[j, str(p)] == 'GND', f'{j}.{p} not GND')
# 3
sym = loads(open(os.path.join(LIBS, 'OHDSP_IC_MCUs', 'OHDSP_IC_MCUs.kicad_sym'), encoding='utf8').read())[0]
g0 = next(s for s in kids(sym, 'symbol') if s[1] == 'STM32G0B1CETx')
alt = {kid(p, 'number')[1]: [kid(p, 'name')[1]] + [a[1] for a in kids(p, 'alternate')] for p in walk(g0, 'pin')}
USE = {'U601': {11: 'ADC1_IN0', 13: 'USART2_TX', 14: 'USART2_RX', 16: 'SPI1_SCK', 17: 'SPI1_MISO', 18: 'SPI1_MOSI', 25: 'I2C2_SCL', 26: 'I2C2_SDA',
                29: 'USART1_TX', 32: 'USART1_RX', 43: 'TIM3_CH1', 44: 'TIM3_CH2', 45: 'I2C1_SCL', 46: 'I2C1_SDA'},
       'U701': {**{11 + i: f'ADC1_IN{i}' for i in range(12)}, 23: 'ADC1_IN15', 24: 'ADC1_IN16', 29: 'USART1_TX', 32: 'USART1_RX'}}
for u, d in USE.items():
    for p, f in d.items(): expect(any(a.startswith(f) for a in alt[str(p)]), f'{u}.{p}: no {f}'); expect(not net[u, str(p)].startswith('unconnected'), f'{u}.{p} open')
expect(net['U601', '29'] == net['U701', '32'] and net['U601', '32'] == net['U701', '29'], 'serial link not crossed')
# 4
for r, c in comps.items():
    fp = kid(c, 'footprint'); expect(fp is not None, f'{r}: no footprint')
    if fp is None: continue
    l, f = fp[1].split(':'); path = os.path.join(LIBS, 'Footprints', l + '.pretty', f + '.kicad_mod')
    expect(os.path.exists(path), f'{r}: {fp[1]} missing')
    if os.path.exists(path):
        pads = set(re.findall(r'\(pad "([^"]+)"', open(path, encoding='utf8').read())); pins = {p for q, p in net if q == r}
        expect(pads == pins, f'{r}: pads {sorted(pads ^ pins)} differ from the symbol')
# 5
R = lambda r: float(val[r].replace('K', '.')) * 1e3 if 'K' in val[r] else float(val[r].rstrip('R'))      # 47K, 2K7, 120R
sense = lambda v, top, bot, ref=0.: (v / R(top) + ref / R(bot)) / (1 / R(top) + 1 / R(bot))
BIAS = 3.3 * R('R752') / (R('R751') + R('R752'))
for what, v, lo, hi in (('+5VA', 1.21 * (1 + R('R201') / R('R202')) + 3e-6 * R('R201'), 4.85, 5.15), ('-5VA', 1.25 * (1 + R('R212') / R('R211')) + 65e-6 * R('R212'), 4.85, 5.15),
                        ('+5VD', 1.25 * (1 + R('R222') / R('R221')) + 50e-6 * R('R222'), 4.85, 5.15), ('PGA data to MCU', sense(5, 'R607', 'R608'), 2.4, 3.3),
                        ('sense at +5 V', sense(5, 'R711', 'R712', BIAS), 2.5, 3.28), ('sense at -5 V', sense(-5, 'R711', 'R712', BIAS), .02, .8),
                        ('+9 V sense', sense(9, 'R609', 'R610'), 1, 2.5), ('-5VA sense', sense(-5, 'R755', 'R756', 3.3), .3, 1.2)):
    print(f'{what}: {v:.2f} V'); expect(lo < v < hi, f'{what} = {v:.2f} V')
expect(not [n for n, m in members.items() if len(m) == 1 and not n.startswith('unconnected')], 'single-pin nets')
print(len(comps), 'parts'); print('\n'.join(errs) or 'all checks pass'); sys.exit(bool(errs))
