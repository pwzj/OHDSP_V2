"""Route the board made by place.py: python route.py in.kicad_pcb out.kicad_pcb work-folder [seconds]   (KiCad's Python)

Layers: F.Cu signals and local power copper, In1 ground, In2 power areas, B.Cu signals. Needs router.exe in the work folder:
  g++ -O3 -std=c++17 -march=native -mthreads -static -o <work>/router.exe router/router.cpp
"""
import sys, os, math, json, subprocess, collections
import pcbnew
from floorplan import *
src, dst, work = sys.argv[1:4]; T1 = float(sys.argv[4]) if len(sys.argv) > 4 else 60
MM = 1e6; OX, OY = ORIGIN
F, G, P, B = 0, 1, 3, 5                      # the router's layer numbers; 2 and 4 stay unused
KL = {F: pcbnew.F_Cu, G: pcbnew.In1_Cu, P: pcbnew.In2_Cu, B: pcbnew.B_Cu}
b = pcbnew.LoadBoard(src)
# ---------------------------------------------------------------- pads (board coordinates)
pads = []
for f in b.GetFootprints():
    for q in f.Pads():
        ls = [l for l, k in KL.items() if q.IsOnLayer(k) and q.IsOnCopperLayer()]
        poly = pcbnew.SHAPE_POLY_SET(); q.TransformShapeToPolygon(poly, KL[ls[0]] if ls else pcbnew.F_Cu, 0, 20000, pcbnew.ERROR_OUTSIDE)
        pts = [(poly.Outline(0).CPoint(i).x / MM - OX, poly.Outline(0).CPoint(i).y / MM - OY) for i in range(poly.Outline(0).PointCount())] if poly.OutlineCount() else []
        c = q.GetPosition(); n = q.GetNetname()
        pads.append(dict(ref=f.GetReference(), num=q.GetNumber(), net='' if n.startswith('unconnected') else n, x=c.x / MM - OX, y=c.y / MM - OY,
                         layers=ls, drill=max(q.GetDrillSizeX(), q.GetDrillSizeY()) / MM, npth=q.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH, poly=pts))
nets = {p['net'].split('/')[-1]: p['net'] for p in pads if p['net']}
# ---------------------------------------------------------------- copper areas: net, layer, polygon, priority, solid pads
rect = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
ZONES = [('GND', G, rect(.4, .4, W - .4, H - .4), 0, 0), ('+3V3', P, rect(.4, .4, W - .4, H - .4), 0, 0)]
fx, fy = FPGA
ZONES += [('+1V1', P, [(fx - 3.1, fy - 3.1), (fx + 3.1, fy - 3.1), (fx + 3.1, 60.4), (fx + .5, 65.4), (39.4, 65.4), (39.4, 60.4), (fx - 3.1, 57.4)], 5, 0),
          ('+5V', P, [(60.4, 60.2), (68.6, 60.2), (68.6, 99.4), (64.4, 99.4), (64.4, 90.0), (60.4, 86.0)], 5, 1),
          ('+3.3VA', P, rect(10.0, 16.4, 28.8, 43.4), 5, 0)]
def buckzones(u, x, y, s, vin, sw, reg, lx, half, out, ytop=-.4, ivia=-2.4):
    t = lambda pts: [(x + s * a, y + s * c) for a, c in pts]
    i, o = lx - half, lx + half
    return [(vin, F, t([(-7.2, ivia), (-2.9, ivia), (-2.9, -1.0), (-1.55, -1.0), (-1.55, .05), (-.45, .05), (-.45, .45), (-7.2, .45)]), 20, 1),
            (sw, F, t([(.4, .6), (1.7, .33), (2.9, .33), (2.9, 1.6 - 1.85), (i + .55, 1.6 - 1.85), (i + .55, 1.6 + 1.85), (3.0, 1.6 + 1.85), (1.7, 1.1), (.4, .92)]), 21, 1),
            (reg, F, t([(o - .55, ytop), (out, ytop), (out, 1.3), (o + .7, 1.3), (o + .7, 1.6 + 1.85), (o - .55, 1.6 + 1.85)]), 20, 1)]
ZONES += buckzones('U201', 81.0, 83.6, -1, 'VIN_DC', '5V_SW', '5V_REG', 6.4, 2.0, 17.2, -1.2, -1.0)
ZONES += buckzones('U302', 58.0, 63.6, -1, '+5V', '1V1_SW', '1V1_REG', 5.3, 1.19, 14.6)
ZONES += buckzones('U301', 58.0, 76.0, -1, '+5V', '3V3_SW', '3V3_REG', 5.3, 1.19, 17.0)
ZONES += [('VIN_DC', F, [(87.0, 83.1), (93.6, 83.1), (93.6, 85.2), (87.0, 85.2)], 22, 1), ('VIN_DC', F, rect(88.4, 71.6, 90.2, 84.0), 23, 1), ('VIN_DC', F, rect(81.4, 71.6, 89.4, 75.6), 24, 1),
          ('VIN_FUSED', F, [(95.2, 82.6), (98.9, 82.6), (98.9, 89.0), (93.2, 89.0), (93.2, 86.4), (95.2, 86.4)], 20, 1),
          ('VIN_RAW', F, [(87.6, 91.6), (98.0, 90.9), (98.0, 93.0), (91.6, 95.4), (87.6, 95.4)], 20, 1),
          ('5V_REG', F, rect(63.9, 84.0, 70.0, 88.4), 25, 1), ('5V_REG', F, rect(66.9, 88.0, 70.4, 99.3), 26, 1),
          ('5V_EXT', B, [(62.0, 99.4), (62.0, 95.9), (76.5, 95.9), (76.5, 91.9), (80.4, 91.9), (80.4, 99.4)], 20, 1),
          ('+1V1', F, rect(39.6, 60.9, 42.0, 65.2), 20, 1), ('+3V3', F, rect(36.9, 73.2, 39.6, 78.0), 20, 1)]
ZONES = [(nets[n], l, p, pr, s) for n, l, p, pr, s in ZONES]
def inside(x, y, p):
    r = False
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: r = not r
    return r
def area(x, y, l):
    """the net whose copper area covers a point"""
    c = [(pr, n) for n, k, p, pr, _ in ZONES if k == l and inside(x, y, p)]
    return max(c)[1] if c else None
def segd(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; l = dx * dx + dy * dy; t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / l)) if l else 0
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
def polyd(x, y, p): return 0 if inside(x, y, p) else min(segd(x, y, *a, *c) for a, c in zip(p, p[1:] + p[:1]))
# ---------------------------------------------------------------- vias that carry supply current: net, rectangle, pitch
STITCH = [('+1V1', (39.8, 60.9, 41.9, 62.0), .7), ('+1V1', (39.8, 64.2, 41.9, 65.2), .7), ('+3V3', (36.9, 73.0, 39.6, 74.2), .7), ('+3V3', (36.9, 76.8, 39.6, 78.0), .7),
          ('+5V', (61.4, 65.0, 64.8, 65.7), .7), ('+5V', (61.4, 77.4, 64.8, 78.1), .7)]
for x, y in ((81.0, 83.6), (58.0, 63.6), (58.0, 76.0)):
    STITCH += [('GND', (x + .3, y - 3.6, x + 7.6, y - 2.6), 1.0), ('GND', (x - 16, y - 3.6, x - 8, y - 3.6), 2.0), ('GND', (x + 1.0, y - 2.4, x + 1.9, y - .8), .7)]
fixed = [(nets[n], round(x, 1), round(y, 1)) for n, x, y in CORE_VIAS]
for n, (x0, y0, x1, y1), st in STITCH:
    y = y0
    while y <= y1 + 1e-6:
        x = x0
        while x <= x1 + 1e-6:
            q = (round(x, 1), round(y, 1))
            if all(math.dist(q, v[1:]) >= .65 for v in fixed) and all(polyd(*q, p['poly']) > (.27 if p['net'] == nets[n] else .37) for p in pads if p['poly'] and abs(p['x'] - x) < 5 and abs(p['y'] - y) < 5) \
               and (n == 'GND' or area(*q, P) == nets[n]) and area(*q, F) in (None, nets[n]): fixed.append((nets[n], *q))
            x += st
        y += st
# ---------------------------------------------------------------- router input
L = ['G 0 0 %d %d 0.1' % (W * 10 + 1, H * 10 + 1)]; ids = {}; npad = 0
def nid(n): return ids.setdefault(n, len(ids) + 1)
def poly(net, mask, p, pad=0, tht=0, c=(0, 0)):
    global npad
    L.append('P %d %d %d 0 %d %.4f %.4f %d ' % (net, mask, tht, pad, *c, len(p)) + ' '.join('%.4f %.4f' % q for q in p))
    if pad: npad += 1; return npad - 1
def goal(net, l, x, y, r, p):
    global npad
    L.append('Z %d %d %.4f %.4f %g %d ' % (nid(net), l, x, y, r, len(p)) + ' '.join('%.4f %.4f' % q for q in p)); npad += 1
    for m, k, o, pr, _ in ZONES:                       # not where another supply's area lies on top
        if k == l and m != n and pr > 0 and l == P: L.append('N 0.4 %d ' % len(o) + ' '.join('%.4f %.4f' % q for q in o))
    return npad - 1
ALL = 63; e = .35
for r in (rect(-1, -1, W + 1, e), rect(-1, H - e, W + 1, H + 1), rect(-1, -1, e, H + 1), rect(W - e, -1, W + 1, H + 1)): poly(-5, ALL, r)
for i, p in enumerate(pads):
    if p['drill']: L.append('H %.4f %.4f %.4f' % (p['x'], p['y'], p['drill'] / 2))
    if p['npth'] or p['ref'][:3] == 'H10':
        r = max(p['drill'] / 2 + .2, 3.0 if p['ref'][:3] == 'H10' else 0)
        poly(-3, ALL, [(p['x'] + r * math.cos(t * math.pi / 8), p['y'] + r * math.sin(t * math.pi / 8)) for t in range(16)]); continue
    if p['poly'] and p['layers']: p['id'] = poly(nid(p['net']) if p['net'] else -100 - i, ALL if p['drill'] else sum(1 << l for l in p['layers']), p['poly'], 1, int(p['drill'] > 0), (p['x'], p['y']))
for n, l, p, pr, s in ZONES:
    if l in (F, B): poly(nid(n), 1 << l, p)
for v in fixed: L.append('V %d %.4f %.4f' % (nid(v[0]), *v[1:]))
bynet = collections.defaultdict(list)
for p in pads:
    if p['net'] and 'id' in p: bynet[p['net']].append(p)
tasks = []
def task(ty, net, hw, lc, pd, vc=8, prox=.1):
    c = [-1] * 6
    for l, v in lc.items(): c[l] = v
    L.append('T %s %d %d %g %g %g %s %d %s' % (ty, len(tasks), nid(net), hw, prox, vc, ' '.join('%g' % v for v in c), len(pd), ' '.join(map(str, pd)))); tasks.append((net, hw))
short = lambda n: n.split('/')[-1]
WIDE = {'+2V5': .1, '2V5_LINK': .15, '2V5_REG': .15, 'MCU_VREF': .1, 'X801_VDD': .1, 'X802_VDD': .1, 'USB_VBUS': .15, '+3.3VA': .1}
for n, q in sorted(bynet.items()):
    z = [v for v in ZONES if v[0] == n]
    if not z:
        if len(q) > 1:
            q.sort(key=lambda p: p['ref'] == 'U401')
            hw = WIDE.get(short(n), .05); task('S', n, hw, {F: 1, B: 1}, [p['id'] for p in q])
        continue
    zl = {v[1] for v in z}; main = next((l for l in (G, P, F, B) if l in zl))
    for p in q:
        if any(l in zl and area(p['x'], p['y'], l) == n for l in p['layers']): continue          # already in its copper area
        cand = [v for v in z if v[1] == main]; best = min(cand, key=lambda v: polyd(p['x'], p['y'], v[2])); d = polyd(p['x'], p['y'], best[2])
        g = goal(n, main, p['x'], p['y'], d + 5, best[2])
        small = p['ref'] == 'U401' or min(max(a[k] for a in p['poly']) - min(a[k] for a in p['poly']) for k in (0, 1)) < .32
        hw = WIDE.get(short(n), .05 if small else .1)
        task('Sr', n, hw, {F: 1, B: 1, main: 40}, [p['id'], g], 6)      # the inner layers are for landing on, not for tracks
open(work + '/r.in', 'w').write('\n'.join(L) + '\n')
r = subprocess.run([work + '/router.exe', work + '/r.in', work + '/r.out', '60', str(T1), str(T1 / 2)], capture_output=True, text=True)
open(work + '/r.log', 'w').write(r.stderr)
print('\n'.join(x for x in r.stderr.splitlines() if x.startswith(('it', 'loaded', 'finish', 'best', 'dropped')))[-900:])
# ---------------------------------------------------------------- write the copper
R = open(work + '/r.out').read().split('\n'); i = 0; tr = []; vi = {(v[0], v[1], v[2]) for v in fixed}; opened = []
while i < len(R) and R[i]:
    _, k, _, ok, n, w = R[i].split(); net, hw = tasks[int(k)]
    if ok == '0': opened.append(short(net))
    for j in range(int(n)):
        q = R[i + 1 + j].split()[1:]; pt = [(int(q[a]), float(q[a + 1]), float(q[a + 2])) for a in range(0, len(q), 3)]
        a = 0
        while a < len(pt) - 1:
            if pt[a][0] != pt[a + 1][0]: vi.add((net, round(pt[a][1], 2), round(pt[a][2], 2))); a += 1; continue
            c = a + 1; d = lambda u, v: (round(v[1] - u[1], 2), round(v[2] - u[2], 2)); s = d(pt[a], pt[c])
            while c + 1 < len(pt) and pt[c + 1][0] == pt[a][0] and d(pt[c], pt[c + 1]) == s: c += 1
            tr.append((net, pt[a][0], hw * 2, pt[a][1:], pt[c][1:])); a = c
    i += 1 + int(n)
print('OPEN', len(opened), collections.Counter(opened).most_common(60))
# vias of one net that nearly touch become one via and two short tracks
keep = {}
for v in sorted(vi, key=lambda v: v not in set(fixed)):
    l = keep.setdefault(v[0], []); w = next((w for w in l if math.dist(w[1:], v[1:]) < .46), None)
    if w is None: l.append(v)
    else: tr += [(v[0], k, .1, v[1:], w[1:]) for k in (F, B)]
vi = {v for l in keep.values() for v in l}
tr = list(dict.fromkeys(tr))
json.dump(dict(tracks=tr, vias=sorted(vi), open=opened), open(work + '/routed.json', 'w'))
# widen: signals to 0.15, supplies to 0.5 mm, wherever the clearance allows
import numpy as np
WANT = {'+2V5': .5, '2V5_LINK': .6, '2V5_REG': .6, 'MCU_VREF': .3, 'X801_VDD': .3, 'X802_VDD': .3, 'USB_VBUS': .5, '+3.3VA': .4, '+3V3': .3, '+5V': .5, '+1V1': .4, 'GND': .3, '5V_REG': .4, '3V3_REG': .3, '1V1_REG': .3, 'VIN_DC': .3}
def segseg(a, O):
    '''distance from segment a to each segment in O (rows of x0 y0 x1 y1)'''
    def pd(px, py, x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0; l = np.maximum(dx * dx + dy * dy, 1e-12); t = np.clip(((px - x0) * dx + (py - y0) * dy) / l, 0, 1)
        return np.hypot(px - x0 - t * dx, py - y0 - t * dy)
    x0, y0, x1, y1 = O.T; d = np.minimum(np.minimum(pd(x0, y0, *a), pd(x1, y1, *a)), np.minimum(pd(a[0], a[1], x0, y0, x1, y1), pd(a[2], a[3], x0, y0, x1, y1)))
    s = lambda ax, ay, bx, by, cx, cy: (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    hit = (s(*a, x0, y0) * s(*a, x1, y1) < 0) & (s(x0, y0, x1, y1, a[0], a[1]) * s(x0, y0, x1, y1, a[2], a[3]) < 0); d[hit] = 0
    return d
W2 = {}
for l in (F, B):
    ob, on, oh = [], [], []
    for k, p in enumerate(pads):
        if p['npth']: ob.append((p['x'], p['y'], p['x'], p['y'])); on.append(-1); oh.append(p['drill'] / 2 + .1); continue
        if l not in p['layers']: continue
        for a, c in zip(p['poly'], p['poly'][1:] + p['poly'][:1]): ob.append((*a, *c)); on.append(ids.get(p['net'], -100 - k)); oh.append(0)
    for v in vi: ob.append((v[1], v[2], v[1], v[2])); on.append(ids[v[0]]); oh.append(.25)
    m = [i for i, t in enumerate(tr) if t[1] == l and t[3] != t[4]]; n0 = len(ob)
    for i in m: ob.append((*tr[i][3], *tr[i][4])); on.append(ids[tr[i][0]]); oh.append(tr[i][2] / 2)
    ob, on, oh = np.array(ob, float), np.array(on), np.array(oh, float)
    for j in sorted(range(len(m)), key=lambda j: -WANT.get(short(tr[m[j]][0]), .15)):
        i = m[j]; n = tr[i][0]; a = ob[n0 + j]; q = on != ids[n]
        q &= (np.minimum(ob[:, 0], ob[:, 2]) < max(a[0], a[2]) + 1) & (np.maximum(ob[:, 0], ob[:, 2]) > min(a[0], a[2]) - 1) & (np.minimum(ob[:, 1], ob[:, 3]) < max(a[1], a[3]) + 1) & (np.maximum(ob[:, 1], ob[:, 3]) > min(a[1], a[3]) - 1)
        lim = min([WANT.get(short(n), .15) / 2] + list(segseg(tuple(a), ob[q]) - oh[q] - .11)) if q.any() else WANT.get(short(n), .15) / 2
        w = max(tr[i][2], math.floor(lim * 200) / 100); oh[n0 + j] = w / 2; W2[i] = round(w, 2)
tr = [(t[0], t[1], W2.get(i, t[2]), t[3], t[4]) for i, t in enumerate(tr)]
print('width share: ' + ', '.join(f'{w:g}: {sum(math.dist(t[3], t[4]) for t in tr if lo <= t[2] < hi):.0f} mm' for w, lo, hi in ((.1, 0, .12), (.12, .12, .15), (.15, .15, .2), (.2, .2, 9))))
NN = {str(k): v for k, v in b.GetNetsByName().items()}; vec = lambda x, y: pcbnew.VECTOR2I(round((x + OX) * MM), round((y + OY) * MM)); mm = lambda v: round(v * MM)
for n, l, w, a, c in tr:
    if a == c or l not in (F, B, P): continue
    t = pcbnew.PCB_TRACK(b); t.SetStart(vec(*a)); t.SetEnd(vec(*c)); t.SetWidth(mm(w)); t.SetLayer(KL[l]); t.SetNet(NN[n]); b.Add(t)
for n, x, y in sorted(vi):
    v = pcbnew.PCB_VIA(b); v.SetPosition(vec(x, y)); v.SetWidth(mm(.5)); v.SetDrill(mm(.2)); v.SetNet(NN[n]); b.Add(v)
for n, l, p, pr, solid in ZONES + [(nets['GND'], F, rect(.4, .4, W - .4, H - .4), 0, 0), (nets['GND'], B, rect(.4, .4, W - .4, H - .4), 0, 0)]:
    z = pcbnew.ZONE(b); z.SetLayer(KL[l]); z.SetNet(NN[n]); z.SetAssignedPriority(pr); o = z.Outline(); o.NewOutline()
    for q in p: o.Append(vec(*q))
    z.SetLocalClearance(mm(.1 if l in (G, P) else .15)); z.SetMinThickness(mm(.1 if l in (G, P) else .15)); z.SetThermalReliefGap(mm(.2)); z.SetThermalReliefSpokeWidth(mm(.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetZoneName(short(n) + ' ' + b.GetLayerName(KL[l])); b.Add(z)
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(dst, b); print('tracks', len(tr), 'vias', len(vi)); sys.stdout.flush(); os._exit(0)
