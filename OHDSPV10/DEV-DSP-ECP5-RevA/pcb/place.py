"""Create the Tile DSP revision A board from the schematic netlist and place every part.

DESTRUCTIVE: rewrites the output board. Do not run it again once the board has been edited by hand; use KiCad's
"Update PCB from Schematic" instead.

  <KiCad python> pcb/place.py <out.kicad_pcb>          (netlist: gen/out/board.net, written by gen/check.sh)

Main parts come from floorplan.py. Every other part goes to the cheapest free spot next to the pins it serves.
Adapted from the Streamer's tools/kicad-pcb/place.py.
"""
import sys, os, re, json, math, collections
import numpy as np
import pcbnew
from floorplan import *
HERE = os.path.dirname(os.path.abspath(__file__)); root = os.path.abspath(os.path.join(HERE, '../../..'))
netfile, out = os.path.join(HERE, '../gen/out/board.net'), sys.argv[1]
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

# ---------------------------------------------------------------- board
board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
for l, n in ((pcbnew.In1_Cu, 'In1.GND'), (pcbnew.In2_Cu, 'In2.PWR')):
    board.SetLayerName(l, n); board.SetLayerType(l, pcbnew.LT_POWER)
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
for r, (x, y) in HOLES.items():
    parts[r].pos = (x, y, 0, 'F'); parts[r].xy = [(n, x + a, y + c, nn) for n, a, c, nn in parts[r].pads]
    for s in 'FB': fill(s, (x - 3.5, y - 3.5, x + 3.5, y + 3.5))
for r, v in FIXED.items(): put(parts[r], *v)
for s, x, y, ang, h in LABELS:
    a, c = len(s) * h * .45, h * .7
    if ang: a, c = c, a
    fill('F', (x - a, y - c, x + a, y + c))
for n, x, y in CORE_VIAS: fill('B', (x - .3, y - .3, x + .3, y + .3))
for c in clash: print('FIXED CLASH', *c)
for x0, y0, x1, y1, ss in KEEPOUT:
    for s in ss: fill(s, (x0, y0, x1, y1))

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
def go(p, targets, sides, region=None):
    b = spot(p, targets, sides, region)
    if not b: return False
    put(p, *b[1:], check=False); stats[p.ref] = b[0]; return True

def value(r):
    m = re.match(r'([\d.]+)(p|n|u)F', comps[r]['value']); return float(m[1]) * dict(p=1, n=1e3, u=1e6)[m[2]] if m else 0
BIAS = {}                                   # series parts: the end that must be close
for r in list(range(901, 933)) + list(range(941, 969)): BIAS['R%d' % r] = 'U401'
for r in range(1005, 1013): BIAS['R%d' % r] = 'U401'
for r in ('R909', 'R901', 'R917', 'R925'): BIAS[r] = 'U802'
for r in ('R941', 'R948', 'R955', 'R962'): BIAS[r] = 'U804'
for r in list(range(934, 938)) + [946, 953, 960, 967]: BIAS['R%d' % r] = 'U901'
for r in (947, 954, 961, 968): BIAS['R%d' % r] = None
for r in (1002, 1003, 1004, 1013): BIAS['R%d' % r] = 'J1002'
BIAS['R601'] = BIAS['R1001'] = 'U401'
def targets_for(p, strict=True):
    ics = [q for q in parts.values() if q.pos and q.ref[0] in 'UJLXSD' and (q.sheet == p.sheet or q.ref == 'U401')]
    if fpga_cap(p): ics = [parts['U401']]
    mates = [q for q in parts.values() if q.pos]
    T = {}; anchor = None
    for i, (n, _, _, net) in enumerate(p.pads):
        if not net or net == 'GND' or net.startswith('unconnected'): continue
        many = len(pinsof[net]) > 8
        c = [(x, y, 0, q.ref) for q in (ics if many else mates) for m, x, y, nn in q.xy if nn == net]
        if not c: c = [(x, y, 0, q.ref) for q in mates if q.sheet == p.sheet for m, x, y, nn in q.xy if nn == net]
        loc = [k for k in c if parts[k[3]].sheet == p.sheet and k[3] != 'U401']
        if many and loc and not fpga_cap(p): c = loc
        if p.ref in BIAS and [k for k in c if k[3] == BIAS[p.ref]]: w = 3
        elif BIAS.get(p.ref): w = .5
        else: w = 1
        if many and p.ref[0] == 'R' and len(p.pads) == 2: w = .25
        if c: T[i] = (w, [(x, y, 1.6 * load_[round(x, 2), round(y, 2)] if many else 0) for x, y, _, r in c]); anchor = anchor or [k[3] for k in c]
    if T and p.ref[0] == 'C':
        a = set(anchor)
        for i, (n, _, _, net) in enumerate(p.pads):
            g = [(x, y, 0) for r in a for m, x, y, nn in parts[r].xy if nn == 'GND']
            if net == 'GND' and g and len(g) < 200: T[i] = (.6 if fpga_cap(p) else .35, g)
    return T
def claim(p):
    for (n, x, y, net) in p.xy:
        if net and net != 'GND' and len(pinsof[net]) > 8:
            c = [(math.hypot(a - x, b - y), a, b) for q in parts.values() if q.pos and q.ref[0] in 'UJLXSD' and (q.sheet == p.sheet) for m, a, b, nn in q.xy if nn == net]
            if c: _, a, b = min(c); load_[round(a, 2), round(b, 2)] += 1
def fpga_cap(p): return p.sheet == '/FPGA_Power_Config/' and p.ref[0] == 'C' and 401 <= int(p.ref[1:]) <= 453
def sidesfor(p):
    if fpga_cap(p): return [('B', 0)]
    if p.ref[0] in 'UDJLXSF' or p.ref[:2] in ('SW', 'TP', 'JP'): return [('F', 0)]
    if p.sheet in ('/Power_Input/', '/Power_Rails/'): return [('F', 0), ('B', 12)]
    if p.sheet == '/SDRAM/': return [('B', 0), ('F', 2)]
    return [('F', 0), ('B', 3)]
def rank(p):
    a = (p.box[2] - p.box[0]) * (p.box[3] - p.box[1]); k = p.ref[0]
    if k in 'UXYFLD' or p.ref[:2] in ('SW', 'TP') or a > 14: return (0, -a)
    if k == 'C': return (1, value(p.ref) if a < 4 else 1e5 + value(p.ref))
    return (2, 0 if not p.dnp else 1)
# 2. everything else: sheet by sheet, parts with known targets first
seq = ['/FPGA_Power_Config/', '/SDRAM/', '/Power_Input/', '/Power_Rails/', '/Clocks/', '/I2S_Headers/', '/Controller/', '/Control/'] #, '/Power/', '/Power_3V3/', '/MPU_Power/', '/MPU_System/', '/MPU_Video_Unused/', '/PCIe_M2/', '/Ethernet/', '/Storage/', '/USB_UI/', '/Headers/', '/Pi_Header/', '/Audio/']
for sh in seq:
    left = sorted([p for p in parts.values() if p.sheet == sh and p.pos is None], key=lambda p: (rank(p), p.ref))
    for _ in range(12):
        nxt = []
        for p in left:
            T = targets_for(p)
            sig = [i for i in T if p.pads[i][3] != 'GND']
            if not sig: nxt.append(p); continue
            if not go(p, T, sidesfor(p)): nxt.append(p)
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
    if p.ref[0] in 'JLFDXC' or p.ref[:2] in ('JP', 'SW', 'TP'): small = True     # these have labels instead
    if small:                                       # passive refs: centred on the fab layer until silkscreen is tidied
        t.SetLayer(pcbnew.B_Fab if side == 'B' else pcbnew.F_Fab); h = .35 if p.box[2] - p.box[0] < 2 else .6
        c = rbox(p.box, rot, side); t.SetPosition(pt(x + (c[0] + c[2]) / 2, y + (c[1] + c[3]) / 2))
        t.SetTextSize(pcbnew.VECTOR2I(round(h * MM), round(h * MM))); t.SetTextThickness(round(h * .15 * MM)); t.SetTextAngleDegrees(0 if c[2] - c[0] >= c[3] - c[1] else 90)
    else:
        c = rbox(p.box, rot, side); t.SetPosition(pt(x + (c[0] + c[2]) / 2, y + (c[1] + c[3]) / 2)); t.SetTextAngleDegrees(0)
        t.SetTextSize(pcbnew.VECTOR2I(MM and 1000000, 1000000)); t.SetTextThickness(150000)
    f.Value().SetVisible(False)
def text(s, x, y, h=1.2, ang=0, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(pt(x, y)); t.SetLayer(layer); t.SetTextAngleDegrees(ang)
    t.SetTextSize(pcbnew.VECTOR2I(round(h * MM), round(h * MM))); t.SetTextThickness(round(h * .15 * MM)); board.Add(t)
for s, x, y, ang, h in LABELS: text(s, x, y, h, ang)
board.SetFileName(out); pcbnew.SaveBoard(out, board)

n = collections.Counter(p.pos[3] for p in parts.values() if p.pos)
print('placed', dict(n), 'of', len(parts)); 
rear = collections.Counter(p.sheet + ' ' + p.ref[0] + (' DNP' if p.dnp else '') for p in parts.values() if p.pos and p.pos[3] == 'B'); print('rear', dict(rear))
print('furthest', sorted(((round(v, 1), k) for k, v in stats.items()), reverse=True)[:40])
