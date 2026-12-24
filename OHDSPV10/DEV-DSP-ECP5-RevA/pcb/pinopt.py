"""Choose FPGA balls that suit the layout: swaps signals inside their bank to remove crossings.

  <KiCad python> pcb/pinopt.py <placed.kicad_pcb> [seconds]      writes DEV-DSP-ECP5/hdl/boards/reva_layout_pins.json

Then run reva_pins.py --check, gen/generate.py and gen/check.sh, and place and route again. Clock pins, flash pins and
everything with a special function stay where they are.
"""
import sys, os, json, csv, math, random, time
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, '../../DEV-DSP-ECP5')
DB = os.environ.get('TRELLIS_DB', 'F:/FPGA-Tools/oss-cad-suite/share/trellis/database/ECP5')
def load(dev):
    j = json.load(open(f'{DB}/{dev}/iodb.json')); m = {(q['row'], q['col'], q['pio']): q for q in j['pio_metadata']}
    return {k: m[p['row'], p['col'], p['pio']] for k, p in j['packages']['CABGA381'].items()}
P85, P45 = load('LFE5U-85F'), load('LFE5U-45F')
bank = {k: m['bank'] for k, m in P85.items() if k in P45 and P45[k]['bank'] == m['bank'] and not m.get('function') and not P45[k].get('function')}
b = pcbnew.LoadBoard(sys.argv[1]); pads = {}; at = {}
for f in b.GetFootprints():
    for q in f.Pads():
        n = q.GetNetname(); c = q.GetPosition()
        if n and not n.startswith('unconn') and n != 'GND': pads.setdefault(n, []).append((f.GetReference(), q.GetNumber(), c.x / 1e6, c.y / 1e6))
        if f.GetReference() == 'U401': at[q.GetNumber()] = (c.x / 1e6, c.y / 1e6)
two = {}
for n, l in pads.items():
    for r, *_ in l: two.setdefault(r, set()).add(n)
def end(n, seen=()):
    """where a net finally goes, looking through series resistors"""
    for r, p, x, y in pads[n]:
        if r[0] in 'JU' and r != 'U401': return x, y, r, p
    for r, *_ in pads[n]:
        if r[0] == 'R' and r not in seen and len(two[r]) == 2:
            m = next(q for q in two[r] if q != n)
            if len(pads[m]) < 6:
                e = end(m, seen + (r,))
                if e: return e
    d = next((q for q in pads[n] if q[0] != 'U401'), None)
    return (d[2], d[3], d[0], d[1]) if d else None
bynet = {q[1]: n for n, l in pads.items() for q in l if q[0] == 'U401'}
sig = [r for r in csv.DictReader(open(D + '/FPGA-Pins-RevA.csv')) if r['Ball'] in bynet]
S = {}
for r in sig:
    e = end(bynet[r['Ball']]); move = r['Ball'] in bank and r['Sheet'] != 'FPGA_Config'
    if e: S[r['Signal']] = [r['Ball'], e, int(r['Bank']), move]
cx, cy = (sum(v[i] for v in at.values()) / len(at) for i in (0, 1))
names = list(S); used = {v[0] for v in S.values()}; pool = {k: [q for q, z in bank.items() if z == k] for k in set(bank.values())}
free = {k: [q for q in l if q not in used] for k, l in pool.items()}
far = lambda n: S[n][1][2] == 'U601' and int(S[n][1][3]) <= 27                 # memory pins on the far side: reached on the bottom layer
grp = {n: (1 if far(n) else 0) for n in names}
def cross(a, c, d, e):
    o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, c, d) * o(a, c, e) < 0 and o(d, e, a) * o(d, e, c) < 0
def depth(q): x, y = at[q]; return round(7.6 - max(abs(x - cx), abs(y - cy)), 2) / .8
def one(n):
    q, e, k, _ = S[n]; p = at[q]; d = depth(q)
    c = .12 * math.dist(p, e[:2]) + (.5 * abs(d - 3) if far(n) else .5 * d)
    return c + 2 * sum(1 for m in names if m != n and grp[m] == grp[n] and cross(p, e[:2], at[S[m][0]], S[m][1][:2]))
def total(): return sum(sum(1 for m in names if m > n and grp[m] == grp[n] and cross(at[S[n][0]], S[n][1][:2], at[S[m][0]], S[m][1][:2])) for n in names)
mv = [n for n in names if S[n][3]]; random.seed(1); print('movable', len(mv), 'of', len(names), 'crossings before', total())
t0 = time.time(); lim = float(sys.argv[2]) if len(sys.argv) > 2 else 40
while time.time() - t0 < lim:
    T = 3 * (1 - (time.time() - t0) / lim) ** 2 + .02
    n = random.choice(mv); k = S[n][2]; same = [m for m in mv if S[m][2] == k and m != n]; i = random.randrange(len(same) + len(free[k]))
    if i < len(same):
        m = same[i]; a = one(n) + one(m); S[n][0], S[m][0] = S[m][0], S[n][0]
        if random.random() >= math.exp(min(0, (a - one(n) - one(m)) / T)): S[n][0], S[m][0] = S[m][0], S[n][0]
    else:
        j = i - len(same); a = one(n); S[n][0], free[k][j] = free[k][j], S[n][0]
        if random.random() >= math.exp(min(0, (a - one(n)) / T)): S[n][0], free[k][j] = free[k][j], S[n][0]
print('crossings after', total())
json.dump({n: S[n][0] for n in names if S[n][3]}, open(D + '/hdl/boards/reva_layout_pins.json', 'w', newline='\n'), indent=1)
sys.stdout.flush(); os._exit(0)
