"""Tiny schematic writer: places library symbols and connects every pin with a
short wire stub ending in a power symbol, global label or local label."""
import os, sys, uuid, copy, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sx import *

def uid():
    return Q(str(uuid.uuid4()))

def f(v):
    s = f'{v:.4f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s

def snap(v):
    return round(v / 1.27) * 1.27

FONT = ['effects', ['font', ['size', '1.27', '1.27']]]

class Lib:
    def __init__(self, tables):
        self.files = tables          # nickname -> path
        self.cache = {}

    def get(self, lib_id):
        nick, name = lib_id.split(':', 1)
        if nick not in self.cache:
            t = loads(open(self.files[nick], encoding='utf8').read())[0]
            self.cache[nick] = {s[1]: s for s in kids(t, 'symbol')}
        sym = self.cache[nick][name]
        ext = kid(sym, 'extends')
        if ext:
            raise ValueError('extends not supported: ' + lib_id)
        return sym

    def embedded(self, lib_id):
        s = copy.deepcopy(self.get(lib_id))
        s[1] = Q(lib_id)
        return s

    def pins(self, lib_id, unit=1):
        sym = self.get(lib_id)
        res = {}
        for sub in kids(sym, 'symbol'):
            parts = sub[1].rsplit('_', 2)
            u = int(parts[-2])
            if u not in (0, unit):
                continue
            for p in kids(sub, 'pin'):
                at = kid(p, 'at')
                res[kid(p, 'number')[1]] = (float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0,
                                            kid(p, 'name')[1], p[1])
        return res

    def props(self, lib_id):
        return {p[1]: p[2] for p in kids(self.get(lib_id), 'property')}

# outward unit vector in schematic coords (y down) for a pin rotation
OUT = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}

class Sheet:
    def __init__(self, lib, project, path, power_lib, paper='A3'):
        self.lib, self.project, self.path, self.paper = lib, project, path, paper
        self.power_lib = power_lib
        self.items, self.used = [], {}
        self.pwr_n = 0
        self.expected = {}   # (ref, pin) -> net
        self.flagged = set()
        self.power_nets = set()
        self.global_nets = set()

    def _inst(self, ref, unit=1):
        return ['instances', ['project', Q(self.project), ['path', Q(self.path), ['reference', Q(ref)], ['unit', unit]]]]

    def _prop(self, k, v, x, y, hide=False, rot=0):
        p = ['property', Q(k), Q(v), ['at', f(x), f(y), rot], ['show_name', 'no'], ['do_not_autoplace', 'no']]
        if hide:
            p.append(['hide', 'yes'])
        p.append(['effects', ['font', ['size', '1.27', '1.27']], ['justify', 'left']])
        return p

    def symbol(self, lib_id, ref, x, y, value=None, fields=None, dnp=False, rot=0, unit=1, show_value=True):
        self.used[lib_id] = True
        x, y = snap(x), snap(y)
        lp = self.lib.props(lib_id)
        fields = dict(fields or {})
        fp = fields.pop('Footprint', lp.get('Footprint', ''))
        value = value or lp.get('Value', '')
        s = ['symbol', ['lib_id', Q(lib_id)], ['at', f(x), f(y), rot], ['unit', unit], ['body_style', 1],
             ['exclude_from_sim', 'no'], ['in_bom', 'no' if ref.startswith('#') else 'yes'],
             ['on_board', 'no' if ref.startswith('#') else 'yes'], ['in_pos_files', 'no' if ref.startswith('#') else 'yes'],
             ['dnp', 'yes' if dnp else 'no'], ['uuid', uid()]]
        hide_ref = ref.startswith('#')
        s.append(self._prop('Reference', ref, x + 2.54, y - 2.54, hide=hide_ref))
        s.append(self._prop('Value', value, x + 2.54, y + (0 if ref.startswith('#') else 0), hide=not show_value))
        s.append(self._prop('Footprint', fp, x, y, hide=True))
        s.append(self._prop('Datasheet', fields.pop('Datasheet', lp.get('Datasheet', '')), x, y, hide=True))
        s.append(self._prop('Description', fields.pop('Description', lp.get('Description', '')), x, y, hide=True))
        for k, v in fields.items():
            s.append(self._prop(k, v, x, y, hide=True))
        for num in self.lib.pins(lib_id, unit):
            s.append(['pin', Q(num), ['uuid', uid()]])
        s.append(self._inst(ref, unit))
        self.items.append(s)
        return x, y

    def wire(self, x1, y1, x2, y2):
        x1, y1, x2, y2 = snap(x1), snap(y1), snap(x2), snap(y2)
        self.items.append(['wire', ['pts', ['xy', f(x1), f(y1)], ['xy', f(x2), f(y2)]],
                           ['stroke', ['width', '0'], ['type', 'default']], ['uuid', uid()]])

    def power(self, net, x, y, rot):
        self.pwr_n += 1
        self.symbol(f'{self.power_lib}:{net}', f'#PWR{self.pwr_n:03d}', x, y, value=net, rot=rot)

    def flag(self, x, y, rot=0):
        self.pwr_n += 1
        self.symbol(f'{self.power_lib}:PWR_FLAG', f'#FLG{self.pwr_n:03d}', x, y, value='PWR_FLAG', rot=rot)

    def label(self, net, x, y, rot, glob=False):
        x, y = snap(x), snap(y)
        if glob:
            just = {0: 'left', 180: 'right', 90: 'left', 270: 'right'}[rot]
            self.items.append(['global_label', Q(net), ['shape', 'bidirectional'], ['at', f(x), f(y), rot],
                               ['fields_autoplaced', 'yes'],
                               ['effects', ['font', ['size', '1.27', '1.27']], ['justify', just]], ['uuid', uid()],
                               ['property', Q('Intersheetrefs'), Q('${INTERSHEET_REFS}'), ['at', f(x), f(y), 0],
                                ['show_name', 'no'], ['do_not_autoplace', 'no'], ['hide', 'yes'],
                                ['effects', ['font', ['size', '1.27', '1.27']], ['justify', 'left']]]])
        else:
            just = {0: ['left', 'bottom'], 180: ['right', 'bottom'], 90: ['left', 'bottom'], 270: ['right', 'bottom']}[rot]
            self.items.append(['label', Q(net), ['at', f(x), f(y), rot],
                               ['effects', ['font', ['size', '1.27', '1.27']], ['justify'] + just], ['uuid', uid()]])

    def noconnect(self, x, y):
        x, y = snap(x), snap(y)
        self.items.append(['no_connect', ['at', f(x), f(y)], ['uuid', uid()]])

    def text(self, s, x, y, size=2.0):
        self.items.append(['text', Q(s), ['exclude_from_sim', 'no'], ['at', f(x), f(y), 0],
                           ['effects', ['font', ['size', f(size), f(size)], ['thickness', '0.3'], ['bold', 'yes']],
                            ['justify', 'left', 'bottom']], ['uuid', uid()]])

    def part(self, lib_id, ref, x, y, conns, value=None, fields=None, dnp=False, stub=2.54, unit=1,
             bus=False, side_labels=False):
        """Place a part and connect pins. conns: pin -> net; net 'NC' = no-connect.
        Net classes: power symbols if net in self.power_nets, global label if in global_nets, else local label."""
        x, y = self.symbol(lib_id, ref, x, y, value=value, fields=fields, dnp=dnp, unit=unit)
        pins = self.lib.pins(lib_id, unit)
        # group adjacent pins on the same side sharing a power net -> one bus + one symbol
        # Only unbroken runs are bussed: a pin of another net between two pins ends the run,
        # otherwise the bus wire would pass over (and short to) that pin's stub.
        groups = []
        if bus:
            cn = {str(k): v for k, v in conns.items()}
            for prot in {v[2] for v in pins.values()}:
                side = sorted((k for k, v in pins.items() if v[2] == prot),
                              key=lambda k: (pins[k][0], -pins[k][1]))
                run, rnet = [], None
                for k in side + [None]:
                    net = cn.get(k) if k else None
                    if k and net in self.power_nets and net == rnet:
                        run.append(k); continue
                    if len(run) > 1:
                        groups.append((prot, rnet, [(pins[n][0], pins[n][1], n) for n in run]))
                    run, rnet = ([k], net) if k and net in self.power_nets else ([], None)
        bussed = set()
        for prot, net, pts in groups:
            if len(pts) < 2:
                continue
            dx, dy = OUT[prot]
            ends = []
            for px, py, num in pts:
                ex, ey = x + px, y - py
                self.wire(ex, ey, ex + dx * stub, ey + dy * stub)
                ends.append((ex + dx * stub, ey + dy * stub))
                bussed.add(num)
                self.expected[(ref, num)] = net
            ends.sort()
            for a, b in zip(ends, ends[1:]):
                self.wire(a[0], a[1], b[0], b[1])
            gnd = net.startswith('GND')
            if dy:   # bottom/top row: symbol hangs off the middle point
                mx, my = ends[len(ends) // 2]
                self.wire(mx, my, mx, my + dy * 2.54)
                self.power(net, mx, my + dy * 2.54, 0 if (gnd and dy > 0) or (not gnd and dy < 0) else 180)
            elif side_labels:   # left/right column on an IC: one global label off the middle of the bus
                mx, my = ends[(len(ends) - 1) // 2]
                self.wire(mx, my, mx + dx * 2.54, my)
                self.label(net, mx + dx * 2.54, my, 0 if dx > 0 else 180, glob=True)
            else:    # left/right column: symbol on top end (rail) or bottom end (GND)
                ex_, ey_ = ends[-1] if gnd else ends[0]
                self.power(net, ex_, ey_, 0)
        for num, net in conns.items():
            if str(num) in bussed:
                continue
            px, py, prot, pname, ptype = pins[str(num)]
            ex, ey = x + px, y - py
            if net is None:
                continue
            self.expected[(ref, str(num))] = net
            if net == 'NC':
                self.noconnect(ex, ey)
                continue
            dx, dy = OUT[prot]
            sx_, sy_ = ex + dx * stub, ey + dy * stub
            self.wire(ex, ey, sx_, sy_)
            if net in self.power_nets and dx and side_labels:
                # horizontal pin on an IC: a global label reads better than a sideways power symbol
                self.label(net, sx_, sy_, 0 if dx > 0 else 180, glob=True)
            elif net in self.power_nets:
                gnd = net.startswith('GND')
                if gnd:
                    r = {(0, 1): 0, (0, -1): 180, (1, 0): 90, (-1, 0): 270}[(dx, dy)]
                else:
                    r = {(0, -1): 0, (0, 1): 180, (-1, 0): 90, (1, 0): 270}[(dx, dy)]
                self.power(net, sx_, sy_, r)
            else:
                r = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
                self.label(net, sx_, sy_, r, glob=net in self.global_nets)
        return x, y

    def write(self, path, sheet_uuid):
        libsyms = ['lib_symbols'] + [self.lib.embedded(l) for l in sorted(self.used)]
        doc = ['kicad_sch', ['version', '20260306'], ['generator', Q('eeschema')], ['generator_version', Q('10.0')],
               ['uuid', Q(sheet_uuid)], ['paper', Q(self.paper)], libsyms] + self.items + [['embedded_fonts', 'no']]
        open(path, 'w', encoding='utf8').write(dumps(doc) + '\n')
