"""Voltage lost in the +1V1 area of the power layer: <KiCad python> pcb/drop.py board.kicad_pcb [amps]

Solves the filled copper as a 0.1 mm grid of resistors: current enters at the vias beside link R391 and leaves equally
through the vias that serve the FPGA's core balls. Inner copper 0.0152 mm (0.5 oz), the thinnest usual choice.
Only the power layer is modelled; vias, top copper and the bottom layer are left out.
"""
import sys, os, math
import numpy as np, pcbnew
from floorplan import ORIGIN, FPGA
b = pcbnew.LoadBoard(sys.argv[1]); A = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
MM = 1e6; S = .1; RS = 1.72e-5 / .0152                     # ohms per square (ohm mm / mm)
z = next(z for z in b.Zones() if z.GetNetname() == '+1V1' and z.IsOnLayer(pcbnew.In2_Cu)); fill = z.GetFilledPolysList(pcbnew.In2_Cu)
bb = z.GetBoundingBox(); x0, y0 = bb.GetLeft() / MM, bb.GetTop() / MM; nx, ny = int(bb.GetWidth() / MM / S) + 1, int(bb.GetHeight() / MM / S) + 1
cu = np.array([[fill.Contains(pcbnew.VECTOR2I(round((x0 + i * S) * MM), round((y0 + j * S) * MM))) for i in range(nx)] for j in range(ny)])
I = np.zeros((ny, nx)); src, snk = [], []
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == '+1V1':
        x, y = t.GetPosition().x / MM, t.GetPosition().y / MM; i, j = round((x - x0) / S), round((y - y0) / S)
        if not (0 <= i < nx and 0 <= j < ny): continue
        if y - ORIGIN[1] > 60.5: src.append((j, i))
        elif abs(x - ORIGIN[0] - FPGA[0]) < 3 and abs(y - ORIGIN[1] - FPGA[1]) < 3.2: snk.append((j, i))
print('copper pieces: areas', [round(fill.Outline(k).Area() / MM / MM, 1) for k in range(fill.OutlineCount())], 'source vias', len(src), 'core vias', len(snk))
if len({next((k for k in range(fill.OutlineCount()) if fill.Outline(k).PointInside(pcbnew.VECTOR2I(round((x0 + i * S) * MM), round((y0 + j * S) * MM)), 200000)), None) for j, i in src + snk}) > 1: sys.exit('the +1V1 area is cut: regulator and core are not on one piece of copper')
for p in src + snk: cu[p] = True
for p in snk: I[p] -= A / len(snk)
g = 1 / RS; E = (cu[:, 1:] & cu[:, :-1]) * g; N = (cu[1:] & cu[:-1]) * g; M = np.zeros((ny, nx))
for p in src: M[p] = 1e4                                    # held at the supply voltage
D = M.copy(); D[:, 1:] += E; D[:, :-1] += E; D[1:] += N; D[:-1] += N; D[D == 0] = 1
def op(v):
    r = M * v; d = E * (v[:, 1:] - v[:, :-1]); r[:, 1:] += d; r[:, :-1] -= d; d = N * (v[1:] - v[:-1]); r[1:] += d; r[:-1] -= d; return r
v = np.zeros((ny, nx)); r = I - op(v); q = r / D; p = q.copy(); rz = (r * q).sum()
for k in range(6000):
    a = op(p); al = rz / (p * a).sum(); v += al * p; r -= al * a; q = r / D; n = (r * q).sum()
    if n < 1e-14: break
    p = q + n / rz * p; rz = n
d = [-v[q] * 1000 for q in snk]
print(f'{A:g} A: drop to the core vias {min(d):.1f} to {max(d):.1f} mV, average {sum(d) / len(d):.1f} mV; {k} steps')
sys.stdout.flush(); os._exit(0)
