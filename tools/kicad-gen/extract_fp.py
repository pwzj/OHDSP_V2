import sys, os, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sx import *
pcb, outdir = sys.argv[1], sys.argv[2]
want = dict(a.split('=') for a in sys.argv[3:])   # REF=NewName
tree = loads(open(pcb, encoding='utf8').read())[0]
for fp in kids(tree, 'footprint'):
    ref = next((p[2] for p in kids(fp, 'property') if p[1] == 'Reference'), None)
    if ref not in want: continue
    name = want[ref]
    at = kid(fp, 'at'); rot = float(at[3]) if len(at) > 3 else 0.0
    layer = kid(fp, 'layer')[1]
    new = ['footprint', Q(name)]
    for c in fp[2:]:
        if not isinstance(c, list): continue
        t = c[0]
        if t in ('at', 'path', 'sheetname', 'sheetfile', 'uuid', 'locked', 'tstamp'): continue
        if t == 'property':
            if c[1] == 'Reference': c[2] = Q('REF**')
            elif c[1] == 'Value': c[2] = Q(name)
            elif c[1] not in ('Footprint', 'Datasheet', 'Description'): continue
            if c[1] == 'Footprint': continue
            pa = kid(c, 'at')
            if pa and len(pa) > 3:
                r = (float(pa[3]) - rot) % 360; pa[:] = pa[:3] + ([f'{r:g}'] if r else [])
        if t == 'pad':
            c[:] = [x for x in c if not (isinstance(x, list) and x[0] in ('net', 'uuid', 'pinfunction', 'pintype'))]
            pa = kid(c, 'at')
            if len(pa) > 3:
                r = (float(pa[3]) - rot) % 360; pa[:] = pa[:3] + ([f'{r:g}'] if r else [])
        if t.startswith('fp_'):
            c[:] = [x for x in c if not (isinstance(x, list) and x[0] == 'uuid')]
        new.append(c)
    new.insert(2, ['layer', Q(layer)])
    new.insert(2, ['generator_version', Q('10.0')])
    new.insert(2, ['generator', Q('pcbnew')])
    new.insert(2, ['version', '20260206'])
    new.insert(6, ['descr', Q(f'Extracted from ST MB1936 (STM32MP257F-EV1) PCB, {ref}')])
    if layer != 'F.Cu': print('WARNING', ref, 'is on', layer, '- needs flipping')
    open(os.path.join(outdir, name + '.kicad_mod'), 'w', encoding='utf8').write(dumps(new) + '\n')
    print('wrote', name, 'rot', rot, 'pads', len(kids(fp, 'pad')))
