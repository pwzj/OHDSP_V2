"""Compare two exported netlists: parts, values, footprints, fields, UUIDs, net names and connections.
usage: python compare.py old.net new.net      (exit code 1 if anything differs; nothing is written)"""
import sys
from sx import loads, walk, kid, kids


def read(p):
    t = loads(open(p, encoding='utf8').read())[0]
    comp = {}
    for c in walk(t, 'comp'):
        fl = {str(f[1][1]): ''.join(map(str, f[2:])) for f in walk(c, 'field') if isinstance(f[1], list)}
        comp[str(kid(c, 'ref')[1])] = (str(kid(c, 'value')[1]), str((kid(c, 'footprint') or ['', ''])[1]), tuple(sorted(fl.items())),
                                       str(kid(kid(c, 'sheetpath'), 'names')[1]), str(kid(kid(c, 'sheetpath'), 'tstamps')[1]), str(kid(c, 'tstamps')[1]))
    nets = {str(kid(n, 'name')[1]): frozenset((str(kid(q, 'ref')[1]), str(kid(q, 'pin')[1])) for q in kids(n, 'node'))
            for n in walk(t, 'net') if kid(n, 'name')}
    return comp, nets


(c1, n1), (c2, n2) = read(sys.argv[1]), read(sys.argv[2])
bad = 0
for what, a, b in (('part', c1, c2), ('net', n1, n2)):
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k):
            bad += 1; print(what, k, '\n   old', a.get(k), '\n   new', b.get(k))
print(f'{len(c2)} parts, {len(n2)} nets, {bad} differences')
sys.exit(bool(bad))
