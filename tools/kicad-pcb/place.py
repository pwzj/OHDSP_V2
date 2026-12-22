"""Create the Streamer PCB from the schematic netlist and place every part.

DESTRUCTIVE: rewrites Streamer-STM32MP257F.kicad_pcb. Do not run it again once the board has been edited or routed by hand.

  <KiCad python> tools/kicad-pcb/place.py <repo root> <netlist.net> <ev1.json> <out.kicad_pcb>

Main parts come from floorplan.py. Passives around the PMIC, MPU, DDR4 and Ethernet PHY are pulled to the pad positions
ST uses on the EV1; the rest are pulled to the pins they serve. Each part goes to the cheapest spot that is free.
"""
import sys, os, re, json, math, collections
import numpy as np
import pcbnew
from floorplan import *
root, netfile, evfile, out = sys.argv[1:5]
sys.path.insert(0, os.path.join(root, 'tools/kicad-gen'))
MM = 1e6
G = 0.1                                     # grid
MARGIN = 6                                  # grid margin round the board, mm
NX, NY = int((W + 2 * MARGIN) / G), int((H + 2 * MARGIN) / G)
GAP = 0.05                                  # extra space between courtyards

# ---------------------------------------------------------------- netlist
def parse(s):
    tok = re.compile(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)')
    st = [[]]
    for m in tok.finditer(s):
        if m[2] == '(':
            st.append([])
        elif m[2] == ')':
            x = st.pop(); st[-1].append(x)
        else:
            st[-1].append(m[1].replace('\\"', '"').replace('\\\\', '\\') if m[1] is not None else m[3])
    return st[0][0]
def kids(n, k): return [c for c in n if isinstance(c, list) and c and c[0] == k]
def val(n, k, d=''):
    c = kids(n, k)
    return c[0][1] if c and len(c[0]) > 1 else d
nl = parse(open(netfile, encoding='utf8').read())
comps, netof = {}, {}
for c in kids(kids(nl, 'components')[0], 'comp'):
    sp = kids(c, 'sheetpath')[0]
    props = {val(p, 'name'): val(p, 'value') for p in kids(c, 'property')}
    fields = {}
    for f in (kids(kids(c, 'fields')[0], 'field') if kids(c, 'fields') else []):
        fields[val(f, 'name')] = f[2] if len(f) > 2 and isinstance(f[2], str) else ''
    comps[val(c, 'ref')] = dict(value=val(c, 'value'), fp=val(c, 'footprint'), props=props, fields=fields,
        sheet=val(sp, 'names'), path=val(sp, 'tstamps') + kids(c, 'tstamps')[0][1], ds=val(c, 'datasheet'), desc=val(c, 'description'))
pinsof = collections.defaultdict(list)
for n in kids(kids(nl, 'nets')[0], 'net'):
    for p in kids(n, 'node'):
        netof[val(p, 'ref'), val(p, 'pin')] = val(n, 'name')
        pinsof[val(n, 'name')].append((val(p, 'ref'), val(p, 'pin')))
comps['J701']['fp'] = comps['J701']['fp'] or 'OHDSP-Electromech:M2_KeyE_Socket_2230'

# ---------------------------------------------------------------- board
board = pcbnew.BOARD()
board.SetCopperLayerCount(6)
for l, n in ((pcbnew.In1_Cu, 'In1.GND'), (pcbnew.In2_Cu, 'In2.Sig'), (pcbnew.In3_Cu, 'In3.PWR'), (pcbnew.In4_Cu, 'In4.GND')):
    board.SetLayerName(l, n)
board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER); board.SetLayerType(pcbnew.In3_Cu, pcbnew.LT_POWER); board.SetLayerType(pcbnew.In4_Cu, pcbnew.LT_POWER)
def pt(x, y): return pcbnew.VECTOR2I(round((x + ORIGIN[0]) * MM), round((y + ORIGIN[1]) * MM))
cs = [(0, 0), (W, 0), (W, H), (0, H)]
for a, b in zip(cs, cs[1:] + cs[:1]):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(pt(*a)); s.SetEnd(pt(*b))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(round(0.1 * MM)); board.Add(s)
board.GetDesignSettings().SetAuxOrigin(pt(0, H)); board.GetDesignSettings().SetGridOrigin(pt(0, 0))
nets = {}
for n in pinsof:
    nets[n] = pcbnew.NETINFO_ITEM(board, n); board.Add(nets[n])

def load(fpid):
    lib, name = fpid.split(':')
    f = pcbnew.FootprintLoad(os.path.join(root, 'kicad-libs-v10/Footprints', lib + '.pretty'), name)
    assert f, fpid
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    return f
class P: pass
parts = {}
def body(f):
    """local courtyard box; without a courtyard: pads + fab/silk graphics + 0.05"""
    cy = f.GetCourtyard(pcbnew.F_CrtYd)
    if cy.OutlineCount():
        b = cy.BBox(); m = 0
    else:
        b = None; m = 0.05
        for i in list(f.Pads()) + [g for g in f.GraphicalItems() if g.GetClass() == 'PCB_SHAPE' and g.GetLayer() in (pcbnew.F_SilkS, pcbnew.F_Fab)]:
            q = i.GetBoundingBox()
            if b is None: b = pcbnew.BOX2I(q.GetPosition(), q.GetSize())
            else: b.Merge(q)
    return (b.GetLeft() / MM - m, b.GetTop() / MM - m, b.GetRight() / MM + m, b.GetBottom() / MM + m)
for r, c in comps.items():
    f = load(c['fp']); p = P()
    f.SetReference(r); f.SetValue(c['value']); f.SetPath(pcbnew.KIID_PATH(c['path']))
    f.SetSheetname(c['sheet']); f.SetSheetfile(c['props'].get('Sheetfile', ''))
    f.SetDNP('dnp' in c['props'])
    f.SetExcludedFromBOM('exclude_from_bom' in c['props'])
    for k, v in c['fields'].items():
        if k not in ('Footprint', 'Datasheet', 'Description', 'Reference', 'Value'):
            f.SetField(k, v)
            for fld in f.GetFields():
                if fld.GetName() == k: fld.SetVisible(False); fld.SetLayer(pcbnew.F_Fab)
    if c['ds']: f.GetField(pcbnew.FIELD_T_DATASHEET).SetText(c['ds'])
    if c['desc']: f.GetField(pcbnew.FIELD_T_DESCRIPTION).SetText(c['desc'])
    p.f, p.ref, p.sheet, p.box = f, r, c['sheet'], body(f)
    p.pads = [(q.GetNumber(), q.GetPosition().x / MM, q.GetPosition().y / MM, netof.get((r, q.GetNumber()), '')) for q in f.Pads() if q.GetNumber()]
    tht = [q.GetBoundingBox() for q in f.Pads() if q.GetDrillSizeX()]
    p.tht = [(b.GetLeft() / MM - .2, b.GetTop() / MM - .2, b.GetRight() / MM + .2, b.GetBottom() / MM + .2) for b in tht]
    for q in f.Pads():
        n = netof.get((r, q.GetNumber()))
        if n: q.SetNet(nets[n])
    p.pos = None; p.dnp = 'dnp' in c['props']
    board.Add(f); parts[r] = p

# ---------------------------------------------------------------- occupancy
occ = {s: np.zeros((NY, NX), np.uint8) for s in 'FB'}
def cell(v): return int(round((v + MARGIN) / G))
def fill(s, b): occ[s][max(cell(b[1]), 0):cell(b[3]), max(cell(b[0]), 0):cell(b[2])] = 1
for s in 'FB':
    occ[s][:] = 1; occ[s][cell(.5):cell(H - .5), cell(.5):cell(W - .5)] = 0
def xf(x, y, rot, side='F'):
    if side == 'B': y = -y                  # KiCad stores a flipped part mirrored top-bottom, then rotates it
    a = math.radians(rot); c, s = math.cos(a), math.sin(a)
    return x * c + y * s, -x * s + y * c
def rbox(b, rot, side):
    q = [xf(x, y, rot, side) for x in (b[0], b[2]) for y in (b[1], b[3])]
    return min(a for a, _ in q), min(b for _, b in q), max(a for a, _ in q), max(b for _, b in q)
clash = []
def put(p, x, y, rot, side='F', check=True):
    b = rbox(p.box, rot, side); b = (b[0] + x, b[1] + y, b[2] + x, b[3] + y)
    if check:
        i = occ[side][max(cell(b[1]) + 1, cell(0.6)):cell(b[3]) - 1, max(cell(b[0]) + 1, cell(.6)):min(cell(b[2]) - 1, cell(W - .6))]
        if i.any(): clash.append((p.ref, [round(v, 1) for v in b]))
    fill(side, (b[0] - GAP, b[1] - GAP, b[2] + GAP, b[3] + GAP))
    for t in p.tht:
        t = rbox(t, rot, side)
        for s in 'FB': fill(s, (t[0] + x, t[1] + y, t[2] + x, t[3] + y))
    p.pos = (x, y, rot, side)
    p.xy = [(n, x + xf(a, c, rot, side)[0], y + xf(a, c, rot, side)[1], nn) for n, a, c, nn in p.pads]
for x, y in HOLES:
    for s in 'FB': fill(s, (x - 4, y - 4, x + 4, y + 4))
for r, (x, y, rot) in FIXED.items(): put(parts[r], x, y, rot)
if clash: print('FIXED CLASHES', clash)
for x0, y0, x1, y1, ss in KEEPOUT:
    for s in ss: fill(s, (x0, y0, x1, y1))

# ---------------------------------------------------------------- EV1 seeds
ev = json.load(open(evfile))
PAIRS = {'U1': 'U27', 'U101': 'U26', 'U201': 'U29', 'U801': 'U39'}
evnet = {}                                  # EV1 net -> our net
for u, e in PAIRS.items():
    theirs = {str(n): nn for n, nn, _, _ in ev[e]['pads']}
    for n, _, _, nn in parts[u].pads:
        if nn and theirs.get(n) and not nn.startswith('unconnected'): evnet.setdefault(theirs[n], nn)
seeds = {}
def size(name): m = re.search(r'(0201|0402|0603|0805|1210|1206|2016|2520|3225)', name); return m[1] if m else ''
used = set()
def seed(u, sheets, radius=17):
    e = PAIRS[u]; E = ev[e]; ux, uy, urot, _ = parts[u].pos; d = urot - E['r']
    def tr(x, y): a, b = xf(x - E['x'], y - E['y'], d); return ux + a, uy + b
    pool = collections.defaultdict(list)
    for r, q in ev.items():
        if len(q['pads']) != 2 or r in used: continue
        n = [evnet.get(a[1]) for a in q['pads']]
        dist = math.hypot(q['x'] - E['x'], q['y'] - E['y'])
        if None in n or dist > radius: continue
        pool[tuple(sorted(n)), r[0]].append((dist, r))
    for v in pool.values(): v.sort()
    todo = [p for p in parts.values() if p.sheet in sheets and p.pos is None and p.ref not in seeds and len(p.pads) == 2
            and not (u == 'U201' and any(a[3] == 'VTT_DDR' for a in p.pads))]   # EV1 terminates behind its second DRAM
    for exact in (1, 0):
        for p in todo:
            if p.ref in seeds: continue
            k = tuple(sorted(a[3] for a in p.pads)), p.ref[0]
            for j, (dist, r) in enumerate(pool.get(k, [])):
                if exact and size(comps[p.ref]['fp']) != size(ev[r]['fp']): continue
                seeds[p.ref] = ({evnet[a[1]]: tr(a[2], a[3]) for a in ev[r]['pads']}, ev[r]['side'], r, u); used.add(r); pool[k].pop(j); break
seed('U101', ('/Power/',)); seed('U1', ('/MPU_Power/', '/MPU_System/', '/PCIe_M2/')); seed('U201', ('/DDR/',)); seed('U801', ('/Ethernet/',))
if os.environ.get('DBG'):
    print([(r, comps[r]['value'], [q[3] for q in parts[r].pads]) for r in parts if parts[r].sheet == '/MPU_Power/' and r not in seeds])
print('EV1 seeds', collections.Counter(v[3] for v in seeds.values()))

# ---------------------------------------------------------------- free placement
YY, XX = np.mgrid[0:NY, 0:NX].astype(np.float32); XX = XX * G - MARGIN; YY = YY * G - MARGIN
def spot(p, targets, sides, region=None, reach=14, step=2):
    """targets: per pad list of (weight, [(x, y, penalty)...]). Returns the cheapest legal place."""
    pts = [t for _, l in targets.values() for t in l]
    cx, cy = np.mean([t[0] for t in pts]), np.mean([t[1] for t in pts])
    best = None
    for grow in (1, 2.2, 6, 12):
        R = reach * grow; st = step if grow < 3 else step * 2
        x0, x1 = max(cell(max(cx - R, 0)), 0), min(cell(min(cx + R, W)), NX); y0, y1 = max(cell(max(cy - R, 0)), 0), min(cell(min(cy + R, H)), NY)
        if region:
            x0, y0, x1, y1 = max(x0, cell(region[0])), max(y0, cell(region[1])), min(x1, cell(region[2])), min(y1, cell(region[3]))
        if x1 <= x0 or y1 <= y0: continue
        gx = XX[y0:y1:st, x0:x1:st]; gy = YY[y0:y1:st, x0:x1:st]
        for side, extra in sides:
            m = int((max(map(abs, p.box)) + 1) / G); ax, ay = max(x0 - m, 0), max(y0 - m, 0)
            I = np.pad(occ[side][ay:y1 + m, ax:x1 + m].astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0))); mx, my = I.shape[1] - 1, I.shape[0] - 1
            for rot in (0, 90, 180, 270):
                b = rbox(p.box, rot, side)
                ix, iy = np.arange(x0, x1, st), np.arange(y0, y1, st)
                a0 = np.clip(ix - ax + int(math.floor((b[0] - GAP) / G)), 0, mx); a1 = np.clip(ix - ax + int(math.ceil((b[2] + GAP) / G)), 0, mx)
                b0 = np.clip(iy - ay + int(math.floor((b[1] - GAP) / G)), 0, my); b1 = np.clip(iy - ay + int(math.ceil((b[3] + GAP) / G)), 0, my)
                ok = (I[np.ix_(b1, a1)] - I[np.ix_(b0, a1)] - I[np.ix_(b1, a0)] + I[np.ix_(b0, a0)]) == 0
                if not ok.any(): continue
                c = np.full(gx.shape, extra, np.float32)
                for i, (w, l) in targets.items():
                    ox, oy = xf(p.pads[i][1], p.pads[i][2], rot, side); m = None
                    for tx, ty, pen in l:
                        q = np.hypot(gx + ox - tx, gy + oy - ty) + pen
                        m = q if m is None else np.minimum(m, q)
                    c += w * m
                c[~ok] = 1e9; k = np.unravel_index(c.argmin(), c.shape)
                if c[k] < 1e8 and (best is None or c[k] < best[0]): best = (float(c[k]), float(gx[k]), float(gy[k]), rot, side)
        if best: return best
    return None
stats = {}
load_ = collections.Counter()
REAR = ('/MPU_Power/',)
def go(p, targets, sides, region=None):
    b = spot(p, targets, sides, region)
    if not b: return False
    put(p, *b[1:], check=False); stats[p.ref] = b[0]; return True

def value(r):
    m = re.match(r'([\d.]+)(p|n|u)F', comps[r]['value']); return float(m[1]) * dict(p=1, n=1e3, u=1e6)[m[2]] if m else 0
def seedtargets(p):
    s, side, _, _ = seeds[p.ref]
    return {i: (1, [(*s[q[3]], 0)]) for i, q in enumerate(p.pads) if q[3] in s}, side
# 1. seeded parts, largest first, on EV1's side for MPU decoupling, else top first
order = sorted(seeds, key=lambda r: (-(parts[r].box[2] - parts[r].box[0]) * (parts[r].box[3] - parts[r].box[1]), r))
for r in order:
    p = parts[r]; t, side = seedtargets(p)
    if seeds[r][3] in ('U1', 'U201') and side == 'B' and not (r[0] == 'R' and p.sheet == '/DDR/'): sides = [('B', 0)]
    elif seeds[r][3] == 'U801' : sides = [('F', 0), ('B', 7)]
    else: sides = [('F', 0), ('B', 25)]
    go(p, t, sides)

BIAS = {}                                   # series parts: end that must be close
for r in ['R%d' % i for i in range(915, 951)]: BIAS[r] = 'U1'
for r in ('R912', 'R926', 'R940'): BIAS[r] = 'U902'
for r, j in (('R301', 'J301'), ('R303', 'J302'), ('R305', 'J303'), ('R307', 'J304'), ('R606', 'U1'), ('R610', 'U1'), ('R907', 'U903')): BIAS[r] = j
def targets_for(p, strict=True):
    ics = [q for q in parts.values() if q.pos and q.ref[0] in 'UJLXSD' and (q.sheet == p.sheet or q.ref == 'U1')]
    mates = [q for q in parts.values() if q.pos]
    T = {}; anchor = None
    for i, (n, _, _, net) in enumerate(p.pads):
        if not net or net == 'GND' or net.startswith('unconnected'): continue
        many = len(pinsof[net]) > 8
        c = [(x, y, 0, q.ref) for q in (ics if many else mates) for m, x, y, nn in q.xy if nn == net]
        if not c: c = [(x, y, 0, q.ref) for q in mates if q.sheet == p.sheet for m, x, y, nn in q.xy if nn == net]
        loc = [k for k in c if parts[k[3]].sheet == p.sheet and k[3] != 'U1']
        if many and loc: c = loc
        if p.ref in BIAS and [k for k in c if k[3] == BIAS[p.ref]]: w = 3
        elif p.ref in BIAS: w = .5
        else: w = 1
        if many and p.ref[0] == 'R' and len(p.pads) == 2: w = .25
        if c: T[i] = (w, [(x, y, 1.6 * load_[round(x, 2), round(y, 2)] if many else 0) for x, y, _, r in c]); anchor = anchor or [k[3] for k in c]
    if T and p.ref[0] == 'C':
        a = set(anchor)
        for i, (n, _, _, net) in enumerate(p.pads):
            g = [(x, y, 0) for r in a for m, x, y, nn in parts[r].xy if nn == 'GND']
            if net == 'GND' and g and len(g) < 200: T[i] = (.35, g)
    return T
def claim(p):
    for (n, x, y, net) in p.xy:
        if net and net != 'GND' and len(pinsof[net]) > 8:
            c = [(math.hypot(a - x, b - y), a, b) for q in parts.values() if q.pos and q.ref[0] in 'UJLXSD' and (q.sheet == p.sheet) for m, a, b, nn in q.xy if nn == net]
            if c: _, a, b = min(c); load_[round(a, 2), round(b, 2)] += 1
REGION = {'/DDR/': (60, 10.4, 98, 41.5)}
def sidesfor(p):
    if p.sheet in REAR and p.ref[0] == 'C': return [('B', 0)]
    if p.dnp: return [('F', 4), ('B', 0)]
    if p.sheet == '/DDR/' and p.ref[0] == 'C': return [('F', 0), ('B', 1.5)]
    return [('F', 0), ('B', 40)]
def rank(p):
    a = (p.box[2] - p.box[0]) * (p.box[3] - p.box[1]); k = p.ref[0]
    if k in 'UXYFLD' or p.ref[:2] in ('SW', 'TP') or a > 14: return (0, -a)
    if k == 'C': return (1, value(p.ref) if a < 4 else 1e5 + value(p.ref))
    return (2, 0 if not p.dnp else 1)
# 2. everything else: sheet by sheet, parts with known targets first
seq = ['/DDR/', '/Power/', '/Power_3V3/', '/MPU_Power/', '/MPU_System/', '/MPU_Video_Unused/', '/PCIe_M2/', '/Ethernet/', '/Storage/', '/USB_UI/', '/Headers/', '/Pi_Header/', '/Audio/']
for sh in seq:
    left = sorted([p for p in parts.values() if p.sheet == sh and p.pos is None], key=lambda p: (rank(p), p.ref))
    for _ in range(12):
        nxt = []
        for p in left:
            T = targets_for(p)
            sig = [i for i in T if p.pads[i][3] != 'GND']
            if not sig: nxt.append(p); continue
            if not go(p, T, sidesfor(p), REGION.get(sh)) and not go(p, T, sidesfor(p)): nxt.append(p)
            else: claim(p)
        if len(nxt) == len(left): break
        left = nxt
    for p in left: print('UNPLACED', sh, p.ref, [q[3] for q in p.pads])

# ---------------------------------------------------------------- write
FAB = re.compile(r'^(R|C|L|FB)\d')
for p in parts.values():
    f = p.f
    if not p.pos: f.SetPosition(pt(-30, 20)); continue
    x, y, rot, side = p.pos
    f.SetPosition(pt(0, 0) if side == 'B' else pt(x, y))
    if side == 'B': f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT); f.SetPosition(pt(x, y))
    f.SetOrientationDegrees(rot)
    for q, (n, a, b, _) in zip([q for q in f.Pads() if q.GetNumber()], p.xy):   # placement model and KiCad must agree
        w = pt(a, b); assert abs(q.GetPosition().x - w.x) < 5000 and abs(q.GetPosition().y - w.y) < 5000, (p.ref, n, q.GetPosition(), w)
    t = f.Reference(); small = (p.box[2] - p.box[0]) * (p.box[3] - p.box[1]) < 14
    if small:                                       # passive refs: centred on the fab layer until silkscreen is tidied
        t.SetLayer(pcbnew.B_Fab if side == 'B' else pcbnew.F_Fab); h = .35 if p.box[2] - p.box[0] < 2 else .6
        c = rbox(p.box, rot, side); t.SetPosition(pt(x + (c[0] + c[2]) / 2, y + (c[1] + c[3]) / 2))
        t.SetTextSize(pcbnew.VECTOR2I(round(h * MM), round(h * MM))); t.SetTextThickness(round(h * .15 * MM)); t.SetTextAngleDegrees(0 if c[2] - c[0] >= c[3] - c[1] else 90)
    else:
        c = rbox(p.box, rot, side); t.SetPosition(pt(x + (c[0] + c[2]) / 2, y + (c[1] + c[3]) / 2)); t.SetTextAngleDegrees(0)
        t.SetTextSize(pcbnew.VECTOR2I(MM and 1000000, 1000000)); t.SetTextThickness(150000)
    f.Value().SetVisible(False)
for i, (x, y) in enumerate(HOLES):
    f = load('OHDSP-V1-Footprints:MNT_HOLE_3.2mm'); f.SetReference('MNT%d' % (i + 1)); f.SetPosition(pt(x, y)); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    f.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES); board.Add(f)
def text(s, x, y, h=1.2, ang=0, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(pt(x, y)); t.SetLayer(layer); t.SetTextAngleDegrees(ang)
    t.SetTextSize(pcbnew.VECTOR2I(round(h * MM), round(h * MM))); t.SetTextThickness(round(h * .15 * MM)); board.Add(t)
for x in (23.4, 51.6, 79.8):                         # space held for the boxed I2S headers
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_RECT); s.SetStart(pt(x - 14, 90.1)); s.SetEnd(pt(x + 14, 98.7)); s.SetLayer(pcbnew.Dwgs_User); s.SetWidth(100000); board.Add(s)
s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_RECT); s.SetStart(pt(99.9, 21)); s.SetEnd(pt(129.8, 43)); s.SetLayer(pcbnew.Dwgs_User); s.SetWidth(100000); board.Add(s)
text('M.2 2230 card', 116, 32, 1.5, layer=pcbnew.Dwgs_User)
board.SetFileName(out); pcbnew.SaveBoard(out, board)

n = collections.Counter(p.pos[3] for p in parts.values() if p.pos)
print('placed', dict(n), 'of', len(parts)); 
rear = collections.Counter(p.sheet + ' ' + p.ref[0] + (' DNP' if p.dnp else '') for p in parts.values() if p.pos and p.pos[3] == 'B'); print('rear', dict(rear))
if os.environ.get('DBG'): print([(n, round(x, 1), round(y, 1), nn) for n, x, y, nn in parts['U201'].xy if 'DDR_' in nn and 'VDD' not in nn]); print([(p.ref, comps[p.ref]['value'], [round(v, 1) for v in p.pos[:2]], p.pos[3], [q[3] for q in p.pads]) for p in parts.values() if p.sheet == '/DDR/' and len(p.pads) == 2])
print('furthest', sorted(((round(v, 1), k) for k, v in stats.items()), reverse=True)[:40])
