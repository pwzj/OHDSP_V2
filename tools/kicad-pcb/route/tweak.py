import pcbnew,sys,json,os
b=pcbnew.LoadBoard(sys.argv[1]); mv=json.load(open(sys.argv[3]))
for r,(x,y,rot,sd) in mv.items():
    f=b.FindFootprintByReference(r)
    if (sd=='B')!=f.IsFlipped(): f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetPosition(pcbnew.VECTOR2I(int(x*1e6),int(y*1e6))); f.SetOrientationDegrees(rot)
for q in b.FindFootprintByReference('U603').Pads():
    if q.GetNumber()[0] in 'AB' and q.GetNumber()[1:].isdigit() or q.GetNumber() in('N1','N2','P1','P2'): q.SetSize(pcbnew.VECTOR2I(200000,200000))
for t in b.GetTracks():   # a 1 mm neck so a supply track fits between this line and ball G2 with full clearance
    if t.GetNetname()=='/DDR/DDR_DQ12' and t.GetLayer()==pcbnew.F_Cu and t.Type()!=pcbnew.PCB_VIA_T and any(abs(p.x/1e6-147)<.8 and abs(p.y/1e6-78.72)<.1 for p in(t.GetStart(),t.GetEnd())): t.SetWidth(125000); print('neck',t.GetLength()/1e6)
pcbnew.SaveBoard(sys.argv[2],b); sys.stdout.flush(); os._exit(0)
