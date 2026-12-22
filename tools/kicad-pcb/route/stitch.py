"""extra vias where a net's copper overlaps on two or more layers: stitch.py S dump.json routed.json out.json"""
import sys,json,math,collections,numpy as np; S,f,rj,out=sys.argv[1:5]
from shapely.geometry import Polygon,Point,LineString,box; from shapely.strtree import STRtree; from shapely.prepared import prep
b=json.load(open(f)); R=json.load(open(rj)); O=[];ON=[]
for p in b['pads']:
    if p['poly']: O.append(Polygon(p['poly']).buffer(0)); ON.append(None)          # never in a pad
    if p['drill']: O.append(Point(p['x'],p['y']).buffer(p['drill']/2+.15)); ON.append(None)
for t in b['tracks']:
    O.append((LineString([t[3:5],t[5:7]]) if t[3:5]!=t[5:7] else Point(t[3:5])).buffer(t[2]/2)); ON.append(t[0])
V=[v[:3] for v in b['vias']]
T=STRtree(O); F=collections.defaultdict(lambda:collections.defaultdict(list))
for n,l,p,h in b['fills']:
    g=Polygon(p,h).buffer(0)
    if g.area>.3: F[n][l].append(g)
new=[]; cell=collections.defaultdict(list)
for v in V: cell[int(v[1]),int(v[2])].append(v)
def ok(n,x,y):
    if not(70.9<x<219.1 and 50.9<y<149.1): return False
    for a in(-1,0,1):
        for c in(-1,0,1):
            for v in cell[int(x)+a,int(y)+c]:
                if math.hypot(v[1]-x,v[2]-y)<(.605 if v[0]!=n else .5): return False
    q=Point(x,y)
    for i in T.query(q.buffer(.4)):
        d=q.distance(O[i])
        if ON[i]!=n and d<.355: return False
    return True
def add(n,x,y): v=[n,round(x,2),round(y,2)]; new.append(v); cell[int(x),int(y)].append(v)
for n in F:
    pitch=.7 if n!='GND' else 3.0; ls=sorted(F[n]); cap=12 if n!='GND' else 10**6
    pads=np.array([(p['x'],p['y']) for p in b['pads'] if p['net']==n])
    for l in (ls if n!='GND' else (0,5)):
        if l not in F[n]: continue
        for g in F[n][l]:
            if n!='GND' and l not in(0,5): continue
            pg=prep(g.buffer(-.2)); x0,y0,x1,y1=g.bounds; C=[]
            for x in np.arange(math.floor(x0*10)/10,x1,.2 if n!='GND' else .5):
                for y in np.arange(math.floor(y0*10)/10,y1,.2 if n!='GND' else .5):
                    if pg.contains(Point(x,y)): C.append((float(np.hypot(pads[:,0]-x,pads[:,1]-y).min()),float(x),float(y)))
            if n!='GND': C.sort()
            k=0; mine=[]
            for d,x,y in C:
                if k>=cap: break
                if any(math.hypot(x-a,y-c)<pitch for a,c in mine): continue
                if n!='GND' and not any(q.contains(Point(x,y).buffer(.15)) for m in ls if m!=l for q in F[n][m]): continue
                if n=='GND' and any(v[0]=='GND' and math.hypot(v[1]-x,v[2]-y)<pitch for a in range(-3,4) for c in range(-3,4) for v in cell[int(x)+a,int(y)+c]): continue
                if ok(n,x,y): add(n,x,y); mine.append((x,y)); k+=1
zf=sys.argv[5]; Z=json.load(open(zf)); keep=[]
A=collections.defaultdict(list)
for p in b['pads']:
    for l in p['layers']: A[p['net'],l].append((p['x'],p['y']))
for v in V+new:
    for l in range(6): A[v[0],l].append(tuple(v[1:3]))
for t in b['tracks']: A[t[0],t[1]]+=[tuple(t[3:5]),tuple(t[5:7])]
for z in Z:
    g=prep(Polygon(z[2]).buffer(.05))
    if any(g.contains(Point(q)) for q in A[z[0],z[1]]): keep.append(z)
print('areas without a connection dropped',len(Z)-len(keep)); json.dump(keep,open(zf,'w'))
R['vias']+=new; json.dump(R,open(out,'w')); print('stitch vias',len(new),collections.Counter(v[0] for v in new).most_common(20))
