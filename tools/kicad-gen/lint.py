"""Legibility check (safe, read-only): text over text / wires / bodies, sideways power symbols, labels struck
through by wires.   usage: python lint.py [-v] <sheet.kicad_sch> ..."""
import os, re, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sx import *
from schgen import Lib
from neat import NeatSheet, R, tw


class FileLib(Lib):
    def __init__(self, tree):
        self.syms = {s[1]: s for s in kids(kid(tree, 'lib_symbols'), 'symbol')}

    def get(self, lib_id):
        return self.syms[lib_id]


def pin_name_clashes(sym):
    """pin names that run into each other inside a symbol (fix these in the library), per unit"""
    pn = kid(sym, 'pin_names')
    off = float(kid(pn, 'offset')[1]) if pn and kid(pn, 'offset') else 0.508
    if off == 0 or pn and ('hide' in pn or kid(pn, 'hide')):
        return []
    out = []
    for unit in sorted({int(s[1].rsplit('_', 2)[-2]) for s in kids(sym, 'symbol')}):
        bx = []
        for s in kids(sym, 'symbol'):
            for p in kids(s, 'pin') if int(s[1].rsplit('_', 2)[-2]) in (0, unit) else ():
                nm = kid(p, 'name'); n = re.sub(r'~\{(.*?)\}', r'\1', nm[1])
                if not n or kid(p, 'hide'):
                    continue
                sz = float(kid(kid(kid(nm, 'effects'), 'font'), 'size')[1]); at = kid(p, 'at')
                t = math.radians(float(at[3])); c, q = round(math.cos(t)), round(math.sin(t))
                d = float(kid(p, 'length')[1]) + off; w = tw(n, sz); h = sz / 2
                x, y = float(at[1]) + c * d, float(at[2]) + q * d
                r = R(min(x, x + c * w) - h * abs(q), min(y, y + q * w) - h * abs(c),
                      max(x, x + c * w) + h * abs(q), max(y, y + q * w) + h * abs(c))
                if not any(n == n2 and (r.x0, r.y0) == (r2.x0, r2.y0) for n2, r2 in bx):      # stacked pins
                    bx.append((n, r))
        out += [(unit, a, b) for i, (a, ra) in enumerate(bx) for b, rb in bx[:i] if ra.hit(rb, -0.1)]
    return out


def check(path):
    t = loads(open(path, encoding='utf8').read())[0]
    ns = NeatSheet(FileLib(t), '', '', 'OHDSP_PWR_V10')
    texts, wires, bodies, sideways, cores = [], [], [], [], {}
    for it in t:
        if not isinstance(it, list):
            continue
        k = it[0]
        if k == 'wire':
            wires.append(ns.rects(it)[0])
        elif k in ('label', 'global_label', 'text'):
            r = ns.rects(it)[0]
            if k == 'label':        # the glyphs float 0.4 above the wire, so they reach higher than the layout box
                r = R(r.x0, r.y0 - 0.4, r.x1, r.y1) if r.x1 - r.x0 > r.y1 - r.y0 else R(r.x0 - 0.4, r.y0, r.x1, r.y1)
            texts.append((k, it[1][:40], r))
        elif k == 'symbol':
            ref = next(p[2] for p in kids(it, 'property') if p[1] == 'Reference')
            val = next(p[2] for p in kids(it, 'property') if p[1] == 'Value')
            rs = ns.rects(it)
            name = val if ref.startswith('#') else ref
            bodies.append((ref, name, rs[0]))
            at = kid(it, 'at')
            cores[name] = ns.body(kid(it, 'lib_id')[1], int(kid(it, 'unit')[1]), float(at[1]), float(at[2]),
                                  int(float(at[3])), pins=False)
            texts += [('field', f'{name}:{j}', r) for j, r in enumerate(rs[1:])]
            if not ref.startswith('#'):
                texts += [('number', f'{name}:pin number', r) for r in
                          ns.pin_nums(kid(it, 'lib_id')[1], int(kid(it, 'unit')[1]), float(at[1]), float(at[2]),
                                      int(float(at[3])))]
            if ref.startswith('#PWR') and int(float(kid(it, 'at')[3])) % 180:
                sideways.append(name)
    out = [('sideways power', n, '') for n in sideways]
    for s in kids(kid(t, 'lib_symbols'), 'symbol'):
        out += [('pin names in symbol', s[1], f'unit {u}: {a} / {b}') for u, a, b in pin_name_clashes(s)]
    for i, (k, n, r) in enumerate(texts):
        for k2, n2, r2 in texts[i + 1:]:
            if k == k2 == 'number':      # stacked / fine-pitch pins: the symbol's own business
                continue
            tol = -0.4 if k == k2 == 'global_label' else 0 if {k, k2} == {'label', 'field'} else -0.25
            if r.hit(r2, tol):
                out.append(('text/text', n, n2))
        for w in wires:
            # a local label is meant to sit on its wire: only count wires through the glyphs
            q = R(r.x0, r.y0, r.x1, r.y1 - 0.45) if k == 'label' and r.x1 - r.x0 > r.y1 - r.y0 else \
                R(r.x0, r.y0, r.x1 - 0.45, r.y1) if k == 'label' else r
            if q.hit(w, -0.25 if k != 'global_label' else -0.3):
                out.append(('text/wire', n, k))
                break
        if k == 'number':
            continue
        for ref, bn, b in bodies:
            if k == 'field' and n.split(':')[0] == bn:
                # own body without its pin leads; a resistor's value belongs inside
                core = cores[bn]
                if ref[0] not in 'R#' and r.hit(core, -0.4) and core.x1 - core.x0 < 12:
                    out.append(('text/body', n, bn))
                continue
            if r.hit(cores[bn] if bn[0] == 'R' else b, -0.25 if k == 'label' else -0.12):
                out.append(('text/body', n, bn))
    for i, (r1, n1, b1) in enumerate(bodies):
        for r2, n2, b2 in bodies[i + 1:]:
            if b1.hit(b2, -0.3):
                out.append(('body/body', n1, n2))
        for w in wires:        # wire running through a part (shrink the box past the pins)
            sm = R(b1.x0 + 2.6, b1.y0 + .4, b1.x1 - 2.6, b1.y1 - .4) if b1.x1 - b1.x0 > 6 else None
            if sm and sm.hit(w, -0.1) and not r1.startswith('#') and b1.y1 - b1.y0 > 6:
                out.append(('wire/body', n1, '')); break
    return out


if __name__ == '__main__':
    v = '-v' in sys.argv; tot = 0
    for p in [a for a in sys.argv[1:] if a != '-v']:
        o = check(p); tot += len(o)
        c = {}
        for k, *_ in o: c[k] = c.get(k, 0) + 1
        print(f'{os.path.basename(p):34}{len(o):5}', c or 'clean')
        if v:
            for x in o: print('    ', *x)
    print('total', tot)
