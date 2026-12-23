"""Check the exported netlist against sources other than the sheet scripts. Run gen/check.sh first (it makes out/board.net).

  python gen/check_design.py

  1. FPGA: every ball against ../DEV-DSP-ECP5/FPGA-Pins-RevA.csv, the supply balls, and RESERVED/unused balls left open
  2. STM32: every pin against the table in ../DEV-DSP-ECP5/Schematic-Design.md section 8
  3. every part has a footprint in our libraries, and its pads match the symbol's pins
  4. no net with a single pin
  5. feedback dividers give the intended voltages
"""
import collections, csv, os, re, sys
G = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, G)
from sx import loads, kid, kids, walk
DOC = os.path.join(G, '..', '..', 'DEV-DSP-ECP5')
FPL = os.path.join(G, '..', '..', '..', 'kicad-libs-v10', 'Footprints')
t = loads(open(os.path.join(G, 'out', 'board.net'), encoding='utf8').read())[0]
errs = []


def expect(ok, msg):
    if not ok:
        errs.append(msg)


net, size, func = {}, collections.Counter(), {}
for n in walk(t, 'net'):
    if not kid(n, 'name'):
        continue
    name = kid(n, 'name')[1].split('/')[-1]
    for nd in kids(n, 'node'):
        key = kid(nd, 'ref')[1], kid(nd, 'pin')[1]
        net[key] = name
        func[key] = kid(nd, 'pinfunction')[1] if kid(nd, 'pinfunction') else ''
        size[kid(n, 'name')[1]] += 1
comps = {kid(c, 'ref')[1]: c for c in kids(kid(t, 'components'), 'comp')}
is_open = lambda n: n is None or n.startswith('unconnected-')

# 1. FPGA
rename = {'mcu_rx': 'FPGA_RX', 'mcu_tx': 'FPGA_TX'}
want = {r['Ball']: rename.get(r['Signal']) or r['Signal'].upper().replace('[', '').replace(']', '')
        for r in csv.DictReader(open(os.path.join(DOC, 'FPGA-Pins-RevA.csv'), encoding='utf8'))}
want.update(R4='GND', U4='GND', T4='CFG_1', W3='FPGA_PROGRAMN', V3='FPGA_INITN', Y3='FPGA_DONE', U3='FPGA_CCLK',
            T5='JTAG_TCK', U5='JTAG_TMS', R5='JTAG_TDI', V4='JTAG_TDO')
RESERVED = 'W4 W5 W8 W9 W10 W11 W13 W14 W17 W18'.split()
symbol = loads(open(os.path.join(FPL, '..', 'OHDSP_IC_FPGA', 'OHDSP_IC_FPGA.kicad_sym'), encoding='utf8').read())[0]
balls = {kid(p, 'number')[1]: kid(p, 'name')[1] for p in walk(symbol, 'pin')}
count = collections.Counter()
for ball, name in balls.items():
    got = net.get(('U401', ball))
    if ball in want:
        expect(got == want[ball], f'FPGA {ball}: {got}, want {want[ball]}'); count['signal'] += 1
    elif name in ('VCC', 'VCCAUX', 'GND') or name.startswith('VCCIO'):
        rail = {'VCC': '+1V1', 'VCCAUX': '+2V5', 'GND': 'GND'}.get(name, '+3V3')
        expect(got == rail, f'FPGA {ball} {name}: {got}, want {rail}'); count[rail] += 1
    else:
        expect(is_open(got), f'FPGA {ball} {name}: {got}, want open')
        count['reserved' if ball in RESERVED else 'unused'] += 1
expect(set(RESERVED) == {b for b, n in balls.items() if n == 'RESERVED'}, 'RESERVED ball list differs')
print('FPGA', len(balls), 'balls:', dict(count))

# 2. STM32 against the design guide
guide = open(os.path.join(DOC, 'Schematic-Design.md'), encoding='utf8').read()
sec = guide[guide.index('## 8.'):guide.index('## 9.')]
later = re.compile(r'AUX\d|IR_IN|DISP_|ENC_')
alias = {'MCU_RX': 'FPGA_TX', 'SWCLK and BOOT0': 'SWCLK', 'NRST': 'MCU_NRST'}
seen = 0
for row in re.findall(r'^\|([^|]+)\|([^|]+)\|([^|]+)\|', sec, re.M):
    pins = [int(x) for x in re.findall(r'\d+', row[0])]
    if not pins:
        continue
    if '–' in row[0]:
        pins = list(range(pins[0], pins[1] + 1))
    sig = [s.replace('`', '').strip() for s in row[2].split(',')]
    for i, p in enumerate(pins):
        got = net.get(('U701', str(p))); seen += 1
        s = sig[min(i, len(sig) - 1)]
        if later.search(s):
            expect(is_open(got), f'STM32 {p}: {got}, want open ({s})')
        elif s.startswith('+3V3 through'):
            expect(got == 'MCU_VREF', f'STM32 {p}: {got}')
        elif s.startswith(('USB D', 'D+')):
            expect(got == ('USB_DP' if '+' in s else 'USB_DM'), f'STM32 {p}: {got}, want {s}')
        else:
            expect(got == alias.get(s, s), f'STM32 {p}: {got}, want {s}')
expect(seen == 48, f'STM32: {seen} pins in the guide table')
print('STM32', seen, 'pins')

# 3. footprints
pins_of = collections.defaultdict(set)
for lp in walk(t, 'libpart'):
    pins_of[kid(lp, 'lib')[1], kid(lp, 'part')[1]] = {kid(p, 'num')[1] for p in walk(kid(lp, 'pins') or [], 'pin')}
for ref, c in comps.items():
    fp = (kid(c, 'footprint') or [0, ''])[1]
    path = os.path.join(FPL, *fp.replace(':', '.pretty/').split('/')) + '.kicad_mod' if ':' in fp else ''
    if not os.path.exists(path):
        errs.append(f'{ref}: footprint "{fp}" not found'); continue
    pads = {p[1] for p in walk(loads(open(path, encoding='utf8').read())[0], 'pad')} - {''}
    src = kid(c, 'libsource')
    need = pins_of[kid(src, 'lib')[1], kid(src, 'part')[1]]
    expect(need <= pads, f'{ref}: symbol pins without a pad: {sorted(need - pads)[:8]}')
    expect(pads <= need or not need, f'{ref}: pads without a symbol pin: {sorted(pads - need)[:8]}')
print('footprints', len(comps), 'parts')

# 4. single-pin nets
for n, k in size.items():
    expect(k > 1 or n.startswith('unconnected-'), f'net {n} has one pin')

# 5. feedback dividers
val = lambda r: float(re.match(r'(\d+)K(\d*)', kid(comps[r], 'value')[1]).expand(r'\1.\g<2>0'))
for name, top, bot, v in (('5V', 'R201', 'R202', 5.2), ('3V3', 'R301', 'R302', 3.304), ('1V1', 'R311', 'R312', 1.1)):
    got = 0.8 * (1 + val(top) / val(bot))
    expect(abs(got - v) < 0.002, f'{name}: divider gives {got:.3f} V')
    print(f'{name}: {got:.3f} V')
print('\n'.join('FAIL ' + e for e in errs) or 'all checks passed')
sys.exit(bool(errs))
