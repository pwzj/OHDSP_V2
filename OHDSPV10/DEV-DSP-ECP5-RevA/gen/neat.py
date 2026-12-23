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
CHAR = 0.82          # stroke-font advance per char, as a fraction of text size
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


def xf(lx, ly, x, y, rot):
    a = math.radians(rot)
    c, s = round(math.cos(a)), round(math.sin(a))
    return x + lx * c - ly * s, y - (lx * s + ly * c)


class NeatSheet(Sheet):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.recs, self.notes, self.flag_nets = [], [], []
        self._geo = {}
        self._live = False

    # ------------------------------------------------------------------ script-facing API
    def part(self, lib_id, ref, x, y, conns, value=None, fields=None, dnp=False, stub=2.54, unit=1,
             bus=False, side_labels=False, near=None):
        # near: ref of the IC a decoupling capacitor belongs to. Without it, every capacitor on the same rail
        # is drawn as one bank, which hides which IC each one is for.
        if self._live:
            return super().part(lib_id, ref, x, y, conns, value, fields, dnp, stub, unit, bus, side_labels)
        conns = {str(k): v for k, v in conns.items()}
        self.recs.append(dict(lib_id=lib_id, ref=ref, x=snap(x), y=snap(y), conns=conns, value=value, fields=fields,
                              dnp=dnp, unit=unit, bus=bus, side_labels=side_labels, near=near,
                              i=len(self.recs)))
        for k, v in conns.items():
            if v is not None:
                self.expected[(ref, k)] = v
        return snap(x), snap(y)

    def text(self, s, x, y, size=2.0):
        if self._live:
            return super().text(s, x, y, size)
        self.notes.append((s, x, y, size))

    def pwr_flag(self, net):
        self.flag_nets.append(net)

    @staticmethod
    def unnamed(net):
        """nets left without a label when they are fully wired: header side of series parts, LED anodes. All others
        are labelled, so that they keep a readable name on the PCB."""
        return re.match(r'(H\d_|X_|D\d+_A|.*_R$)', net) is not None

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
        # value text centred beyond the symbol, away from the wire it hangs on
        d = {0: (0, 1) if gnd else (0, -1), 180: (0, -1) if gnd else (0, 1),
             90: (1, 0) if gnd else (-1, 0), 270: (-1, 0) if gnd else (1, 0)}[rot]
        if d[1]:
            pos, just = (x, y + d[1] * 4.2 if d[1] > 0 else y - 3.8), []
        else:
            pos, just = (x + d[0] * 3.0, y), (['left'] if (d[0] > 0) != (rot == 90) else ['right'])
        for p in kids(self.items[k], 'property'):
            if p[1] == 'Value':
                p[3] = ['at', f(pos[0]), f(pos[1]), 90 if rot in (90, 270) else 0]      # reads horizontally
                kid(p, 'effects')[:] = ['effects', ['font', ['size', '1.27', '1.27']]] + ([['justify'] + just] if just else [])

    def flag(self, *a, **k):
        self._guard(); super().flag(*a, **k)

    def junction(self, x, y):
        self.items.append(['junction', ['at', f(snap(x)), f(snap(y))], ['diameter', '0'], ['color', 0, 0, 0, 0],
                           ['uuid', uid()]])

    # ------------------------------------------------------------------ geometry
    def geo(self, lib_id, unit):
        key = (lib_id, unit)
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
                    elif g[0] == 'pin':
                        at = kid(g, 'at'); ln = float(kid(g, 'length')[1])
                        px, py, a = float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0
                        pts += [(px, py), (px + ln * math.cos(math.radians(a)), py + ln * math.sin(math.radians(a)))]
            self._geo[key] = pts
        return self._geo[key]

    def body(self, lib_id, unit, x, y, rot):
        p = [xf(a, b, x, y, rot) for a, b in self.geo(lib_id, unit)]
        return R(min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p))

    def pinpos(self, lib_id, unit, x, y, rot, num):
        lx, ly, a, _, _ = self.lib.pins(lib_id, unit)[str(num)]
        wx, wy = xf(lx, ly, x, y, rot)
        t = math.radians(a + rot)
        return wx, wy, (-round(math.cos(t)), round(math.sin(t)))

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
            return [self._txt_rect(float(at[1]), float(at[2]), it[1], sz, 0, ['left', 'bottom'])]
        if t == 'symbol':
            lib_id = kid(it, 'lib_id')[1]; at = kid(it, 'at'); unit = int(kid(it, 'unit')[1])
            out = [self.body(lib_id, unit, float(at[1]), float(at[2]), int(float(at[3])))]
            for p in kids(it, 'property'):
                if kid(p, 'hide') or not p[2]:
                    continue
                pa = kid(p, 'at'); just = (kid(kid(p, 'effects'), 'justify') or ['justify'])[1:]
                srot, frot = int(float(at[3])), int(float(pa[3]))
                if srot in (90, 270):           # KiCad turns field text with the symbol
                    frot = 0 if frot in (90, 270) else 90
                if srot in (90, 180):           # ... which also mirrors its justification
                    just = [{'left': 'right', 'right': 'left'}.get(j, j) for j in just]
                out.append(self._txt_rect(float(pa[1]), float(pa[2]), p[2], 1.27, frot, just))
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
                fx, fy, fr, just = fieldpos[p[1]]
                p[3] = ['at', f(fx), f(fy), fr]
                kid(p, 'effects')[:] = ['effects', ['font', ['size', '1.27', '1.27']]] + ([['justify'] + just] if just else [])
        return s

    def place_2pin(self, rec, cx, cy, rot, fields_side):
        """2-pin part centred at (cx, cy); fields to the 'right' of a vertical part or above/below a horizontal one"""
        b = self.body(rec['lib_id'], rec['unit'], cx, cy, rot)
        ref, val = rec['ref'], rec['value'] or self.lib.props(rec['lib_id']).get('Value', '')
        ang = 90 if rot in (90, 270) else 0          # stored angle that reads horizontally on the page
        px, py, _ = self.pinpos(rec['lib_id'], rec['unit'], 0, 0, rot, next(iter(rec['conns'])))
        if abs(py) > abs(px):       # vertical
            fx = b.x1 + 0.6
            j = ['right'] if rot in (90, 180) else ['left']
            fp = {'Reference': (fx, cy - 1.27, ang, j), 'Value': (fx, cy + 1.27, ang, j)}
        else:
            fp = {'Reference': (cx, b.y0 - 1.3, ang, []), 'Value': (cx, b.y1 + 1.3, ang, [])}
        self.emit_part(rec, cx, cy, rot, fp)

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
        b = self.body(rec['lib_id'], rec['unit'], 0, 0, 0)
        return max(abs(b.x0), abs(b.x1))

    # ------------------------------------------------------------------ net helpers
    def is_pwr(self, n):
        return n in self.power_nets

    def is_gnd(self, n):
        return n.startswith('GND')

    def endpoint(self, n, x, y, d):
        """terminate net n at point (x, y) whose free direction is d: power symbol, label or no-connect"""
        if n == 'NC':
            self.noconnect(x, y); return
        if self.is_pwr(n):
            if self.is_gnd(n):
                r = {(0, 1): 0, (0, -1): 180, (1, 0): 90, (-1, 0): 270}[d]
            else:
                r = {(0, -1): 0, (0, 1): 180, (-1, 0): 90, (1, 0): 270}[d]
            self.power(n, x, y, r)
        else:
            r = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[d]
            self.label(n, x, y, r, glob=n in self.global_nets)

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
        elif node['label']:
            cur += G
            self.label(n, x + s * cur, y, 0 if s > 0 else 180, glob=n in self.global_nets)
            ltap = cur
            cur += up(tw(n) + (2.6 if n in self.global_nets else 0) + 1.27)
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
        top, bot = self._bank_nets
        xs = []
        cx = x0 + up(max(tw(top), tw(bot)) / 2 + G)
        geo = []
        for ri, tp, bp in parts:
            rec = self.recs[ri]
            hw = self.halfw(rec)
            rot, L = self.two_pin_rot(rec, tp, (0, -1))
            geo.append((rec, rot, L, cx))
            cx += up(G + 2 * hw + 0.6 + self.fields_w(rec) + 1.27)
        maxL = max(g[2] for g in geo)
        ytop, ybot = y0, y0 + 2 * maxL
        for rec, rot, L, x in geo:
            self.place_2pin(rec, x, ytop + L, rot, 'right')
            if ytop + 2 * L < ybot - 1e-6:
                self.wire(x, ytop + 2 * L, x, ybot)
            xs.append(x)
        sx_ = x0
        self.wire(sx_, ytop, xs[-1], ytop) if len(xs) > 1 or True else None
        self.wire(sx_, ybot, xs[-1], ybot)
        for x in xs[:-1]:
            self.junction(x, ytop); self.junction(x, ybot)
        self.endpoint(top, sx_, ytop, (0, -1))
        self.endpoint(bot, sx_, ybot, (0, 1) if self.is_gnd(bot) or not self.is_pwr(bot) else (0, 1))

    # ------------------------------------------------------------------ main
    def is_sat(self, rec):
        if len(rec['conns']) != 2 or len(self.lib.pins(rec['lib_id'], rec['unit'])) != 2:
            return False
        p = rec['ref'].rstrip('0123456789')
        return p in SAT_PREFIX

    def write(self, path, sheet_uuid):
        self._live = True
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
            # anchor symbol and its ordinary pins
            conns = {p: (None if p in node_pins else n) for p, n in a['conns'].items()}
            before = len(self.items)
            Sheet.part(self, a['lib_id'], a['ref'], a['x'], a['y'], conns, a['value'], a['fields'], a['dnp'],
                       2.54, a['unit'], a['bus'], a['side_labels'])
            base = self.items[before:]
            sym = base[0]
            b = self.body(a['lib_id'], a['unit'], a['x'], a['y'], 0)
            # name above, value below; pushed left of any top or bottom pin so it clears that pin's rail symbol
            for p in kids(sym, 'property'):
                if p[1] not in ('Reference', 'Value'):
                    continue
                above = p[1] == 'Reference'
                near_pins = [q[0] for q in pins.values() if q[2] == (270 if above else 90)]
                if near_pins:
                    fx, fy, j = a['x'] + min(near_pins) - 3.2, (b.y0 + 1.0 if above else b.y1 - 1.0), 'right'
                else:
                    fx, fy, j = b.x0, snap(b.y0 - 3.81 if above else b.y1 + 3.81), 'left'
                p[3] = ['at', f(fx), f(fy), 0]
                kid(p, 'effects')[:] = ['effects', ['font', ['size', '1.27', '1.27']], ['justify', j]]
            # stubs for tree pins; runs of adjacent same-net pins on a side are joined
            stub_items = {}
            starts = []
            for p, node in trees:
                g = groups[p]
                ends = []
                for q in g:
                    wx, wy, d = self.pinpos(a['lib_id'], a['unit'], a['x'], a['y'], 0, q)
                    k0 = len(self.items)
                    self.wire(wx, wy, wx + d[0] * G, wy)
                    stub_items[q] = self.items[k0:]
                    ends.append((wx + d[0] * G, wy, d))
                ends.sort(key=lambda e: e[1])
                k0 = len(self.items)
                for e1, e2 in zip(ends, ends[1:]):
                    self.wire(e1[0], e1[1], e2[0], e2[1])
                stub_items[p] = stub_items[p] + self.items[k0:]
                for q in g[1:]:
                    stub_items[p] += stub_items[q]
                wx, wy, d = self.pinpos(a['lib_id'], a['unit'], a['x'], a['y'], 0, p)
                starts.append((p, node, wx + d[0] * G, wy, d[0]))
            obstacles = []
            owner = {}
            for it in self.items[before:]:
                rs = self.rects(it)
                obstacles += rs
                for q, its in stub_items.items():
                    if any(it is j for j in its):
                        for r_ in rs:
                            owner[id(r_)] = q
            for side in (1, -1):        # dense pin rows: single-resistor clusters drawn in line
                ss = [t for t in starts if t[4] == side]
                if len(ss) >= 4:
                    for t in ss:
                        if len(t[1]['shunts']) == 1 and not t[1]['series']:
                            t[1]['compact'] = True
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
            px, py = mean_pos([ri for ri, _, _ in parts])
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
                for chunk in [parts[i:i + 8] for i in range(0, len(parts), 8)]:
                    self._bank_nets = (top, bot)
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
        for blk in anchor_blocks:
            subs = blk.get('subs', [])
            if not subs:
                continue
            rr = union(r for it in blk['items'] for r in self.rects(it)) if blk['items'] else R(0, 0, 0, 0)
            wmax = max(rr.x1 - rr.x0, 150.0)
            x, y, rowh = rr.x0, rr.y1 + 7.62, 0.0
            for its in sorted(subs, key=lambda i_: -len(i_)):
                br = union(r for it in its for r in self.rects(it))
                w, h = br.x1 - br.x0, br.y1 - br.y0
                if x > rr.x0 and x + w > rr.x0 + wmax:
                    x, y, rowh = rr.x0, y + rowh + 5.08, 0.0
                blk['items'] += shift(its, snap(x - br.x0), snap(y - br.y0))
                x += w + 7.62
                rowh = max(rowh, h)

        # power flags block
        if self.flag_nets:
            def flags():
                for k, net in enumerate(self.flag_nets):
                    fx = k * 15.24
                    if self.is_gnd(net):
                        self.flag(fx, 0, 0); self.wire(fx, 0, fx, 5.08); self.power(net, fx, 5.08, 0)
                        continue
                    if self.is_pwr(net):
                        self.power(net, fx, 0, 0)
                    else:
                        self.label(net, fx, 0, 90)
                    self.wire(fx, 0, fx, 5.08); self.flag(fx, 5.08, 180)
            anchor_blocks.append({'items': self.capture(flags), 'pos': (1e4, 1e4), 'anchor': None, 'notes': [],
                                  'title': 'POWER FLAGS (ERC)'})

        # ---- 4. notes travel with the nearest block; first big note is the sheet title
        title = None
        for s_, x, y, size in self.notes:
            if title is None and size >= 2.5:
                title = (s_, size); continue
            blk = min(anchor_blocks, key=lambda b_: math.hypot(b_['pos'][0] - x, (b_['pos'][1] - y) * 1.5) +
                      (0 if b_['pos'][1] >= y - 5 else 40))
            blk['notes'].append((y, x, s_, size))
        for blk in anchor_blocks:
            if blk.get('title'):
                blk['notes'].append((0, 0, blk['title'], 2.0))
            if not blk['notes']:
                continue
            rr = union(r for it in blk['items'] for r in self.rects(it))
            lines = sorted(blk['notes'])
            yy = rr.y0 - 3.0
            for _, _, s_, size in reversed(lines):
                its = self.capture(Sheet.text, self, s_, rr.x0, yy, size)
                blk['items'] += its
                yy -= size * 1.6 + 0.6

        # ---- 5. shelf-pack blocks on the page in reading order
        for blk in anchor_blocks:
            blk['r'] = union(r for it in blk['items'] for r in self.rects(it))
        order = sorted(anchor_blocks, key=lambda b_: (round(b_['pos'][1] / 60), b_['pos'][0]))
        GAP = 10.16
        for name, W, H in PAPERS[1:]:
            tb = R(W - 120, H - 45, W, H)
            ok, placed, boxes = True, [], []
            for blk in order:
                w, h = blk['r'].x1 - blk['r'].x0, blk['r'].y1 - blk['r'].y0
                xs = sorted({15.0} | {b_.x1 + GAP for b_ in boxes})
                ys = sorted({32.0} | {b_.y1 + GAP for b_ in boxes})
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
        self.paper = name
        out = []
        for blk, x, y in placed:
            out += shift(blk['items'], snap(x - blk['r'].x0), snap(y - blk['r'].y0))
        self.items = out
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
