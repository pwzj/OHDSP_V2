"""Audio check of a routed board: python audio.py board.kicad_pcb   (KiCad's Python). Read-only.
Length and vias of both legs side by side, and every place where a switching or clock track runs within 0.6 mm of an audio
track on the same layer, or crosses a summing node (VGF, VGC) on the other outer layer."""
import sys, math, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); MM = 1e6; OX = OY = 50
AUD = ('IN', 'VIN', 'BUF', 'VGF', 'MID', 'VGC', 'AO', 'OUT')
def kind(n):
    s = n.split('/')[-1]
    if any(s == a + c + l for a in AUD for c in '12' for l in 'PN'): return 'audio'
    if s in [f'{x}{i}' for x in 'AB' for i in range(1, 7)] or s.startswith(('QS', 'OEN')): return 'control'       # still, except at a volume change
    if s.startswith(('VOL_', 'LATCH_', 'M_', 'FRAM', 'HOST', 'X_', 'DBG', 'ENC', 'CTRL', 'MON', 'U601', 'U701', 'LED')): return 'digital'
T = [(t.GetNetname().split('/')[-1], kind(t.GetNetname()), t.GetLayer(), *(v / MM for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)), t.GetWidth() / MM)
     for t in b.GetTracks() if t.GetClass() != 'PCB_VIA']
L, V = collections.Counter(), collections.Counter()
for t in T: L[t[0]] += math.hypot(t[5] - t[3], t[6] - t[4])
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA': V[t.GetNetname().split('/')[-1]] += 1
print('length mm / vias      ' + ''.join(f'{a:>13}' for a in AUD))
for c in '12':
    for l in 'PN': print(f'  channel {c}{l}          ' + ''.join(f'{L[a+c+l]:9.0f} /{V[a+c+l]:2}' for a in AUD))
def pd(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]; q = dx * dx + dy * dy; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / q)) if q else 0
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
A, D = [t for t in T if t[1] == 'audio'], [t for t in T if t[1] in ('digital', 'control')]
near, cross = collections.defaultdict(float), collections.Counter()
for a in A:
    n = max(1, int(math.hypot(a[5] - a[3], a[6] - a[4]) / .1)); step = math.hypot(a[5] - a[3], a[6] - a[4]) / n
    for d in D:
        if min(d[3], d[5]) > max(a[3], a[5]) + 1 or max(d[3], d[5]) < min(a[3], a[5]) - 1 or min(d[4], d[6]) > max(a[4], a[6]) + 1 or max(d[4], d[6]) < min(a[4], a[6]) - 1: continue
        if d[2] == a[2]:
            k = sum(pd((a[3] + (a[5] - a[3]) * (i + .5) / n, a[4] + (a[6] - a[4]) * (i + .5) / n), d[3:5], d[5:7]) - a[7] / 2 - d[7] / 2 < .6 for i in range(n))
            if k: near[a[0], d[0], d[1]] += k * step
        elif a[0][:2] == 'VG':
            s = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
            if s(a[3:5], a[5:7], d[3:5]) * s(a[3:5], a[5:7], d[5:7]) < 0 and s(d[3:5], d[5:7], a[3:5]) * s(d[3:5], d[5:7], a[5:7]) < 0: cross[a[0], d[0], d[1]] += 1
print('side by side, closer than 0.6 mm:')
for (a, d, k), v in sorted(near.items(), key=lambda q: -q[1]): print(f'  {a:6} {d:10} {k:8} {v:5.1f} mm')
print('  total: ' + ', '.join(f'{k} {sum(v for q, v in near.items() if q[2] == k):.0f} mm' for k in ('digital', 'control')))
print('summing nodes crossed on the far side (ground and +5VA layers in between):', ', '.join(f'{a} by {d}' for a, d, k in cross if k == 'digital') or 'no clocked or bus signal;', sum(v for q, v in cross.items() if q[2] == 'control'), 'still switch lines')
sys.stdout.flush(); import os; os._exit(0)
