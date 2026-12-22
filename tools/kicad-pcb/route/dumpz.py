import pcbnew,sys,json,os
b=pcbnew.LoadBoard(sys.argv[1]); mm=1e6; L=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']; ids=[pcbnew.F_Cu,pcbnew.In1_Cu,pcbnew.In2_Cu,pcbnew.In3_Cu,pcbnew.In4_Cu,pcbnew.B_Cu]
o=dict(pads=[],tracks=[],vias=[],cls={})
for f in b.GetFootprints():
    for p in f.Pads():
        q=p.GetPosition(); on=[i for i,l in enumerate(ids) if p.IsOnLayer(l) and p.IsOnCopperLayer()]
        poly=pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(poly,p.GetLayerSet().CuStack()[0] if on else pcbnew.F_Cu,0,20000,pcbnew.ERROR_OUTSIDE)
        pts=[[poly.Outline(0).CPoint(i).x/mm,poly.Outline(0).CPoint(i).y/mm] for i in range(poly.Outline(0).PointCount())] if poly.OutlineCount() else []
        o['pads'].append(dict(ref=f.GetReference(),num=p.GetNumber(),net=p.GetNetname(),x=q.x/mm,y=q.y/mm,layers=on,drill=max(p.GetDrillSizeX(),p.GetDrillSizeY())/mm,npth=p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH,poly=pts,side='B' if f.IsFlipped() else 'F',v=f.GetValue()))
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA': o['vias'].append([t.GetNetname(),t.GetPosition().x/mm,t.GetPosition().y/mm,t.GetWidth(pcbnew.F_Cu)/mm,t.GetDrillValue()/mm])
    else: o['tracks'].append([t.GetNetname(),ids.index(t.GetLayer()),t.GetWidth()/mm,t.GetStart().x/mm,t.GetStart().y/mm,t.GetEnd().x/mm,t.GetEnd().y/mm])
for n,i in b.GetNetsByName().items(): o['cls'][str(n)]=i.GetNetClassName()
o['keep']=[]
for z in list(b.Zones())+[z for f in b.GetFootprints() for z in f.Zones()]:
    if z.GetIsRuleArea(): bb=z.GetBoundingBox(); o['keep'].append([bb.GetLeft()/mm,bb.GetTop()/mm,bb.GetRight()/mm,bb.GetBottom()/mm,z.GetDoNotAllowTracks(),z.GetDoNotAllowVias()])
o['fills']=[]
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for l in z.GetLayerSet().CuStack():
        f=z.GetFilledPolysList(l)
        for i in range(f.OutlineCount()):
            c=f.Outline(i); h=[[[f.Hole(i,k).CPoint(j).x/mm,f.Hole(i,k).CPoint(j).y/mm] for j in range(f.Hole(i,k).PointCount())] for k in range(f.HoleCount(i))]
            o['fills'].append([z.GetNetname(),ids.index(l),[[c.CPoint(j).x/mm,c.CPoint(j).y/mm] for j in range(c.PointCount())],h])
json.dump(o,open(sys.argv[2],'w')); sys.stdout.flush(); os._exit(0)
