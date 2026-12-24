"""Check the exported netlist against facts written down separately from the sheet scripts. Run gen/check.sh first.

  1. chip pinouts: ADG1434, 74HCT595 and dual op-amps, typed in here from their data sheets
  2. every leg traced from input header to relay: resistors, switches, op-amps and latch bits, then the gain of all 121 volume codes
  3. both legs of a bit in one ADG1434 and on one latch output; mute state of the coarse switches
  4. STM32 functions against KiCad's STM32G0B1CETx symbol; every footprint exists and fits its symbol; divider voltages
"""
import collections, math, os, re, sys
G = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, G)
from sx import loads, kid, kids, walk
import values as V
LIBS = os.path.join(G, '..', '..', '..', 'kicad-libs-v10')
t = loads(open(os.path.join(G, 'out', 'board.net'), encoding='utf8').read())[0]
errs = []
def expect(ok, msg):
    if not ok: errs.append(msg)
net, full, members = {}, {}, collections.defaultdict(set)
for n in walk(t, 'net'):
    if not kid(n, 'name'): continue
    name = kid(n, 'name')[1]
    for nd in kids(n, 'node'):
        k = kid(nd, 'ref')[1], kid(nd, 'pin')[1]; net[k] = name; members[name].add(k)
short = lambda n: n if n.startswith('unconnected') else n.split('/')[-1]
comps = {kid(c, 'ref')[1]: c for c in kids(kid(t, 'components'), 'comp')}
val = {r: kid(c, 'value')[1] for r, c in comps.items()}
def ohms(r):
    v = val[r].split()[0]; return float(v.rstrip('R')) if v.endswith('R') else float(v.replace('K', '.')) * 1e3
def far(ref, n):
    a, b = net[ref, '1'], net[ref, '2']; return b if a == n else a
on = lambda n, kind: sorted({m for m in members[n] if m[0][0] == kind})
# 1
SPDT = {'3': ('1', '2', '4'), '8': ('10', '9', '7'), '13': ('11', '12', '14'), '18': ('20', '19', '17')}      # D: IN, SA, SB
AMP = {'2': ('3', '1'), '6': ('5', '7')}                                                                       # -: +, out
QOUT = ['15', '1', '2', '3', '4', '5']
for r, v in val.items():
    want = {'ADG1434': {'16': '+5VA', '5': '-5VA', '6': 'GND'}, 'OPA1656': {'8': '+5VA', '4': '-5VA'}, 'OPA1612': {'8': '+5VA', '4': '-5VA'}, '74HCT595PW': {'8': 'GND'}}.get(v, {})
    for p, w in want.items(): expect(short(net[r, p]) == w, f'{r}.{p} is {net[r, p]}, want {w}')
    if v == '74HCT595PW': expect(net[r, '16'] == net[r, '10'] and short(net[r, '16']).startswith('VL'), f'{r} supply or clear')
chain, n = [], None
u = next(m for m in members[next(x for x in members if short(x) == 'VOL_SDI')] if m[1] == '14')[0]
while u:
    chain.append(u); nxt = [m[0] for m in members[net[u, '9']] if m[1] == '14' and val[m[0]] == '74HCT595PW']; u = nxt[0] if nxt else None
expect(len(chain) == 4 and short(net[chain[-1], '9']) == 'VOL_SDO', f'latch chain {chain}')
expect([short(net[u, '12']) for u in chain] == ['LATCH_F1', 'LATCH_C1', 'LATCH_F2', 'LATCH_C2'], 'latch order')
# 2, 3
def stage(line, latch, first):
    """summing stage fed by `line`: returns output net, fixed gain resistor, {bit: (ohms, chip)}, feedback ohms"""
    fixed, bits, vg = [], {}, None
    amps = {}
    for r, _ in on(line, 'R'):
        o = far(r, line)
        sw = [m for m in members[o] if val[m[0]] == 'ADG1434' and m[1] in SPDT]
        if sw:
            (q, d), = sw; i, a, b = SPDT[d]
            expect(short(net[q, b]) == 'GND', f'{q}.{b} not GND'); expect(vg in (None, net[q, a]), f'{q}.{a} summing node'); vg = net[q, a]
            src = [m for m in members[net[q, i]] if val[m[0]] == '74HCT595PW']; expect(len(src) == 1 and src[0][0] == latch, f'{q}.{i} latch')
            bits[QOUT.index(src[0][1])] = (ohms(r), q, i)
    for r, _ in on(line, 'R'):
        if far(r, line) == vg: fixed.append((r, ohms(r)))
    (u, m), = [x for x in members[vg] if x[0][0] == 'U' and val[x[0]].startswith('OPA')]
    p, o = AMP[m]; expect(short(net[u, p]) == 'GND', f'{u}.{p} not GND'); out = net[u, o]
    rf = [ohms(r) for r, _ in on(vg, 'R') if far(r, vg) == out]; cf = [c for c, _ in on(vg, 'C') if far(c, vg) == out]
    expect(len(rf) == 1 and len(cf) == 1, f'{u} feedback')
    expect(sorted(bits) == list(range(6)), f'{line} bits')
    return out, [x for r, x in fixed if far(r, line) != out], bits, rf[0]
HP, legs, worst = {'1P': '4', '1N': '6', '2P': '8', '2N': '10'}, {}, 0
code = V.table()
for leg, pin in HP.items():
    n0 = net['J501', pin]; (c, _), = on(n0, 'C'); n1 = far(c, n0)
    (u, p), = [m for m in members[n1] if m[0][0] == 'U']; mi, o = {'3': ('2', '1'), '5': ('6', '7')}[p]
    expect(val[u] == 'OPA1656' and net[u, mi] == net[u, o], f'{leg} buffer'); expect(any(far(r, n1) == 'GND' for r, _ in on(n1, 'R')), f'{leg} bias')
    lf, lc = chain[0:2] if leg[0] == '1' else chain[2:4]
    mid, fx, A, rf1 = stage(net[u, o], lf, True); out, none, B, rf2 = stage(mid, lc, False)
    expect(len(fx) == 1 and not none, f'{leg} fixed resistors {fx} {none}'); legs[leg] = (A, B)
    g = lambda f, c: rf1 * (1 / fx[0] + sum(1 / (A[k][0] + V.RON) for k in range(6) if f >> k & 1)) * rf2 * sum(1 / (B[k][0] + V.RON) for k in range(6) if c >> k & 1)
    ref = g(*code[0])
    for i, (f, c) in enumerate(code[:-1]): worst = max(worst, abs(20 * math.log10(g(f, c) / ref) + i / 2))
    expect(g(*code[-1]) == 0, f'{leg}: last code is not mute')
    for k in range(6): expect(any(far(r, net[B[k][1], B[k][2]]) == 'GND' for r, _ in on(net[B[k][1], B[k][2]], 'R')), f'{leg} B{k+1} pull-down')
    (r, _), = [m for m in on(out, 'R') if m[0].startswith('R5')]; (k, no), = [m for m in members[far(r, out)] if m[0][0] == 'K']
    expect(no in ('14', '24') and net[k, no[0] + '1'] == net['J502', pin] and net[k, no[0] + '2'] == 'GND', f'{leg}: relay')
    expect(20 * math.log10(ref) < 1 and 20 * math.log10(ref) > -1, f'{leg}: 0 dB code gives {20*math.log10(ref):.2f} dB'); zero = 20 * math.log10(ref)
print(f'gain at code 0: {zero:+.2f} dB; largest error over 120 steps and 4 legs: {worst:.3f} dB'); expect(worst < .11, 'gain steps')
for ch in '12':
    for a, b in zip(legs[ch + 'P'], legs[ch + 'N']):
        for k in range(6): expect(a[k][:2] == b[k][:2], f'channel {ch} bit {k+1}: legs differ')
for ch, u in (('1', chain[1]), ('2', chain[3])):
    d = [m for m in members[net[u, '13']] if m[0][0] == 'Q']; expect(len(d) == 1 and d[0][1] == '3' and short(net[d[0][0], '1']) == 'VOL_MUTEN' and net[d[0][0], '2'] == 'GND', f'{u} output enable')
    expect(any(short(far(r, net[u, '13'])) == f'VL{ch}' for r, _ in on(net[u, '13'], 'R')), f'{u} output enable pull-up')
expect(all(net[chain[i], '13'] == 'GND' for i in (0, 2)), 'fine latch output enable')
for p in range(1, 21):
    if str(p) not in HP.values(): expect(net['J502', str(p)] == 'GND', f'J502.{p} not GND'); expect(net['J501', str(p)] == 'GND' or p in (12, 14, 16, 18), f'J501.{p} not GND')
# 4
sym = loads(open(os.path.join(LIBS, 'OHDSP_IC_MCUs', 'OHDSP_IC_MCUs.kicad_sym'), encoding='utf8').read())[0]
g0 = next(s for s in kids(sym, 'symbol') if s[1] == 'STM32G0B1CETx')
alt = {kid(p, 'number')[1]: [kid(p, 'name')[1]] + [a[1] for a in kids(p, 'alternate')] for p in walk(g0, 'pin')}
def through(p):      # net beyond the series resistor of an MCU pin
    return {short(far(r, net['U601', str(p)])) for r, _ in on(net['U601', str(p)], 'R')}
USE = {'U601': {11: 'COMP1_INM', 12: 'COMP1_INP', 13: 'COMP2_INM', 14: 'COMP2_INP', 16: 'SPI1_SCK', 17: 'SPI1_MISO', 18: 'SPI1_MOSI', 21: 'ADC1_IN10', 22: 'USART3_TX',
                23: 'USART3_RX', 25: 'I2C2_SCL', 26: 'I2C2_SDA', 28: 'TIM1_CH1', 33: 'TIM1_CH4', 37: 'TIM2_CH1', 42: 'TIM2_CH2', 29: 'USART1_TX', 32: 'USART1_RX', 43: 'TIM3_CH1',
                44: 'TIM3_CH2', 45: 'I2C1_SCL', 46: 'I2C1_SDA'},
       'U701': {**{11 + i: f'ADC1_IN{i}' for i in range(8)}, 23: 'ADC1_IN15', 24: 'ADC1_IN16', 29: 'USART1_TX', 32: 'USART1_RX'}}
for u, d in USE.items():
    for p, f in d.items(): expect(any(a.startswith(f) for a in alt[str(p)]), f'{u}.{p}: no {f}'); expect(not net[u, str(p)].startswith('unconnected'), f'{u}.{p} open')
for p, w in {28: 'LATCH_F1', 33: 'LATCH_C1', 37: 'LATCH_F2', 42: 'LATCH_C2', 16: 'VOL_SCLK', 18: 'VOL_SDI', 17: 'VOL_SDO', 19: 'VOL_MUTEN', 11: 'BUF1N', 12: 'BUF1P', 13: 'BUF2N', 14: 'BUF2P'}.items():
    expect(w in through(p), f'U601.{p} does not reach {w}')
expect(net['U601', '29'] == net['U701', '32'] and net['U601', '32'] == net['U701', '29'], 'serial link not crossed')
for r, c in comps.items():
    fp = kid(c, 'footprint'); expect(fp is not None, f'{r}: no footprint')
    if fp is None: continue
    l, f = fp[1].split(':'); path = os.path.join(LIBS, 'Footprints', l + '.pretty', f + '.kicad_mod')
    expect(os.path.exists(path), f'{r}: {fp[1]} missing')
    if os.path.exists(path):
        pads = set(re.findall(r'\(pad "([^"]+)"', open(path, encoding='utf8').read())); pins = {p for q, p in net if q == r}
        expect(pads == pins, f'{r}: pads {sorted(pads ^ pins)} differ from the symbol')
R = ohms
sense = lambda v, top, bot, ref=0.: (v / R(top) + ref / R(bot)) / (1 / R(top) + 1 / R(bot))
BIAS, BZ = 3.3 * R('R752') / (R('R751') + R('R752')), 3.3 * R('R642') / (R('R641') + R('R642'))
for what, v, lo, hi in (('+5VA', 1.21 * (1 + R('R201') / R('R202')) + 3e-6 * R('R201'), 4.85, 5.15), ('-5VA', 1.25 * (1 + R('R212') / R('R211')) + 65e-6 * R('R212'), 4.85, 5.15),
                        ('+5VD', 1.25 * (1 + R('R222') / R('R221')) + 50e-6 * R('R222'), 4.85, 5.15), ('latch data to MCU', sense(5, 'R607', 'R608'), 2.4, 3.3),
                        ('monitor sense at +5 V', sense(5, 'R711', 'R712', BIAS), 2.5, 3.28), ('monitor sense at -5 V', sense(-5, 'R711', 'R712', BIAS), .02, .8),
                        ('comparator at 0 V', sense(0, 'R631', 'R632', BZ), 1.4, 1.9), ('comparator at +5 V', sense(5, 'R631', 'R632', BZ), 2.5, 3.28),
                        ('+9 V sense', sense(9, 'R609', 'R610'), 1, 2.5), ('-5VA sense', sense(-5, 'R755', 'R756', 3.3), .3, 1.2)):
    print(f'{what}: {v:.2f} V'); expect(lo < v < hi, f'{what} = {v:.2f} V')
expect(not [n for n, m in members.items() if len(m) == 1 and not n.startswith('unconnected')], 'single-pin nets')
print(len(comps), 'parts'); print('\n'.join(errs) or 'all checks pass'); sys.exit(bool(errs))
