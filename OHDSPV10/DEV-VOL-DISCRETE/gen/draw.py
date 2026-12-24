"""draw.py - hand-placed sheets in the V1 style.

neat.py places parts by itself. A Drawing is placed by the sheet script instead, so that supplies read as ladders and
signals run left to right in wired rows, as on the V1 boards. All positions are whole grid steps of 1.27 mm (A3 is
330 x 233 steps, A4 is 234 x 165). The script still states the net of every pin: verify.py compares that with what
the wires really connect, and lint.py finds overlapping text.
"""
import board
from schgen import Sheet, Q, kids, kid, walk, f
from neat import NeatSheet, MIRROR_X, MIRROR_Y, tw, srot_of

U = 1.27
WAY = {'u': (0, -1), 'd': (0, 1), 'l': (-1, 0), 'r': (1, 0)}
MIR = {'my': MIRROR_Y, 'mx': MIRROR_X}


class Drawing(NeatSheet):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._live, self.where = True, {}

    # ---- parts
    def part2(self, lib_id, ref, x, y, conns, way='u', side=None, value=None, fields=None, dnp=False):
        """2-pin part centred at (x, y); way = direction of its first pin: u, d, l or r"""
        rec = self._rec(lib_id, ref, conns, value, fields, dnp)
        rot, _ = self.two_pin_rot(rec, next(iter(rec['conns'])), WAY[way])
        self._row_s = 1
        side = side or ('tight' if way in 'ud' and self.val_inside(rec) else 'right' if way in 'ud' else 'below')
        n = len(self.items)
        self.place_2pin(rec, x * U, y * U, rot, side)
        if ref[0] == 'C':               # V1 prints capacitor values small
            v = next(p for p in kids(self.items[n], 'property') if p[1] == 'Value')
            kid(kid(v, 'effects'), 'font')[1] = ['size', '1', '1']
            if way in 'lr':             # reference before the body and value after it, both above the wire
                for name, sg, w in (('Reference', -1, tw(ref)), ('Value', 1, tw(value, 1))):
                    p = next(q for q in kids(self.items[n], 'property') if q[1] == name)
                    kid(p, 'at')[1:3] = [f(x * U + sg * (1.6 + w / 2)), f(y * U - 1.2)]
        self._note(rec, x, y, rot)

    def ic(self, lib_id, ref, x, y, conns, text=None, rot=0, value=None, fields=None, unit=1, show_value=True):
        """any other part with its origin at (x, y). rot: 0-270, 'my' (left-right) or 'mx' (upside down).
        text: position of the reference, with the value 1.5 steps lower. Default: above the body.
        unit: for parts drawn in several pieces (switches, op-amps); hide the value on all but one."""
        rec = self._rec(lib_id, ref, conns, value, fields, False)
        rec['unit'] = unit
        r = MIR.get(rot, rot)
        b = self.body(lib_id, unit, x * U, y * U, r, pins=False)
        tx, ty = (text[0] * U, text[1] * U) if text else (b.x0, b.y0 - 3.3)
        n = len(self.items)
        self.symbol(lib_id, ref, x * U, y * U, value=value, fields=fields, rot=0 if r >= 360 else r, unit=unit, show_value=show_value)
        s = self.items[n]
        if r >= 360:
            s.insert(3, ['mirror', rot[1]])
        for p in kids(s, 'property'):
            if p[1] in ('Reference', 'Value'):
                p[3] = ['at', f(tx), f(ty + (1.9 if p[1] == 'Value' else 0)), 0]
                j = 'right' if r in (180, MIRROR_Y) else 'left'         # KiCad turns the alignment with the symbol
                kid(p, 'effects')[:] = ['effects', ['font', ['size', '1.27', '1.27']], ['justify', j]]
        self._note(rec, x, y, r)

    def _rec(self, lib_id, ref, conns, value, fields, dnp):
        conns = {str(k): v for k, v in conns.items()}
        for k, v in conns.items():
            self.expected[(ref, k)] = v
        return dict(lib_id=lib_id, ref=ref, conns=conns, value=value, fields=fields, dnp=dnp, unit=1)

    def _note(self, rec, x, y, rot):
        for p, n in rec['conns'].items():
            px, py, _ = self.pinpos(rec['lib_id'], rec['unit'], x * U, y * U, rot, p)
            self.where[rec['ref'], p] = (round(px / U, 3), round(py / U, 3))
            if n == 'NC':
                self.noconnect(px, py)

    def at(self, ref, pin):
        return self.where[ref, str(pin)]

    # ---- wires, labels and supplies
    def w(self, *pts):
        """wire through points. A point is (x, y) or 'R201.1'; None in a point keeps the value of the one before"""
        prev = None
        for p in pts:
            if isinstance(p, str):
                p = self.at(*p.split('.'))
            p = tuple(prev[i] if v is None else v for i, v in enumerate(p))
            if prev and p != prev:
                if p[0] != prev[0] and p[1] != prev[1]:
                    raise ValueError(f'wire is not straight: {prev} to {p}')
                self.wire(prev[0] * U, prev[1] * U, p[0] * U, p[1] * U)
            prev = p

    def up(self, net, x, y):
        self.power(net, x * U, y * U, 0)

    def down(self, net, x, y):
        self.power(net, x * U, y * U, 0 if self.is_gnd(net) else 180)

    def gnd(self, x, y):
        self.down('GND', x, y)

    def pflag(self, x, y):
        self.flag(x * U, y * U)

    def name(self, net, x, y, way='r'):
        """net name lying on its wire, reading from x to the right ('r') or ending at x ('l')"""
        self.label(net, x * U, y * U, 0 if way == 'r' else 180)

    def port(self, net, x, y, way='r'):
        """name of a net shared with other sheets; way = side the flag is on"""
        self.label(net, x * U, y * U, 0 if way == 'r' else 180, glob=True)

    def say(self, s, x, y, size=1.5):
        Sheet.text(self, s, x * U, y * U, size)
        font = kid(kid(self.items[-1], 'effects'), 'font')
        font[:] = [c for c in font if not (isinstance(c, list) and c[0] in ('bold', 'thickness'))]       # V1 notes are not bold

    def vert(self, ref, x, top, bot):
        """join a vertical 2-pin part at x to a line above it and a line below it"""
        ys = sorted(self.at(ref, p)[1] for (r, p) in list(self.where) if r == ref)
        self.w((x, top), (x, ys[0])); self.w((x, ys[1]), (x, bot))

    # ---- output
    def _split(self):
        """cut wires wherever another wire or a pin ends on them, so that every joint gets its dot"""
        ends = set()
        key = lambda x, y: (round(float(x) / U, 2), round(float(y) / U, 2))
        for it in self.items:
            if it[0] == 'wire':
                ends |= {key(p[1], p[2]) for p in kids(kid(it, 'pts'), 'xy')}
            elif it[0] == 'symbol':
                a = kid(it, 'at'); l = kid(it, 'lib_id')[1]; u = int(kid(it, 'unit')[1])
                ends |= {key(*self.pinpos(l, u, float(a[1]), float(a[2]), srot_of(it), n)[:2]) for n in self.lib.pins(l, u)}
        old, self.items = self.items, []
        done = set()
        for it in old:
            if it[0] != 'wire':
                self.items.append(it); continue
            (x1, y1), (x2, y2) = sorted(key(p[1], p[2]) for p in kids(kid(it, 'pts'), 'xy'))
            on = sorted({(x1, y1), (x2, y2)} | {(x, y) for x, y in ends if x1 <= x <= x2 and y1 <= y <= y2 and (x1 == x2 or y1 == y2)})
            for a, b in zip(on, on[1:]):
                if (a, b) not in done:
                    done.add((a, b)); self.wire(a[0] * U, a[1] * U, b[0] * U, b[1] * U)

    def write(self, path, sheet_uuid):
        import os
        self._split()
        for x, y in self.dots(self.items):
            self.junction(x, y)
        name = os.path.splitext(os.path.basename(path))[0]
        n = 1000 * ([s for s, _ in board.SHEETS].index(name) + 2)
        for it in self.items:
            if it[0] == 'symbol':
                rp = next(p for p in kids(it, 'property') if p[1] == 'Reference')
                if rp[2][:4] in ('#PWR', '#FLG'):
                    n += 1
                    rp[2] = Q(f'{rp[2][:4]}{n}')
                    next(walk(it, 'reference'))[1] = rp[2]
        Sheet.write(self, path, sheet_uuid)
