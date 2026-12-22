"""KiCad python: write.py in.kicad_pcb routed.json zones.json out.kicad_pcb ; adds to the DDR copper, removes nothing"""
import pcbnew,json,sys,os
src,rj,zj,dst=sys.argv[1:5]; b=pcbnew.LoadBoard(src); R=json.load(open(rj)); Z=json.load(open(zj)); mm=lambda v:int(round(v*1e6)); P=lambda x,y:pcbnew.VECTOR2I(mm(x),mm(y))
NN={str(k):v for k,v in b.GetNetsByName().items()}; L=[pcbnew.F_Cu,pcbnew.In1_Cu,pcbnew.In2_Cu,pcbnew.In3_Cu,pcbnew.In4_Cu,pcbnew.B_Cu]
for n,l,w,x1,y1,x2,y2 in R['tracks']:
    if n not in NN: print('no net',n); continue
    t=pcbnew.PCB_TRACK(b); t.SetStart(P(x1,y1)); t.SetEnd(P(x2,y2)); t.SetWidth(mm(w)); t.SetLayer(L[l]); t.SetNet(NN[n]); b.Add(t)
for n,x,y in R['vias']:
    v=pcbnew.PCB_VIA(b); v.SetPosition(P(x,y)); v.SetWidth(mm(.5)); v.SetDrill(mm(.2)); v.SetNet(NN[n]); v.SetIsFree(True); b.Add(v)
for n,l,pts,pr,solid,holes in Z:
    z=pcbnew.ZONE(b); z.SetLayer(L[l]); z.SetNet(NN[n]); z.SetAssignedPriority(pr); o=z.Outline(); o.NewOutline()
    for q in pts: o.Append(mm(q[0]),mm(q[1]))
    for h in holes:
        o.NewHole()
        for q in h: o.Append(mm(q[0]),mm(q[1]))
    t=.1 if l==4 else .15; z.SetLocalClearance(mm(t)); z.SetMinThickness(mm(t)); z.SetThermalReliefGap(mm(.2)); z.SetThermalReliefSpokeWidth(mm(.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetZoneName(n.split('/')[-1]+' '+b.GetLayerName(L[l])); b.Add(z)
for z in b.Zones():
    if z.GetNetname()=='GND' and z.GetFirstLayer() in(L[1],L[4]): z.SetLocalClearance(mm(.1)); z.SetMinThickness(mm(.1))
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: t.Padstack().SetUnconnectedLayerMode(pcbnew.UNCONNECTED_LAYER_MODE_REMOVE_EXCEPT_START_AND_END)
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(dst,b); print('saved',len(b.GetTracks()),'items,',len(list(b.Zones())),'zones'); sys.stdout.flush(); os._exit(0)
