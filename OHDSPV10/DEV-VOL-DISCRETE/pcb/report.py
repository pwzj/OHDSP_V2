"""Track lengths, vias and narrowest supply copper of a routed board: python report.py board.kicad_pcb   (KiCad's Python)"""
import sys, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); L, V, W = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter)
for t in b.GetTracks():
    n = t.GetNetname().split('/')[-1]
    if t.GetClass() == 'PCB_VIA': V[n] += 1
    else: L[n] += t.GetLength() / 1e6; W[n][round(t.GetWidth() / 1e6, 2)] += t.GetLength() / 1e6
for c in '12':
    for a in 'PN': print(f'channel {c}{a}: ' + ', '.join(f'{k}{c}{a} {L[k + c + a]:.0f} mm/{V[k + c + a]} vias' for k in ('IN', 'VIN', 'BUF', 'VGF', 'MID', 'VGC', 'AO', 'RLY', 'OUT')))
print('audio total %.0f mm' % sum(l for n, l in L.items() if n[-2:-1] in '12' and n[:-2] in ('IN', 'VIN', 'BUF', 'VGF', 'MID', 'VGC', 'AO', 'RLY', 'OUT')))
for n in ('P9_IN', 'P9_D', '+9VA', 'N9_IN', 'N9_D', '-9VA', '+5VA', '-5VA', '+5VD', '+3V3', 'COIL_N', 'RLY_MID'): print(n, 'width: mm of track', {w: round(l, 1) for w, l in sorted(W[n].items())})
