"""Dump ST's MB1936 (STM32MP257F-EV1) footprint positions to JSON, for place.py. Takes about 15 s.
  <KiCad python> tools/kicad-pcb/ev1_seeds.py <repo root> <out.json>
"""
import sys, os, json, pcbnew
b = pcbnew.LoadBoard(os.path.join(sys.argv[1], 'Temp/MB1936E/Altium_Designer/KiCad/MB1936.kicad_pcb'))
o = {}
for f in b.GetFootprints():
    p = f.GetPosition()
    o[f.GetReference()] = dict(v=f.GetValue(), fp=str(f.GetFPID().GetLibItemName()), x=p.x / 1e6, y=p.y / 1e6,
        r=f.GetOrientationDegrees(), side='B' if f.IsFlipped() else 'F',
        pads=[(q.GetNumber(), q.GetNetname(), q.GetPosition().x / 1e6, q.GetPosition().y / 1e6) for q in f.Pads()])
json.dump(o, open(sys.argv[2], 'w'))
