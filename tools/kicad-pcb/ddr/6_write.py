"""Put the solved DDR onto the board: <KiCad python> write.py scratch in.kicad_pcb out.kicad_pcb"""
import pcbnew,json,sys,os,math
S,src,dst=sys.argv[1:4]; b=pcbnew.LoadBoard(src); R=json.load(open(S+'/ddr.json'))
mm=lambda v:int(round(v*1e6)); P=lambda x,y:pcbnew.VECTOR2I(mm(x),mm(y))
nets=b.GetNetsByName(); NN={str(k).split('/')[-1]:v for k,v in nets.items()}; L={l:b.GetLayerID(l) for l in('F.Cu','B.Cu')}
names={b.GetLayerName(i):i for i in b.GetEnabledLayers().Seq()}
for t in list(b.GetTracks()): b.Remove(t)
for z in list(b.Zones()): b.Remove(z)
for r,(x,y,rot,sd) in R['moves'].items():
    f=b.FindFootprintByReference(r)
    if (sd=='B')!=f.IsFlipped(): f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetPosition(P(x,y)); f.SetOrientationDegrees(rot)
u=b.FindFootprintByReference('U1')
for p in u.Pads():
    if p.GetNumber() in R['shave']: p.SetSize(pcbnew.VECTOR2I(mm(.275),mm(.275)))
for n,l,w,a,c in R['tracks']:
    t=pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(w)); t.SetLayer(L[l]); t.SetNet(NN[n]); b.Add(t)
for n,x,y in R['vias']:
    v=pcbnew.PCB_VIA(b); v.SetPosition(P(x,y)); v.SetWidth(mm(.5)); v.SetDrill(mm(.2)); v.SetNet(NN[n]); b.Add(v)
for n,l,pts,pr in R['zones']:
    z=pcbnew.ZONE(b); z.SetLayer(next(i for k,i in names.items() if k.startswith(l))); z.SetNet(NN[n]); z.SetAssignedPriority(pr)
    o=z.Outline(); o.NewOutline()
    for q in pts: o.Append(mm(q[0]),mm(q[1]))
    z.SetLocalClearance(mm(.15)); z.SetMinThickness(mm(.15)); z.SetThermalReliefGap(mm(.2)); z.SetThermalReliefSpokeWidth(mm(.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetZoneName(n+' '+l); b.Add(z)
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(dst,b); print('saved',len(b.GetTracks())); sys.stdout.flush(); os._exit(0)
