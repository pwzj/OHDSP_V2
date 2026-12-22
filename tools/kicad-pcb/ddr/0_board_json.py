import pcbnew,sys,json
b=pcbnew.LoadBoard(sys.argv[1]);o={}
for f in b.GetFootprints():
    p=f.GetPosition(); o[f.GetReference()]=dict(v=f.GetValue(),x=p.x/1e6,y=p.y/1e6,r=f.GetOrientationDegrees(),side='B' if f.IsFlipped() else 'F',pads=[(q.GetNumber(),q.GetNetname(),q.GetPosition().x/1e6,q.GetPosition().y/1e6,q.GetSizeX()/1e6,q.GetSizeY()/1e6,q.GetOrientationDegrees()) for q in f.Pads()])
json.dump(o,open(sys.argv[2],'w'))
