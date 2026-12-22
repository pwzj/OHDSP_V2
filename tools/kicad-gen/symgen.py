"""Generate KiCad 10 schematic symbols (IC boxes) as s-expression lists."""
import copy, math
from sx import Q

G = 2.54

def _font(sz=1.27):
    return ['effects', ['font', ['size', sz, sz]]]

def prop(name, val, x=0, y=0, rot=0, hide=False, justify=None):
    p = ['property', Q(name), Q(val), ['at', fmt(x), fmt(y), rot]]
    p += [['show_name', 'no'], ['do_not_autoplace', 'no']]
    if hide:
        p.append(['hide', 'yes'])
    eff = _font()
    if justify:
        eff.append(['justify', justify])
    p.append(eff)
    return p

def fmt(v):
    s = f'{v:.4f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s

def pin(num, name, typ, x, y, rot, length=G, hidden=False):
    p = ['pin', typ, 'line', ['at', fmt(x), fmt(y), rot], ['length', fmt(length)]]
    if hidden:
        p.append(['hide', 'yes'])
    p += [['name', Q(name), _font()], ['number', Q(str(num)), _font()]]
    return p

def ic(name, left, right, bottom=(), top=(), ref='U', value=None, footprint='', datasheet='',
       description='', keywords='', fp_filters='', extra=None, width=None):
    """left/right/bottom/top: lists of (num, name, type) or None for a gap."""
    nl, nr = len(left), len(right)
    rows = max(nl, nr)
    longest_l = max([len(p[1]) for p in left if p] + [1])
    longest_r = max([len(p[1]) for p in right if p] + [1])
    if width is None:
        w = max(((longest_l + longest_r) * 1.27 * 0.75 + 4 * G), (len(bottom) + 1) * G, (len(top) + 1) * G)
        width = G * 2 * int((w / (2 * G)) + 1)
    x0, x1 = -width / 2, width / 2
    # rows of clearance above / below the side pins, so that upright top / bottom pin names miss the side names
    nw = lambda s: 0.508 + len(s) * 1.27 * 0.95
    first = lambda seq: G * round(-((len(seq) - 1) * G) / 2 / G)

    def clearance(seq, dist):
        pad = 0
        for i, p in enumerate(seq):
            x = first(seq) + i * G
            for side in (left, right):
                for r, q in enumerate(side):
                    if p and q and (x - 0.8 < x0 + nw(q[1]) if side is left else x + 0.8 > x1 - nw(q[1])):
                        pad = max(pad, math.ceil((nw(p[1]) + 1.0 - dist(r) * G) / G))
        return pad

    pad_t = clearance(top, lambda r: r + 1)
    rows += pad_t + clearance(bottom, lambda r: rows - r)
    left, right = [None] * pad_t + list(left), [None] * pad_t + list(right)
    h = (rows + 1) * G
    y0 = G * int((h / 2) / G + 1)
    y1 = y0 - (rows + 1) * G
    body = ['rectangle', ['start', fmt(x0), fmt(y0)], ['end', fmt(x1), fmt(y1)],
            ['stroke', ['width', '0.254'], ['type', 'default']], ['fill', ['type', 'background']]]
    pins = []
    for i, p in enumerate(left):
        if p:
            pins.append(pin(p[0], p[1], p[2], x0 - G, y0 - (i + 1) * G, 0))
    for i, p in enumerate(right):
        if p:
            pins.append(pin(p[0], p[1], p[2], x1 + G, y0 - (i + 1) * G, 180))
    for seq, ypos, rot in ((bottom, y1 - G, 90), (top, y0 + G, 270)):
        start = first(seq)
        for i, p in enumerate(seq):
            if p:
                pins.append(pin(p[0], p[1], p[2], start + i * G, ypos, rot))
    sym = ['symbol', Q(name),
           ['exclude_from_sim', 'no'], ['in_bom', 'yes'], ['on_board', 'yes'], ['in_pos_files', 'yes'],
           ['duplicate_pin_numbers_are_jumpers', 'no'],
           prop('Reference', ref, x0, y0 + 1.27, justify='left'),
           prop('Value', value or name, x0, y1 - 1.27 - (G if bottom else 0), justify='left'),
           prop('Footprint', footprint, 0, 0, hide=True),
           prop('Datasheet', datasheet, 0, 0, hide=True),
           prop('Description', description, 0, 0, hide=True)]
    if keywords:
        sym.append(prop('ki_keywords', keywords, 0, 0, hide=True))
    if fp_filters:
        sym.append(prop('ki_fp_filters', fp_filters, 0, 0, hide=True))
    for k, v in (extra or {}).items():
        sym.append(prop(k, v, 0, 0, hide=True))
    sym.append(['symbol', Q(f'{name}_0_1'), body])
    sym.append(['symbol', Q(f'{name}_1_1')] + pins)
    sym.append(['embedded_fonts', 'no'])
    return sym

def rename_power(template, newname, desc):
    s = copy.deepcopy(template)
    old = s[1]
    s[1] = Q(newname)
    for c in s:
        if isinstance(c, list) and c and c[0] == 'property' and c[1] == 'Value':
            c[2] = Q(newname)
        if isinstance(c, list) and c and c[0] == 'property' and c[1] == 'Description':
            c[2] = Q(desc)
        if isinstance(c, list) and c and c[0] == 'symbol':
            c[1] = Q(c[1].replace(old, newname, 1))
            for p in c:
                if isinstance(p, list) and p and p[0] == 'pin':
                    for q in p:
                        if isinstance(q, list) and q and q[0] == 'name':
                            q[1] = Q(newname)
    return s
