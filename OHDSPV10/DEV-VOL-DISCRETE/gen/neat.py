"""neat.py - placement + wiring pass for the schgen sheet generator.

NeatSheet is a drop-in replacement for schgen.Sheet.  Sheet scripts describe parts and their pin->net
connections exactly as before; instead of giving every pin a stub and a net label, write() lays the sheet out:

  * anchors (ICs, connectors, crystals, anything that is not a 2-pin R/C/L/D/F/FB) are placed as blocks
  * passives that hang off an anchor's signal pin are drawn next to that pin with real wires:
      - shunt parts (pull-ups, pull-downs, caps, dividers) hang off a horizontal trunk, rail symbol up, GND down
      - series parts continue the trunk in line; what is beyond them is laid out recursively
  * passives that only join two supply nets (decoupling) are drawn as a wired bank under their anchor
  * passive networks with no anchor are drawn as their own wired cluster, rooted at a net label
  * a net label is only drawn where a net leaves its cluster (other cluster on this sheet, or global)
  * every placement is collision-checked against the bounding boxes of everything already drawn
  * blocks are shelf-packed on the page in the scripts' own reading order; notes travel with their block
"""
import math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sx import *
from schgen import Sheet, snap, uid, f, OUT

PAPERS = [('A4', 297, 210), ('A3', 420, 297), ('A2', 594, 420), ('A1', 841, 594), ('A0', 1189, 841)]
SAT_PREFIX = ('R', 'C', 'L', 'D', 'F', 'FB')
G = 2.54
CHAR = 0.95          # stroke-font advance per char, as a fraction of text size
REFGAP = 0.8         # in-line parts: gap from reference to body
CLR = 0.5            # collision clearance (mm)


# trunk routes to try, cheapest first: straight out (dx), or out then up/down (dog-leg)
CANDS = sorted(((i * G, j * G) for i in range(0, 48) for j in range(-24, 25) if i or not j),
               key=lambda t: t[0] + 1.6 * abs(t[1]) + (2 * G if t[1] else 0))


def up(v, step=G):
    return math.ceil(v / step - 1e-6) * step


def tw(s, size=1.27):
    return len(str(s)) * size * CHAR


class R:
    """axis-aligned rectangle"""
    __slots__ = ('x0', 'y0', 'x1', 'y1')

    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0, self.x1, self.y1 = min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)

    def hit(self, o, c=CLR):
        return self.x0 < o.x1 + c and o.x0 < self.x1 + c and self.y0 < o.y1 + c and o.y0 < self.y1 + c

    def __repr__(self):
        return f'R({self.x0:.1f},{self.y0:.1f},{self.x1:.1f},{self.y1:.1f})'


def union(rs):
    rs = list(rs)
    return R(min(r.x0 for r in rs), min(r.y0 for r in rs), max(r.x1 for r in rs), max(r.y1 for r in rs))


MIRROR_Y, MIRROR_X = 1000, 2000       # used in place of a rotation: flipped left-right / upside down


def srot_of(it):
    """rotation of a placed symbol, or MIRROR_Y / MIRROR_X"""
    m = kid(it, 'mirror')
    return {'y': MIRROR_Y, 'x': MIRROR_X}[m[1]] if m else int(float(kid(it, 'at')[3])) % 360


def xf(lx, ly, x, y, rot):
    if rot == MIRROR_Y:
        return x - lx, y - ly
    if rot == MIRROR_X:
        return x + lx, y + ly
    a = math.radians(rot)
    c, s = round(math.cos(a)), round(math.sin(a))
    return x + lx * c - ly * s, y - (lx * s + ly * c)


class NeatSheet(Sheet):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.recs, self.notes, self.flag_nets = [], [], []
        self._geo = {}
        self._live = False
        self.rail_nets = set()      # local supply nets: laid out like power rails, drawn as net labels

    # ------------------------------------------------------------------ script-facing API
    def part(self, lib_id, ref, x, y, conns, value=None, fields=None, dnp=False, stub=2.54, unit=1,
             bus=False, side_labels=False, near=None):
        # near: ref of the IC a decoupling capacitor belongs to. Without it, all capacitors on a rail form one bank.
        if self._live:
            return super().part(lib_id, ref, x, y, conns, value, fields, dnp, stub, unit, bus, side_labels)
        conns = {str(k): v for k, v in conns.items()}
        self.recs.append(dict(lib_id=lib_id, ref=ref, x=snap(x), y=snap(y), conns=conns, value=value, fields=fields,
                              dnp=dnp, unit=unit, bus=bus, side_labels=side_labels, near=near, i=len(self.recs)))
        for k, v in conns.items():
            if v is not None:
                self.expected[(ref, k)] = v
        return snap(x), snap(y)

    def text(self, s, x, y, size=2.0, near=None):
        """near: reference of the anchor this note belongs to (default: nearest block)"""
        if self._live:
            return super().text(s, x, y, size)
        self.notes.append((s, x, y, size, near))

    def pwr_flag(self, net):
        self.flag_nets.append(net)

    def _guard(self):
        if not self._live:
            raise RuntimeError('NeatSheet: use pwr_flag()/part(); direct wire/label/power/flag calls are laid out automatically')

    def wire(self, *a):
        self._guard(); super().wire(*a)

    def label(self, *a, **k):
        self._guard(); super().label(*a, **k)

    def power(self, net, x, y, rot):
        self._guard()
        k = len(self.items)
        super().power(net, x, y, rot)
        x, y = snap(x), snap(y)
        gnd = self.is_gnd(net)
        # symbols are only ever drawn upright (rot 0) or upside down (180): text centred beyond the tip
        down = gnd == (rot == 0)
        for p in kids(self.items[k], 'property'):
            if p[1] == 'Value':
                p[3] = ['at', f(x), f(y + 3.7 if down else y - 3.5), 0]
                kid(p, 'effects')[:] = ['effects', ['font', ['size', '1.27', '1.27']]]

    def flag(self, x, y, rot=0):
        self._guard()
        k = len(self.items)
        super().flag(x, y, rot)
        for p in kids(self.items[k], 'property'):
            if p[1] == 'Value':
                p[3] = ['at', f(snap(x)), f(snap(y) - 3.5), 0]
                kid(p, 'effects')[:] = ['effects', ['font', ['size', '1.27', '1.27']]]

    def junction(self, x, y):
        self.items.append(['junction', ['at', f(snap(x)), f(snap(y))], ['diameter', '0'], ['color', 0, 0, 0, 0],
                           ['uuid', uid()]])

    # ------------------------------------------------------------------ geometry
    def geo(self, lib_id, unit, pins=True):
        key = (lib_id, unit, pins)
        if key not in self._geo:
            sym = self.lib.get(lib_id)
            pts = []
            for sub in kids(sym, 'symbol'):
                u = int(sub[1].rsplit('_', 2)[-2])
                if u not in (0, unit):
                    continue
                for g in sub[2:]:
                    if not isinstance(g, list):
                        continue
                    if g[0] == 'rectangle':
                        pts += [tuple(map(float, kid(g, 'start')[1:3])), tuple(map(float, kid(g, 'end')[1:3]))]
                    elif g[0] == 'polyline' or g[0] == 'bezier':
                        pts += [(float(p[1]), float(p[2])) for p in kids(kid(g, 'pts'), 'xy')]
                    elif g[0] == 'circle':
                        cx, cy = map(float, kid(g, 'center')[1:3]); r = float(kid(g, 'radius')[1])
                        pts += [(cx - r, cy - r), (cx + r, cy + r)]
                    elif g[0] == 'arc':
                        pts += [tuple(map(float, kid(g, t)[1:3])) for t in ('start', 'mid', 'end')]
                    elif g[0] == 'pin' and pins:
                        at = kid(g, 'at'); ln = float(kid(g, 'length')[1])
                        px, py, a = float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0
                        pts += [(px, py), (px + ln * math.cos(math.radians(a)), py + ln * math.sin(math.radians(a)))]
            self._geo[key] = pts
        return self._geo[key]

    def body(self, lib_id, unit, x, y, rot, pins=True):
        p = [xf(a, b, x, y, rot) for a, b in self.geo(lib_id, unit, pins) or [(0, 0)]]
        return R(min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p))

    def pinpos(self, lib_id, unit, x, y, rot, num):
        lx, ly, a, _, _ = self.lib.pins(lib_id, unit)[str(num)]
        wx, wy = xf(lx, ly, x, y, rot)
        t = math.radians(a + (rot if rot < 360 else 0))
        dx, dy = -round(math.cos(t)), round(math.sin(t))
        return wx, wy, (-dx if rot == MIRROR_Y else dx, -dy if rot == MIRROR_X else dy)

    def pin_nums(self, lib_id, unit, x, y, rot):
        """boxes of the visible pin numbers, which KiCad prints over the middle of each pin lead"""
        sym = self.lib.get(lib_id)
        pn = kid(sym, 'pin_numbers')
        if pn and ('hide' in pn or kid(pn, 'hide')):
            return []
        out = []
        for sub in kids(sym, 'symbol'):
            if int(sub[1].rsplit('_', 2)[-2]) not in (0, unit):
                continue
            for p in kids(sub, 'pin'):
                num = kid(p, 'number'); sz = float(kid(kid(kid(num, 'effects'), 'font'), 'size')[1])
                at = kid(p, 'at'); ln = float(kid(p, 'length')[1]); t = math.radians(float(at[3]))
                if kid(p, 'hide') or not ln:
                    continue
                lx, ly = float(at[1]), float(at[2])
                (ax, ay), (bx, by) = xf(lx, ly, x, y, rot), xf(lx + ln * math.cos(t), ly + ln * math.sin(t), x, y, rot)
                mx, my, w, h = (ax + bx) / 2, (ay + by) / 2, tw(num[1], sz), sz * 1.15
                out.append(R(mx - w / 2, my - 0.3 - h, mx + w / 2, my - 0.3) if abs(ax - bx) > abs(ay - by) else
                           R(mx - 0.3 - h, my - w / 2, mx - 0.3, my + w / 2))
        return out

    @staticmethod
    def _txt_rect(x, y, s, size, rot, just):
        w, h = tw(s, size), size * 1.15
        if 'right' in just:
            a, b = -w, 0
        elif 'left' in just:
            a, b = 0, w
        else:
            a, b = -w / 2, w / 2
        if 'bottom' in just:
            c, d = -h, 0.2
        elif 'top' in just:
            c, d = -0.2, h
        else:
            c, d = -h / 2, h / 2
        if rot in (90, 270):
            return R(x + c, y - b, x + d, y - a)
        return R(x + a, y + c, x + b, y + d)

    def rects(self, it):
        t = it[0]
        if t == 'wire':
            (_, x1, y1), (_, x2, y2) = [(p[0], float(p[1]), float(p[2])) for p in kids(kid(it, 'pts'), 'xy')]
            return [R(x1, y1, x2, y2)]
        if t in ('label', 'global_label'):
            at = kid(it, 'at'); x, y, rot = float(at[1]), float(at[2]), int(float(at[3]))
            w = tw(it[1]) + (2.6 if t == 'global_label' else 0.3)
            h = 1.6 if t == 'label' else 1.4
            if rot == 0:
                return [R(x, y - h, x + w, y + (0.2 if t == 'label' else h))]
            if rot == 180:
                return [R(x - w, y - h, x, y + (0.2 if t == 'label' else h))]
            if rot == 90:
                return [R(x - h, y - w, x + (0.2 if t == 'label' else h), y)]
            return [R(x - h, y, x + (0.2 if t == 'label' else h), y + w)]
        if t == 'no_connect' or t == 'junction':
            at = kid(it, 'at'); x, y = float(at[1]), float(at[2])
            return [R(x - 0.7, y - 0.7, x + 0.7, y + 0.7)]
        if t == 'text':
            at = kid(it, 'at'); sz = float(kid(kid(kid(it, 'effects'), 'font'), 'size')[1])
            q = self._txt_rect(float(at[1]), float(at[2]), it[1], sz, 0, ['left', 'bottom'])
            return [R(q.x0, q.y0, q.x0 + (q.x1 - q.x0) * 0.93, q.y1)]     # long texts average narrower than names
        if t == 'symbol':
            lib_id = kid(it, 'lib_id')[1]; at = kid(it, 'at'); unit = int(kid(it, 'unit')[1])
            srot = srot_of(it)
            out = [self.body(lib_id, unit, float(at[1]), float(at[2]), srot)]
            for p in kids(it, 'property'):
                if kid(p, 'hide') or not p[2]:
                    continue
                pa = kid(p, 'at'); eff = kid(p, 'effects'); just = list((kid(eff, 'justify') or ['justify'])[1:])
                # KiCad turns field text with the symbol: 90/270 swap horizontal and vertical, 180 mirrors justification
                if srot in (180, MIRROR_Y):
                    just = [{'left': 'right', 'right': 'left'}.get(j, j) for j in just]
                ang = int(float(pa[3])) % 180
                if srot in (90, 270):
                    ang = 90 - ang
                out.append(self._txt_rect(float(pa[1]), float(pa[2]), p[2], float(kid(kid(eff, 'font'), 'size')[1]), ang, just))
            return out
        return []

    def collides(self, items, obstacles, skip=()):
        mine = [r for it in items for r in self.rects(it)]
        for o in obstacles:
            if any(o is s for s in skip):
                continue
            for r in mine:
                if r.hit(o):
                    return True
        return False

    def capture(self, fn, *a, **k):
        saved, self.items = self.items, []
        try:
            fn(*a, **k)
            return self.items
        finally:
            self.items = saved

    # ------------------------------------------------------------------ emitters
    def emit_part(self, rec, x, y, rot, fieldpos):
        """place a symbol only (no pin stubs); fieldpos: {'Reference': (x, y, rot, just), 'Value': ...}"""
        lp = self.lib.props(rec['lib_id'])
        before = len(self.items)
        self.symbol(rec['lib_id'], rec['ref'], x, y, value=rec['value'], fields=rec['fields'], dnp=rec['dnp'],
                    rot=rot, unit=rec['unit'])
        s = self.items[before]
        for p in kids(s, 'property'):
            if p[1] in fieldpos:
                fx, fy, ang, just, *sz = fieldpos[p[1]]       # ang / just as seen on the page
                sz = f(sz[0] if sz else 1.27)
                if rot in (90, 270):
                    ang = 90 - ang
                if rot == 180:
                    just = [{'left': 'right', 'right': 'left'}.get(j, j) for j in just]
                p[3] = ['at', f(fx), f(fy), ang]
                kid(p, 'effects')[:] = ['effects', ['font', ['size', sz, sz]]] + ([['justify'] + just] if just else [])
        return s

    def place_2pin(self, rec, cx, cy, rot, fields_side):
        """2-pin part centred at (cx, cy); fields to the 'right' of a vertical part or above/below a horizontal one"""
        b = self.body(rec['lib_id'], rec['unit'], cx, cy, rot, pins=False)
        ref, val = rec['ref'], rec['value'] or self.lib.props(rec['lib_id']).get('Value', '')
        inside = self.val_inside(rec)
        p1 = self.pinpos(rec['lib_id'], rec['unit'], 0, 0, rot, next(iter(rec['conns'])))
        vert = abs(p1[1]) > abs(p1[0])
        if vert and fields_side == 'tight':      # V1 style: value in the body, reference turned beside it
            fp = {'Reference': (cx - 1.9, cy, 90, []), 'Value': (cx, cy, 90, [], 1.0)}
        elif vert:
            fx = b.x1 + 0.6
            if rot in (0, 180):
                fp = {'Reference': (fx, cy - 1.27, 0, ['left']), 'Value': (fx, cy + 1.27, 0, ['left'])}
            else:
                fp = {'Reference': (fx + tw(ref) / 2, cy - 1.27, 0, []), 'Value': (fx + tw(val) / 2, cy + 1.27, 0, [])}
        elif fields_side == 'row':      # dense rows: reference on the wire before the body, value inside / after it
            s = self._row_s
            e0, e1 = (b.x0, b.x1) if s > 0 else (b.x1, b.x0)
            fp = {'Reference': (e0 - s * (self.refgap(rec) + tw(ref) / 2), cy - 1.05, 0, []),
                  'Value': (cx, cy, 0, [], 1.0) if inside else (e1 + s * (0.4 + tw(val) / 2), cy - 1.05, 0, [])}
        else:
            fp = {'Reference': (cx, min(b.y0, cy) - 1.1, 0, []),
                  'Value': (cx, cy, 0, [], 1.0) if inside else (cx, max(b.y1, cy) + 1.3, 0, [])}
        self.emit_part(rec, cx, cy, rot, fp)

    def refgap(self, rec):
        # diodes and LEDs show pin numbers on their leads: keep the reference clear of them
        return 2.3 if self.pin_nums(rec['lib_id'], rec['unit'], 0, 0, 0) else REFGAP

    def val_inside(self, rec):
        val = rec['value'] or ''
        return rec['ref'].rstrip('0123456789') == 'R' and tw(val, 1.0) <= 7.2

    def two_pin_rot(self, rec, pin, want):
        """rotation that puts `pin` at offset direction `want` (unit vector) from the part centre"""
        for rot in (0, 90, 180, 270):
            px, py, _ = self.pinpos(rec['lib_id'], rec['unit'], 0, 0, rot, pin)
            n = math.hypot(px, py) or 1
            if round(px / n) == want[0] and round(py / n) == want[1]:
                return rot, math.hypot(px, py)
        raise ValueError(f"{rec['ref']}: no rotation puts pin {pin} at {want}")

    def other(self, rec, pin):
        return next(k for k in rec['conns'] if k != pin)

    def fields_w(self, rec):
        val = rec['value'] or self.lib.props(rec['lib_id']).get('Value', '')
        return max(tw(rec['ref']), tw(val))

    def halfw(self, rec):
        rot, _ = self.two_pin_rot(rec, next(iter(rec['conns'])), (0, -1))
        b = self.body(rec['lib_id'], rec['unit'], 0, 0, rot)
        return max(abs(b.x0), abs(b.x1))

    # ------------------------------------------------------------------ net helpers
    def is_pwr(self, n):
        return n in self.power_nets or n in self.rail_nets

    def is_gnd(self, n):
        return n.startswith('GND')

    @staticmethod
    def unnamed(net):
        """nets left without a label when they are fully wired. All others keep a readable name on the PCB."""
        return re.match(r'(H\d_|X_|D\d+_A|.*_R$)', net) is not None

    def endpoint(self, n, x, y, d):
        """terminate net n at point (x, y) whose free direction is d: power symbol, label or no-connect"""
        if n == 'NC':
            self.noconnect(x, y); return
        if n in self.power_nets:
            # GND always points down and rails up, also on the end of a horizontal wire
            gnd = self.is_gnd(n)
            self.power(n, x, y, 180 if d == ((0, -1) if gnd else (0, 1)) else 0)
        elif n in self.global_nets:
            self.label(n, x, y, {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[d], glob=True)
        else:       # local label: the name sits on its own piece of wire
            w = up(tw(n) + 0.8)
            self.wire(x, y, x + d[0] * w, y + d[1] * w)
            self.label(n, x + d[0] * w, y + d[1] * w, {(1, 0): 180, (-1, 0): 0, (0, -1): 270, (0, 1): 90}[d])

    # ------------------------------------------------------------------ trees
    def build(self, n, depth=0):
        node = {'net': n, 'shunts': [], 'series': [], 'label': False}
        self.claimed.add(n)
        for ri, pin in self.netmap.get(n, []):
            rec = self.recs[ri]
            if ri in self.assigned or not self.is_sat(rec):
                continue
            self.assigned.add(ri)
            m = rec['conns'][self.other(rec, pin)]
            if m is None or m == 'NC' or self.is_pwr(m):
                node['shunts'].append((ri, pin, m or 'NC'))
            elif depth < 4 and m not in self.claimed and not self.anchor_on(m):
                node['series'].append((ri, pin, self.build(m, depth + 1)))
            else:
                node['series'].append((ri, pin, {'net': m, 'terminal': True}))
        return node

    def anchor_on(self, n):
        return any(not self.is_sat(self.recs[ri]) for ri, _ in self.netmap.get(n, []))

    def mark_labels(self, node, drawn):
        """label a net only if some endpoint of it is not drawn inside this cluster (or it is global)"""
        if node.get('terminal'):
            return
        mine = set(drawn) | {(self.recs[ri]['ref'], p) for ri, p, _ in node['shunts']} | \
            {(self.recs[ri]['ref'], p) for ri, p, _ in node['series']}
        allp = {(self.recs[ri]['ref'], p) for ri, p in self.netmap.get(node['net'], [])}
        node['label'] = node['net'] in self.global_nets or node['net'] in self.flag_nets or bool(allp - mine) or \
            node.get('force_label', False) or not self.unnamed(node['net'])
        for ri, p, ch in node['series']:
            self.mark_labels(ch, {(self.recs[ri]['ref'], self.other(self.recs[ri], p))})

    # ------------------------------------------------------------------ node layout
    def lay(self, node, x, y, s, start_label=False):
        """draw node with its trunk starting at (x, y) going in direction s (+1 right, -1 left)"""
        cur = 0.0
        taps = []          # distances along the trunk where a part pin attaches
        ltap = None
        n = node['net']
        if node.get('terminal'):
            self.wire(x, y, x + s * G, y)
            self.endpoint(n, x + s * G, y, (s, 0))
            return
        if start_label and node['label']:
            self.endpoint(n, x, y, (-s, 0))
        elif node['label'] and n in self.global_nets:
            if node['series']:          # flag on a short branch above the trunk, so no wire runs through it
                cur += G
                self.wire(x + s * cur, y, x + s * cur, y - G)
                self.label(n, x + s * cur, y - G, 0 if s > 0 else 180, glob=True)
                ltap = cur
                cur += up(tw(n) + 2.6 + 1.27)
            else:
                node['_end'] = True     # no series part: flag on the far end of the trunk
        elif node['label']:
            cur += G
            self.label(n, x + s * cur, y, 0 if s > 0 else 180)
            ltap = cur
            cur += up(tw(n) + 1.27)
        if node.get('compact') and len(node['shunts']) == 1 and not node['series']:
            ri, pin, m = node['shunts'][0]
            rec = self.recs[ri]
            rot, L = self.two_pin_rot(rec, pin, (-s, 0))
            a0 = cur + G
            self._trunk(x, y, s, [], a0)
            self.place_2pin(rec, x + s * (a0 + L), y, rot, 'below')
            fx = x + s * (a0 + 2 * L)
            self.wire(fx, y, fx + s * G, y)
            self.endpoint(m, fx + s * G, y, (s, 0))
            return
        # shunts: rails above the trunk, everything else below
        shunts = sorted(node['shunts'], key=lambda t: (not (self.is_pwr(t[2]) and not self.is_gnd(t[2])), t[0]))
        for ri, pin, m in shunts:
            rec = self.recs[ri]
            hw = self.halfw(rec)
            slot = up(G + 2 * hw + 0.6 + self.fields_w(rec) + 1.27)
            left = cur if s > 0 else -(cur + slot)
            cxo = snap(left + G + hw) if s > 0 else snap(left + G + hw)
            cx = x + cxo
            dirn = (0, -1) if (self.is_pwr(m) and not self.is_gnd(m)) else (0, 1)
            rot, L = self.two_pin_rot(rec, pin, (-dirn[0], -dirn[1]))
            cy = y + dirn[1] * L
            self.place_2pin(rec, cx, cy, rot, 'right')
            self.endpoint(m, cx, y + dirn[1] * 2 * L, dirn)
            taps.append(abs(cxo))
            cur += slot
        series = node['series']
        if ltap is not None:
            self._splits = [ltap]
        if not series:
            end = max(taps + ([ltap] if ltap is not None else [])) if (taps or ltap) else G
            if node.get('_end'):
                end += G if taps else 0
                self.endpoint(n, x + s * end, y, (s, 0))
            self._trunk(x, y, s, taps, end)
            return
        # series parts: first inline, the rest on a comb below
        rows = []
        for ri, pin, ch in series:
            rec = self.recs[ri]
            rot, L = self.two_pin_rot(rec, pin, (-s, 0))
            rows.append((rec, rot, L, ch))
        bus = cur + G
        if len(rows) == 1:
            rec, rot, L, ch = rows[0]
            a = cur + G
            self._trunk(x, y, s, taps, a)
            cx = x + s * (a + L)
            self.place_2pin(rec, cx, y, rot, 'below')
            fx = x + s * (a + 2 * L)
            self._child(ch, fx, y, s)
            return
        # comb: vertical bus at `bus`, each row horizontal
        self._trunk(x, y, s, taps + [bus], bus)
        yy = y
        prev_bottom = None
        bx = x + s * bus
        row_y = []
        for k, (rec, rot, L, ch) in enumerate(rows):
            # measure this row
            items = self.capture(self._row, rec, rot, L, ch, bx, 0.0, s)
            rr = union(r for it in items for r in self.rects(it))
            if k == 0:
                yy = y
            else:
                yy = snap(prev_bottom + 1.5 - rr.y0)
                if yy < row_y[-1] + 2 * G:
                    yy = row_y[-1] + 2 * G
            self._row(rec, rot, L, ch, bx, yy, s)
            prev_bottom = yy + rr.y1
            row_y.append(yy)
        for a, b in zip(row_y, row_y[1:]):
            self.wire(bx, a, bx, b)
        for yy_ in row_y[1:-1]:
            self.junction(bx, yy_)
        if len(row_y) > 1:
            self.junction(bx, row_y[0])

    def _row(self, rec, rot, L, ch, bx, yy, s):
        a = G
        self.wire(bx, yy, bx + s * a, yy)
        self.place_2pin(rec, bx + s * (a + L), yy, rot, 'below')
        self._child(ch, bx + s * (a + 2 * L), yy, s)

    def _child(self, ch, fx, y, s):
        if ch.get('terminal'):
            self.wire(fx, y, fx + s * G, y)
            self.endpoint(ch['net'], fx + s * G, y, (s, 0))
        else:
            self.wire(fx, y, fx + s * G, y)
            self.lay(ch, fx + s * G, y, s)

    def _trunk(self, x, y, s, taps, end):
        extra, self._splits = getattr(self, '_splits', []), []
        pts = sorted({0.0, *[round(t, 3) for t in taps + extra if t <= end], round(end, 3)})
        for a, b in zip(pts, pts[1:]):
            if b - a > 1e-6:
                self.wire(x + s * a, y, x + s * b, y)
        for t in taps:
            if 0 < t < end - 1e-6:
                self.junction(x + s * t, y)

    # ------------------------------------------------------------------ banks
    def lay_bank(self, parts, x0, y0):
        """decoupling bank: parts joining (top, bot) supply nets; returns nothing"""
        top, bot, feeds = self._bank_nets
        xb = x0
        for k, (ri, src, fp) in enumerate(feeds):       # rail fed through a ferrite / 0R: drawn in line with the bus
            rec = self.recs[ri]
            rot, L = self.two_pin_rot(rec, fp, (-1, 0))
            fy = y0 - k * 10.16
            self.endpoint(src, x0, fy, (0, -1))
            m = max(G, up(self.fields_w(rec) / 2 - L + 1.5)) if not self.val_inside(rec) else G
            self.wire(x0, fy, x0 + m, fy)
            self.place_2pin(rec, x0 + m + L, fy, rot, 'below')
            xb = x0 + m + 2 * L
        if feeds:
            self.wire(xb, y0, xb + G, y0)
            for k in range(1, len(feeds)):
                self.wire(xb, y0 - k * 10.16, xb + G, y0 - k * 10.16)
                self.wire(xb + G, y0 - k * 10.16, xb + G, y0 - (k - 1) * 10.16)
            xb += G
        geo, cx = [], xb + (G if feeds else 0)
        for ri, tp, bp in parts:
            rec = self.recs[ri]
            hw = self.halfw(rec)
            rot, L = self.two_pin_rot(rec, tp, (0, -1))
            geo.append((rec, rot, L, cx))
            cx += up(G + 2 * hw + 0.6 + self.fields_w(rec) + 1.27)
        if not geo:
            self.endpoint(top, xb, y0, (1, 0))
            return
        maxL = max(g[2] for g in geo)
        ytop, ybot = y0, y0 + 2 * maxL
        for rec, rot, L, x in geo:
            self.place_2pin(rec, x, ytop + L, rot, 'right')
            if ytop + 2 * L < ybot - 1e-6:
                self.wire(x, ytop + 2 * L, x, ybot)
        xs = [g[3] for g in geo]
        if feeds:
            self.wire(xb, ytop, xs[0], ytop)
        for x1, x2 in zip(xs, xs[1:]):
            self.wire(x1, ytop, x2, ytop); self.wire(x1, ybot, x2, ybot)
        if feeds or top in self.rail_nets:
            self.endpoint(top, xs[-1], ytop, (1, 0))
        else:
            self.endpoint(top, xs[0], ytop, (0, -1))
        self.endpoint(bot, xs[0], ybot, (0, 1))

    # ------------------------------------------------------------------ V1-style pin rows
    def linear(self, node):
        """node as a list of stages (one pin row, no branches), or None if it needs its own cluster"""
        out = []
        while True:
            if node.get('terminal'):
                out.append({'net': node['net'], 'shunts': [], 'end': True}); return out
            glob = node['label'] and node['net'] in self.global_nets
            if len(node['series']) > 1 or (glob and node['series']) or any(m == 'NC' for *_, m in node['shunts']):
                return None
            st = {'net': node['net'], 'label': node['label'], 'shunts': list(node['shunts']), 'link': None}
            out.append(st)
            if not node['series']:
                return out
            ri, pin, ch = node['series'][0]
            st['link'] = (ri, pin)
            node = ch

    def side_rows(self, a, s, trees, groups):
        """draw one side of an anchor: straight rows, supply pins on shared vertical buses (GND down, rails up),
        pull-ups / pull-downs as combs above / below the side, series parts in line and aligned.
        returns the trees that need a cluster of their own: [(pin, node, x, y, s, stub items)]"""
        pins = self.lib.pins(a['lib_id'], a['unit'])
        P = []
        for q, n in a['conns'].items():
            wx, wy, d = self.pinpos(a['lib_id'], a['unit'], a['x'], a['y'], 0, q)
            if d[0] == s and n is not None:
                P.append((wy, wx, q, n))
        if not P:
            return []
        P.sort(key=lambda t: (t[0], t[2]))
        ys_all = [self.pinpos(a['lib_id'], a['unit'], a['x'], a['y'], 0, q) for q in pins]
        ys_all = [y for _, y, d in ys_all if d[0] == s]
        base = max(s * t[1] for t in P)
        X = lambda u: s * (base + u)
        yt, yb = min(ys_all) - G, max(ys_all) + G
        treeof = {q: node for p, node in trees for q in groups[p]}
        cols, rows, seen, prev = {}, [], set(), None
        npins = {}
        for wy, wx, q, n in P:
            npins.setdefault(n, set()).add(wy)
        for wy, wx, q, n in P:
            if (wx, wy) in seen:
                continue                    # stacked pins
            seen.add((wx, wy))
            if n == 'NC':
                self.noconnect(wx, wy); prev = None; continue
            if self.is_gnd(n) or (n in self.power_nets and not a['side_labels']) or \
                    (n in self.rail_nets and len(npins[n]) > 1):
                cols.setdefault(n, []).append((wx, wy)); prev = None; continue
            if prev is not None and prev['net'] == n:
                prev['pts'].append((wx, wy))
            else:
                prev = {'net': n, 'pts': [(wx, wy)], 'node': treeof.get(q), 'pin': q}
                rows.append(prev)
        first = len(self.items)
        cur, lastw = 0.0, 0.0

        def alloc(left, right):
            nonlocal cur, lastw
            x = max(up(cur + left), lastw + G)
            cur, lastw = x + right, x
            return x

        joins = any(len(r['pts']) > 1 for r in rows)
        if joins:
            lastw = G

        def column(n, pts, u):
            gnd = self.is_gnd(n)
            ys = sorted(y for _, y in pts) + [yb] if gnd else [yt] + sorted(y for _, y in pts)
            for y1, y2 in zip(ys, ys[1:]):
                self.wire(X(u), y1, X(u), y2)
            self.endpoint(n, X(u), yb if gnd else yt, (0, 1) if gnd else (0, -1))

        def halfcol(n):         # (towards the pins, away from the pins)
            if n in self.power_nets:
                return tw(n) / 2 + 0.4, tw(n) / 2 + 0.4
            return (2.4, 0.4) if s > 0 else (0.4, 2.4)      # vertical net name, left of its wire

        for n in sorted(cols, key=lambda n: (not self.is_gnd(n), n)):
            u = alloc(halfcol(n)[0] if cur else 0, halfcol(n)[1])
            for wx, wy in cols[n]:
                self.wire(wx, wy, X(u), wy)
            column(n, cols[n], u)
        lastw_col = lastw
        # rows
        flat, loose = [], []
        for r in rows:
            r['y'] = r['pts'][0 if r['node'] else (len(r['pts']) - 1) // 2][1]
            r['brk'], r['gaps'] = {0.0}, []
            if len(r['pts']) > 1:
                r['brk'].add(G)
                for wx, wy in r['pts']:
                    if wy != r['y']:
                        self.wire(wx, wy, X(G), wy)
                for p1, p2 in zip(r['pts'], r['pts'][1:]):
                    self.wire(X(G), p1[1], X(G), p2[1])
            if r['node'] is None:
                r['stages'], r['endnet'] = [], r['net']; flat.append(r); continue
            r['stages'] = self.linear(r['node'])
            if r['stages'] is None:
                loose.append(r); continue
            last = r['stages'][-1]
            r['endnet'] = last['net'] if last.get('end') or (last['label'] and last['shunts'] or last['label']) else None
            flat.append(r)
        # a single resistor / inductor to a rail is drawn in line when neighbours share the rail
        def cand(r):
            st = r['stages'][-1] if r['stages'] else None
            if not st or st.get('end') or len(st['shunts']) != 1:
                return None
            ri, pin, m = st['shunts'][0]
            pre = self.recs[ri]['ref'].rstrip('0123456789')
            if pre not in ('R', 'L', 'FB') or (st['label'] and st['net'] in self.global_nets):
                return None
            return m, pre
        cnt = {}
        for r in flat:
            c = cand(r)
            if c:
                cnt[c[0]] = cnt.get(c[0], 0) + 1
        for r in flat:
            c = cand(r)
            if c and (c[1] != 'R' or cnt[c[0]] > 1):
                st = r['stages'][-1]
                ri, pin, m = st['shunts'].pop()
                st['link'] = (ri, pin)
                r['inline'] = (len(r['stages']) - 1, m)
                r['endnet'] = m if (a['side_labels'] and not self.is_gnd(m)) or \
                    (m in self.rail_nets and cnt[m] < 2) else None
                r['bus'] = r['endnet'] is None
        ucol = max(cur, lastw)
        simple = []
        for r in flat:
            st = r['stages']
            n_link = sum(1 for t in st if t.get('link'))
            if r['endnet'] is not None and n_link <= 1 and not any(t['shunts'] for t in st) and \
                    not any(t.get('label') and t.get('link') for t in st):
                simple.append(r)
        everything = flat
        flat = [r for r in flat if not any(r is q for q in simple)]
        nst = max([len(r['stages']) for r in flat], default=0)
        for k in range(nst):
            act = [r for r in flat if k < len(r['stages']) and not r['stages'][k].get('end')]
            # names of nets that carry on past this point
            lab = [r for r in act if r['stages'][k]['label'] and (r['stages'][k]['link'])]
            if lab:
                u0 = max(up(cur + 0.6), lastw + G)
                for r in lab:
                    n = r['stages'][k]['net']
                    self.label(n, X(u0), r['y'], 0 if s > 0 else 180)
                    r['brk'].add(u0)
                cur = u0 + max(tw(r['stages'][k]['net']) for r in lab) + 0.6; lastw = u0
            taps = {}
            for r in act:
                for ri, pin, m in r['stages'][k]['shunts']:
                    taps.setdefault((not self.is_gnd(m), m), []).append((r, ri, pin))
            for (isup, m), lst in sorted(taps.items(), key=lambda t: t[0]):
                got = []
                for i, (r, ri, pin) in enumerate(lst):
                    rec = self.recs[ri]
                    tight = self.val_inside(rec)
                    hw = self.halfw(rec)
                    lft, rgt = (2.8, 1.3) if tight else (hw + 0.3, hw + 0.8 + self.fields_w(rec))
                    if len(lst) == 1 and m in self.power_nets:
                        lft, rgt = max(lft, tw(m) / 2 + 0.4), max(rgt, tw(m) / 2 + 0.4)
                    elif i == 0 and m in self.power_nets:
                        lft = max(lft, tw(m) / 2 - 2)
                    u = alloc(lft, rgt) if s > 0 else alloc(rgt, lft)
                    d = -1 if isup else 1
                    y0 = yt if isup else yb
                    rot, L = self.two_pin_rot(rec, pin, (0, -d))
                    self.wire(X(u), r['y'], X(u), y0)
                    r['brk'].add(u)
                    self.place_2pin(rec, X(u), y0 + d * L, rot, 'tight' if tight else 'right')
                    got.append((u, y0 + d * 2 * L))
                far = (min if isup else max)(g[1] for g in got)
                for u, y in got:
                    if y != far:
                        self.wire(X(u), y, X(u), far)
                for g1, g2 in zip(got, got[1:]):
                    self.wire(X(g1[0]), far, X(g2[0]), far)
                self.endpoint(m, X(got[len(got) // 2][0]), far, (0, -1) if isup else (0, 1))
            links = [r for r in act if r['stages'][k]['link']]
            if links:
                need, geo = 0, []
                for r in links:
                    ri, pin = r['stages'][k]['link']
                    rec = self.recs[ri]
                    rot, L = self.two_pin_rot(rec, pin, (-s, 0))
                    b = self.body(rec['lib_id'], rec['unit'], 0, 0, rot, pins=False)
                    lead = L - max(abs(b.x0), abs(b.x1))
                    geo.append((r, rec, rot, L, lead))
                    need = max(need, tw(rec['ref']) + self.refgap(rec) + 0.4 - lead)
                u0 = max(up(cur + need), lastw + G)
                cur, lastw = self._links(geo, u0, X, s)
            buses = {}
            for r in flat:
                if r.get('bus') and r['inline'][0] == k:
                    buses.setdefault(r['inline'][1], []).append(r)
            for m, rs in sorted(buses.items(), key=lambda t: (not self.is_gnd(t[0]), t[0])):
                u = alloc(halfcol(m)[0] - 2 if m in self.power_nets else 0, halfcol(m)[1])
                for r in rs:
                    r['brk'].add(u); r['stop'] = u
                column(m, [(0, r['y']) for r in rs], u)
        ue = max(up(cur), lastw + G) if (cur or lastw) else G
        # simple rows: runs of neighbours share one label column, at the first distance that is clear
        simple.sort(key=lambda r: r['y'])
        runs = []
        for r in simple:
            if runs and r['y'] - runs[-1][-1]['y'] <= G * 1.01 + (runs[-1][-1]['pts'][-1][1] - runs[-1][-1]['y']) + \
                    (r['y'] - r['pts'][0][1]):
                runs[-1].append(r)
            else:
                runs.append([r])
        for run in runs:
            geo = []
            for r in run:
                for t in r['stages']:
                    if t.get('link'):
                        ri, pin = t['link']
                        rec = self.recs[ri]
                        rot, L = self.two_pin_rot(rec, pin, (-s, 0))
                        b = self.body(rec['lib_id'], rec['unit'], 0, 0, rot, pins=False)
                        geo.append((r, rec, rot, L, L - max(abs(b.x0), abs(b.x1))))
            need = max([tw(g[1]['ref']) + self.refgap(g[1]) + 0.4 - g[4] for g in geo], default=0)
            obs = [q for it in self.items[first:] for q in self.rects(it)]
            u = max(up(ucol + need), (lastw_col + G) if (ucol or joins) else G)
            while True:
                gaps0 = [list(r['gaps']) for r in run]
                keep = len(self.items)

                def draw():
                    e = u
                    if geo:
                        c, l = self._links(geo, u, X, s)
                        e = max(up(c), l + G)
                    for r in run:
                        r['ue'] = e
                        self._row_end(r, X(e), s)
                items = self.capture(draw)
                mine = [q for it in items for q in self.rects(it)]
                if not any(q.hit(o, 0.15) for q in mine for o in obs) or u > ue + 60:
                    self.items += items
                    break
                for r, g0 in zip(run, gaps0):
                    r['gaps'] = g0
                u += G
        flat = everything
        out = []
        for r in flat + loose:
            k0 = len(self.items)
            end = r.get('stop')
            if end is None and r['node'] is not None and r['stages'] is not None and r['endnet'] is None:
                end = max([b for b in r['brk']] + [g[1] for g in r['gaps']])     # row ends at its last tap
            if end is None:
                end = r.get('ue', ue)
                if r['stages'] is not None and 'ue' not in r:
                    self._row_end(r, X(ue), s)
            wx0 = next(p[0] for p in r['pts'] if p[1] == r['y'])
            bk = sorted({b for b in r['brk'] if b <= end} | {end} | {g for gp in r['gaps'] for g in gp})
            for u1, u2 in zip(bk, bk[1:]):
                if (u1, u2) not in r['gaps']:
                    self.wire(wx0 if u1 == 0 else X(u1), r['y'], X(u2), r['y'])
            if r['stages'] is None:
                out.append((r['pin'], r['node'], X(ue), r['y'], s, self.items[k0:]))
        return out

    def _row_end(self, r, x, s):
        if r['endnet'] in self.power_nets:      # side_labels: rail as a flag
            self.label(r['endnet'], x, r['y'], 0 if s > 0 else 180, glob=True)
        else:
            self.endpoint(r['endnet'], x, r['y'], (s, 0))

    def _links(self, geo, u0, X, s):
        """in-line parts of several rows, aligned at u0; parts too tall for the row pitch are staggered.
        returns (outer edge, outermost pin)"""
        lanes, uend, last = [[], []], u0, u0
        self._row_s = s

        def hh(rec, rot):
            b = self.body(rec['lib_id'], rec['unit'], 0, 0, rot, pins=False)
            return max(abs(b.y0), abs(b.y1), 1.4 if rec['dnp'] else 0)
        for r, rec, rot, L, lead in sorted(geo, key=lambda g: g[0]['y']):
            h = hh(rec, rot)
            ln = next((i for i, l in enumerate(lanes) if not l or r['y'] - l[-1][0] > h + l[-1][1] + 0.3), 1)
            lanes[ln].append((r['y'], h, r, rec, rot, L, lead))
        for ln in lanes:
            u = u0 if ln is lanes[0] else up(uend + max([tw(t[3]['ref']) + self.refgap(t[3]) + 0.4 - t[6] for t in ln], default=0))
            for y, h, r, rec, rot, L, lead in ln:
                self.place_2pin(rec, X(u + L), y, rot, 'row')
                r['gaps'].append((u, u + 2 * L))
                last = max(last, u + 2 * L)
                uend = max(uend, u + 2 * L + (0 if self.val_inside(rec) else tw(rec['value'] or '') + 0.8 - lead))
        return uend, last

    def end_pins(self, a):
        """top / bottom pins: runs of one net are joined, one symbol or label per run"""
        pins = self.lib.pins(a['lib_id'], a['unit'])
        for dy in (1, -1):
            P, seen = [], set()
            for q, n in a['conns'].items():
                wx, wy, d = self.pinpos(a['lib_id'], a['unit'], a['x'], a['y'], 0, q)
                if d[1] == dy and n is not None and (wx, wy) not in seen:
                    seen.add((wx, wy)); P.append((wx, wy, n))
            runs = []
            for wx, wy, n in sorted(P):
                if n == 'NC':
                    self.noconnect(wx, wy); runs.append((None, [])); continue
                if runs and runs[-1][0] == n:
                    runs[-1][1].append((wx, wy))
                else:
                    runs.append((n, [(wx, wy)]))
            for n, pts in runs:
                if n is None:
                    continue
                ye = max(dy * y for _, y in pts) * dy + dy * G
                for wx, wy in pts:
                    self.wire(wx, wy, wx, ye)
                for p1, p2 in zip(pts, pts[1:]):
                    self.wire(p1[0], ye, p2[0], ye)
                mx = pts[(len(pts) - 1) // 2][0]
                self.endpoint(n, mx, ye, (0, dy))

    def dots(self, items):
        """junction dot wherever three or more wire ends / pins meet"""
        cnt, have = {}, set()
        key = lambda x, y: (round(float(x), 2), round(float(y), 2))
        for it in items:
            if it[0] == 'wire':
                for p in kids(kid(it, 'pts'), 'xy'):
                    cnt[key(p[1], p[2])] = cnt.get(key(p[1], p[2]), 0) + 1
            elif it[0] == 'junction':
                have.add(key(*kid(it, 'at')[1:3]))
            elif it[0] == 'symbol':
                at = kid(it, 'at'); lib_id = kid(it, 'lib_id')[1]; unit = int(kid(it, 'unit')[1])
                for q in {self.pinpos(lib_id, unit, float(at[1]), float(at[2]), srot_of(it), n)[:2]
                          for n in self.lib.pins(lib_id, unit)}:
                    cnt[key(*q)] = cnt.get(key(*q), 0) + 1
        return [k for k, c in cnt.items() if c >= 3 and k not in have]

    # ------------------------------------------------------------------ main
    def is_sat(self, rec):
        if len(rec['conns']) != 2 or len(self.lib.pins(rec['lib_id'], rec['unit'])) != 2:
            return False
        p = rec['ref'].rstrip('0123456789')
        return p in SAT_PREFIX

    def write(self, path, sheet_uuid):
        self._live = True
        # #PWR / #FLG references unique over the project: page number in the thousands
        import board
        pages = [n for n, _ in board.SHEETS]
        page_name = os.path.splitext(os.path.basename(path))[0]
        self.pwr_n = 0
        recs = self.recs
        self.netmap = {}
        for i, r in enumerate(recs):
            for p, n in r['conns'].items():
                if n is not None and n != 'NC':
                    self.netmap.setdefault(n, []).append((i, p))
        self.claimed, self.assigned = set(), set()
        anchors = [r for r in recs if not self.is_sat(r)]
        blocks = []

        # ---- 1. trees hanging off anchor pins
        plan = {}
        for a in anchors:
            pins = self.lib.pins(a['lib_id'], a['unit'])
            for p, n in sorted(a['conns'].items(), key=lambda t: (pins[t[0]][2], -pins[t[0]][1], pins[t[0]][0])):
                if n is None or n == 'NC' or self.is_pwr(n) or n in self.claimed:
                    continue
                if not any(self.is_sat(recs[ri]) and ri not in self.assigned for ri, _ in self.netmap.get(n, [])):
                    continue
                d = OUT[pins[p][2]]
                if d[1] != 0:
                    continue            # top/bottom pins: drawn as a labelled cluster instead
                node = self.build(n)
                plan.setdefault(a['i'], []).append((p, node))

        # ---- 2. decoupling banks and orphan clusters
        banks = {}
        for r in recs:
            if not self.is_sat(r) or r['i'] in self.assigned:
                continue
            (p1, n1), (p2, n2) = r['conns'].items()
            if n1 and n2 and self.is_pwr(n1) and self.is_pwr(n2):
                if self.is_gnd(n1) and not self.is_gnd(n2):
                    p1, n1, p2, n2 = p2, n2, p1, n1
                self.assigned.add(r['i'])
                banks.setdefault((n1, n2, r['near']), []).append((r['i'], p1, p2))
        feeds = {}
        for (n1, n2, nr), ps in list(banks.items()):
            if self.is_gnd(n2) or self.is_gnd(n1) or not {n1, n2} & self.rail_nets:
                continue
            for ri, p1, p2 in ps:
                dst, src, dp, sp = (n2, n1, p2, p1) if n2 in self.rail_nets else (n1, n2, p1, p2)
                feeds.setdefault(dst, []).append((ri, src, sp))
                banks.setdefault((dst, 'GND', None), [])
            del banks[(n1, n2, nr)]
        orphans = []
        for r in recs:
            if not self.is_sat(r) or r['i'] in self.assigned:
                continue
            nets = [n for n in r['conns'].values() if n and n != 'NC' and not self.is_pwr(n)]
            nets.sort(key=lambda n: -sum(1 for ri, _ in self.netmap[n] if ri not in self.assigned))
            root = nets[0]
            node = self.build(root)
            node['force_label'] = True
            orphans.append(node)

        def mean_pos(ris):
            xs = [recs[i]['x'] for i in ris]; ys = [recs[i]['y'] for i in ris]
            return sum(xs) / len(xs), sum(ys) / len(ys)

        def tree_parts(node):
            out = []
            if node.get('terminal'):
                return out
            for ri, _, _ in node['shunts']:
                out.append(ri)
            for ri, _, ch in node['series']:
                out.append(ri); out += tree_parts(ch)
            return out

        # ---- 3. anchor blocks
        def anchor_block(a):
            pins = self.lib.pins(a['lib_id'], a['unit'])
            trees = plan.get(a['i'], [])
            groups = {}
            for p, node in trees:
                side = sorted((q for q in a['conns'] if pins[q][2] == pins[p][2]), key=lambda q: (pins[q][1], pins[q][0]))
                k = side.index(p)
                lo = k
                while lo > 0 and a['conns'][side[lo - 1]] == node['net']:
                    lo -= 1
                hi = k
                while hi < len(side) - 1 and a['conns'][side[hi + 1]] == node['net']:
                    hi += 1
                groups[p] = [p] + [q for q in side[lo:hi + 1] if q != p]
            node_pins = {q for g in groups.values() for q in g}
            for p, node in trees:
                self.mark_labels(node, {(a['ref'], q) for q in groups[p]})
            for p, node in trees:
                pass
            # anchor symbol, then its pins side by side
            before = len(self.items)
            self.symbol(a['lib_id'], a['ref'], a['x'], a['y'], value=a['value'], fields=a['fields'], dnp=a['dnp'],
                        unit=a['unit'])
            sym = self.items[before]
            for p in kids(sym, 'property'):
                if p[1] in ('Reference', 'Value'):
                    p[3] = ['at', f(a['x']), f(a['y']), 0]
            self.end_pins(a)
            stub_items, starts = {}, []
            for sd in (-1, 1):
                mine = [t for t in trees if OUT[pins[t[0]][2]][0] == sd]
                for p, node, sx_, sy_, s_, its in self.side_rows(a, sd, mine, groups):
                    stub_items[p] = its
                    starts.append((p, node, sx_, sy_, s_))
            obstacles = []
            owner = {}
            for it in self.items[before:]:
                rs = self.rects(it) if it is not sym else [self.rects(it)[0]]
                obstacles += rs
                for q, its in stub_items.items():
                    if any(it is j for j in its):
                        for r_ in rs:
                            owner[id(r_)] = q
            # staircase fan-out: clusters on closely spaced pins get their own rows via non-crossing dog-legs
            fan, fan_order = {}, []
            for side in (1, -1):
                ss = sorted([t for t in starts if t[4] == side], key=lambda t: t[3])
                if len(ss) < 2:
                    fan_order += ss
                    continue
                ext = []
                for p, node, sx_, sy_, s_ in ss:
                    rr = union(r_ for it in self.capture(self.lay, node, sx_, sy_, s_) for r_ in self.rects(it))
                    ext.append((sy_ - rr.y0, rr.y1 - sy_))
                if all(b2[3] - b1[3] >= e1[1] + e2[0] + 1.27 for b1, b2, e1, e2 in zip(ss, ss[1:], ext, ext[1:])):
                    fan_order += ss
                    continue
                t = [0.0]
                for (a1, b1), (a2, b2) in zip(ext, ext[1:]):
                    t.append(t[-1] + up(b1 + 1.27 + a2))
                m = len(ss) // 2
                off = ss[m][3] - t[m]
                ty = [snap(v + off) for v in t]
                sxr = ss[0][2]
                lo, hi = min(min(ty), ss[0][3]) - 3, max(max(ty), ss[-1][3]) + 3
                mine = {id(r_) for r_ in obstacles if owner.get(id(r_)) in {q[0] for q in ss}}
                e = 0.0
                for o in obstacles:
                    if id(o) in mine or o.y1 < lo or o.y0 > hi:
                        continue
                    if side > 0 and o.x1 > sxr + 0.1:
                        e = max(e, o.x1 - sxr)
                    if side < 0 and o.x0 < sxr - 0.1:
                        e = max(e, sxr - o.x0)
                cb = up(e + 1.27) if e else G
                ups = [i for i in range(len(ss)) if ty[i] < ss[i][3]]
                dns = [i for i in range(len(ss)) if ty[i] > ss[i][3]][::-1]
                for k, i in enumerate(ups):
                    fan[ss[i][0]] = (cb + k * G, ty[i] - ss[i][3])
                for k, i in enumerate(dns):
                    fan[ss[i][0]] = (cb + k * G, ty[i] - ss[i][3])
                for i in range(len(ss)):
                    if ty[i] == ss[i][3]:
                        fan[ss[i][0]] = (cb + max(len(ups), len(dns)) * G, 0.0)
                fan_order += [ss[i] for i in ups] + [ss[i] for i in dns] + \
                    [ss[i] for i in range(len(ss)) if ty[i] == ss[i][3]]
            # place trees: try a few orders, keep the one with fewest fallbacks / least spread
            best = None
            orders = [fan_order, sorted(starts, key=lambda t: t[3]), sorted(starts, key=lambda t: -t[3]),
                      sorted(starts, key=lambda t: (not t[1]['shunts'] or self.is_gnd(t[1]['shunts'][0][2]), t[3]))]
            for order in orders:
                placed, fails, spread, obs = [], [], 0, list(obstacles)
                for p, node, sx_, sy_, s in order:
                    ok = False
                    base = [r_ for it in self.capture(self.lay, node, sx_, sy_, s) for r_ in self.rects(it)]
                    bu = union(base)
                    skip = {id(r_) for r_ in obs if owner.get(id(r_)) == p}
                    live = [r_ for r_ in obs if id(r_) not in skip]
                    for dx, dy in ([fan[p]] if p in fan and order is fan_order else []) + CANDS:
                        ox, oy = s * dx, dy
                        legs = []
                        if dx:
                            legs.append(R(sx_, sy_, sx_ + ox, sy_))
                        if dy:
                            legs.append(R(sx_ + ox, sy_, sx_ + ox, sy_ + oy))
                        ub = R(bu.x0 + ox, bu.y0 + oy, bu.x1 + ox, bu.y1 + oy)
                        near = [o for o in live if o.hit(ub) or any(o.hit(l) for l in legs)]
                        hit = any(o.hit(l) for o in near for l in legs)
                        if not hit:
                            for o in near:
                                if any(o.hit(R(r_.x0 + ox, r_.y0 + oy, r_.x1 + ox, r_.y1 + oy)) for r_ in base):
                                    hit = True
                                    break
                        if hit:
                            continue
                        def draw(dx=dx, dy=dy, sx_=sx_, sy_=sy_, s=s, node=node):
                            if dx:
                                self.wire(sx_, sy_, sx_ + s * dx, sy_)
                            if dy:
                                self.wire(sx_ + s * dx, sy_, sx_ + s * dx, sy_ + dy)
                            self.lay(node, sx_ + s * dx, sy_ + dy, s)
                        items = self.capture(draw)
                        placed.append((p, draw, items)); spread += dx + abs(dy)
                        obs += [r_ for it in items for r_ in self.rects(it)]
                        ok = True
                        break
                    if not ok:
                        fails.append((p, node))
                        if os.environ.get('NEAT_DEBUG'):
                            print('  fallback', a['ref'], p, node['net'], file=sys.stderr)
                score = (len(fails), spread if order is not fan_order else spread * 0.5)
                if best is None or score < best[0]:
                    best = (score, placed, fails)
            _, placed, fails = best
            for p, draw, items in placed:
                self.items += items
            for p, node in fails:       # fall back: label on the pin, cluster drawn elsewhere
                wx, wy, d = self.pinpos(a['lib_id'], a['unit'], a['x'], a['y'], 0, p)
                self.endpoint(node['net'], wx + d[0] * G, wy, d)
                node['force_label'] = True
                orphans.append(node)
            # reference and value together, where they are clear of everything (above the body, as on V1)
            b = self.body(a['lib_id'], a['unit'], a['x'], a['y'], 0, pins=False)
            ref = a['ref']; val = a['value'] or self.lib.props(a['lib_id']).get('Value', '')
            w = max(tw(ref) + 1.1, tw(val))       # + unit letter
            mid = (b.x0 + b.x1) / 2
            obs = [r_ for it in self.items[before:] for r_ in (self.rects(it) if it is not sym else
                   [self.body(a['lib_id'], a['unit'], a['x'], a['y'], 0)])]
            for q in pins:
                wx, wy, d = self.pinpos(a['lib_id'], a['unit'], a['x'], a['y'], 0, q)
                if d[0]:
                    obs.append(R(wx, wy - 2.2, b.x0 if d[0] < 0 else b.x1, wy))
            obs += self.pin_nums(a['lib_id'], a['unit'], a['x'], a['y'], 0)
            ups = [(x_, y_) for y_ in [b.y0 - 1.4 - 1.27 * i for i in range(0, 24)] for x_ in
                   (b.x0, b.x1 - w, mid - w / 2, b.x0 - w - 1.27, b.x1 + 1.27)]
            dns = [(x_, y_) for y_ in [b.y1 + 3.6 + 1.27 * i for i in range(0, 24)] for x_ in
                   (b.x0, b.x1 - w, mid - w / 2, b.x0 - w - 1.27, b.x1 + 1.27)]
            order = sorted([(b.y0 - 1.4 - y_, i, x_, y_) for i, (x_, y_) in enumerate(ups)] +
                           [(y_ - b.y1 - 3.6 + 2.6, 200 + i, x_, y_) for i, (x_, y_) in enumerate(dns)])
            for _, _, x_, y_ in order:
                if not any(R(x_, y_ - 2.6, x_ + w, y_ + 0.75).hit(o, 0.3) for o in obs):
                    break
            nums = self.pin_nums(a['lib_id'], a['unit'], a['x'], a['y'], 0)
            if len(pins) == 1 and len(nums) == 1 and b.x0 == b.x1:      # test point: text beyond the circle
                wx, wy, d = self.pinpos(a['lib_id'], a['unit'], a['x'], a['y'], 0, next(iter(pins)))
                if d == (-1, 0):
                    x_, y_ = nums[0].x0 + nums[0].x1 - wx + 2.0, wy + 0.95
            for p in kids(sym, 'property'):
                if p[1] in ('Reference', 'Value'):
                    p[3] = ['at', f(x_), f(y_ - (1.9 if p[1] == 'Reference' else 0)), 0]
                    kid(p, 'effects')[:] = ['effects', ['font', ['size', '1.27', '1.27']], ['justify', 'left']]
            return self.items[before:]

        anchor_blocks = []
        for a in anchors:
            saved = self.items
            self.items = []
            its = anchor_block(a)
            self.items = saved
            anchor_blocks.append({'items': its, 'pos': (a['x'], a['y']), 'anchor': a, 'notes': []})

        # banks under the nearest anchor that uses the rail
        for (top, bot, near), parts in banks.items():
            px, py = mean_pos([ri for ri, _, _ in parts] or [ri for ri, _, _ in feeds[top]])
            cands = [blk for blk in anchor_blocks if near and blk['anchor'] and blk['anchor']['ref'] == near] or \
                [blk for blk in anchor_blocks if blk['anchor'] and top in blk['anchor']['conns'].values()] or anchor_blocks
            if cands:
                blk = min(cands, key=lambda b_: math.hypot(b_['pos'][0] - px, b_['pos'][1] - py))
                blk.setdefault('banks', []).append((top, bot, parts))
            else:
                anchor_blocks.append({'items': [], 'pos': (px, py), 'anchor': None, 'notes': [],
                                      'banks': [(top, bot, parts)]})
        # sub-groups (decoupling banks, stray passive clusters) are packed in rows under their anchor
        for blk in anchor_blocks:
            for top, bot, parts in blk.get('banks', []):
                for ci, chunk in enumerate([parts[i:i + 8] for i in range(0, len(parts), 8)] or [[]]):
                    self._bank_nets = (top, bot, feeds.get(top, []) if not ci and self.is_gnd(bot) else [])
                    blk.setdefault('subs', []).append(
                        self.capture(self.lay_bank, [(ri, a_, b_) for ri, a_, b_ in chunk], 0, 0))
        for node in orphans:
            self.mark_labels(node, set())
            node['label'] = True
            its = self.capture(self.lay, node, 0, 0, 1, True)
            ris = tree_parts(node)
            pos = mean_pos(ris) if ris else (0, 0)
            cands = [b_ for b_ in anchor_blocks if b_['anchor']]
            if cands:
                blk = min(cands, key=lambda b_: math.hypot(b_['pos'][0] - pos[0], b_['pos'][1] - pos[1]))
                blk.setdefault('subs', []).append(its)
            else:
                anchor_blocks.append({'items': its, 'pos': pos, 'anchor': None, 'notes': []})
        # power flags block
        if self.flag_nets:
            def flags():
                for k, net in enumerate(self.flag_nets):
                    fx, fy = (k % 5) * 33.02, (k // 5) * 12.7
                    if self.is_gnd(net):
                        self.flag(fx, fy); self.power(net, fx, fy, 0)
                        continue
                    self.wire(fx, fy, fx + 17.78, fy); self.flag(fx + 17.78, fy)
                    if net in self.power_nets:
                        self.power(net, fx, fy, 0)
                    else:
                        self.label(net, fx, fy, 0)
            anchor_blocks.append({'items': self.capture(flags), 'pos': (1e4, 1e4), 'anchor': None, 'notes': [],
                                  'title': 'POWER FLAGS (ERC)'})

        # ---- 4. notes travel with their block; first big note is the sheet title
        title = None
        for s_, x, y, size, near in self.notes:
            if title is None and size >= 2.5:
                title = (s_, size); continue
            named = [b_ for b_ in anchor_blocks if near and b_['anchor'] and b_['anchor']['ref'] == near]
            blk = named[0] if named else min(anchor_blocks, key=lambda b_: math.hypot(b_['pos'][0] - x,
                                             (b_['pos'][1] - y) * 1.5) + (0 if b_['pos'][1] >= y - 5 else 40))
            blk['notes'].append((-size if size >= 2 else 0, y, x, s_, size))
        for blk in anchor_blocks:
            if blk.get('title'):
                blk['notes'].append((0, 0, 0, blk['title'], 2.0))
            blk['core'] = blk['items']

        def assemble(wmax):
            for blk in anchor_blocks:
                core = blk['core']
                rr = union(r for it in core for r in self.rects(it)) if core else R(0, 0, 0, 0)
                items = list(core)
                x, y, rowh = rr.x0, rr.y1 + (7.62 if core else 0), 0.0
                for its in blk.get('subs', []):
                    br = union(r for it in its for r in self.rects(it))
                    w, h = br.x1 - br.x0, br.y1 - br.y0
                    if x > rr.x0 and x + w > rr.x0 + max(rr.x1 - rr.x0, wmax):
                        x, y, rowh = rr.x0, y + rowh + 5.08, 0.0
                    items += shift(its, snap(x - br.x0), snap(y - br.y0))
                    x += w + 7.62
                    rowh = max(rowh, h)
                if blk['notes']:
                    rr = union(r for it in items for r in self.rects(it))
                    yy = rr.y0 - 3.0
                    for *_, s_, size in reversed(sorted(blk['notes'])):
                        items += self.capture(Sheet.text, self, s_, rr.x0, yy, size)
                        yy -= size * 1.6 + 0.6
                blk['items'] = items
                blk['r'] = union(r for it in items for r in self.rects(it))

        # ---- 5. pack blocks on the page in reading order, smallest paper that takes them
        reading = sorted(anchor_blocks, key=lambda b_: (round(b_['pos'][1] / 60), b_['pos'][0]))
        for name, W, H, tall, GAP, wmax in [(n, w, h, t, g, m) for n, w, h in PAPERS[1:] for t in (False, True)
                                            for g in (10.16, 7.62) for m in (150.0, 220.0, 100.0, 300.0)]:
            assemble(wmax)
            order = sorted(reading, key=lambda b_: b_['r'].y0 - b_['r'].y1) if tall else reading
            tb = R(W - 120, H - 45, W, H)
            ok, placed, boxes = True, [], []
            for blk in order:
                w, h = blk['r'].x1 - blk['r'].x0, blk['r'].y1 - blk['r'].y0
                xs = sorted({15.0} | {b_.x1 + GAP for b_ in boxes})
                ys = sorted({26.0} | {b_.y1 + GAP for b_ in boxes})
                best = None
                for yy in ys:
                    if best is not None and yy > best[0]:
                        break
                    for xx in xs:
                        c = R(xx, yy, xx + w, yy + h)
                        if xx + w > W - 15 or yy + h > H - 15 or c.hit(tb, 2):
                            continue
                        if any(c.hit(b_, GAP - 0.1) for b_ in boxes):
                            continue
                        if best is None or (yy, xx) < best:
                            best = (yy, xx)
                        break
                if best is None:
                    ok = False
                    break
                yy, xx = best
                boxes.append(R(xx, yy, xx + w, yy + h))
                placed.append((blk, xx, yy))
            if ok:
                break
        else:
            raise RuntimeError('sheet does not fit on ' + name)
        self.paper = name
        out = []
        for blk, x, y in placed:
            out += shift(blk['items'], snap(x - blk['r'].x0), snap(y - blk['r'].y0))
        self.items = out
        base = 1000 * (pages.index(page_name) + 2 if page_name in pages else 90)
        n = 0
        for it in self.items:
            if it[0] == 'symbol':
                rp = next(p for p in kids(it, 'property') if p[1] == 'Reference')
                if rp[2][:4] in ('#PWR', '#FLG'):
                    n += 1
                    rp[2] = Q(f'{rp[2][:4]}{base + n}')
                    next(walk(it, 'reference'))[1] = rp[2]
        for x, y in self.dots(self.items):
            self.junction(x, y)
        if title:
            Sheet.text(self, title[0], 15, 18, title[1])
        super().write(path, sheet_uuid)


def shift(items, dx, dy):
    """translate drawn items in place (wires, labels, symbols and their fields, texts, junctions)"""
    def mv(at):
        at[1] = f(float(at[1]) + dx); at[2] = f(float(at[2]) + dy)
    for it in items:
        t = it[0]
        if t == 'wire':
            for p in kids(kid(it, 'pts'), 'xy'):
                mv(p)
        else:
            a = kid(it, 'at')
            if a:
                mv(a)
            for p in kids(it, 'property'):
                mv(kid(p, 'at'))
    return items
