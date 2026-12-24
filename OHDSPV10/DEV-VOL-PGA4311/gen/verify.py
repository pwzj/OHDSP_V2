"""Compare a KiCad netlist with the connections the sheet scripts intended.

  python gen/verify.py <netlist.net> <expected.json> [...]

expected.json files are written to gen/expected/ by each sheet script. Reports, per file:
  split  - pins meant to share a net that ended up on different nets (missing wire / label typo)
  merged - different intended nets that ended up as one (short)
Exit code 1 if anything is split or merged.
"""
import os, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sx import loads, walk, kid, kids

t = loads(open(sys.argv[1], encoding='utf8').read())[0]
actual = {}
for n in walk(t, 'net'):
    full = kid(n, 'name')[1]
    for nd in kids(n, 'node'):
        actual[f"{kid(nd, 'ref')[1]}.{kid(nd, 'pin')[1]}"] = full
bad = False
for path in sys.argv[2:]:
    exp = json.load(open(path, encoding='utf8'))
    grp = collections.defaultdict(set)
    for k, v in exp.items():
        if v != 'NC':
            grp[v].add(actual.get(k))
    split = {k: sorted(map(str, v)) for k, v in grp.items() if len(v) != 1}
    owner = collections.defaultdict(set)
    for k, v in grp.items():
        for a in v:
            owner[a].add(k)
    merged = {a: sorted(v) for a, v in owner.items() if len(v) > 1}
    bad |= bool(split or merged)
    print(f'{os.path.basename(path)}: {len(grp)} nets, split {split or "none"}, merged {merged or "none"}')
sys.exit(1 if bad else 0)
