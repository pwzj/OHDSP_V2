"""copper areas: python zones.py S bt routed.json zones.json"""
import sys,json,math,collections,numpy as np; S,bt,rj,out=sys.argv[1:5]; sys.path.insert(0,S+'/rt'); from lib import RAIL2
from shapely.geometry import box,LineString,Point,Polygon; from shapely.ops import unary_union; from scipy.spatial import cKDTree
b=json.load(open(f'{S}/rt/b{bt}.json')); R=json.load(open(rj)); P=b['pads']; Z=[]
vias=[v[:3] for v in b['vias']]+R['vias']; tracks=b['tracks']+R['tracks']
def vor(seeds,area,step,maxd,cut=None):
    """split an area between nets by nearest seed; returns {net:[polygons]}"""
    n=[s[0] for s in seeds]; T=cKDTree([s[1:3] for s in seeds]); x0,y0,x1,y1=area.bounds
    X,Y=np.meshgrid(np.arange(x0+step/2,x1,step),np.arange(y0+step/2,y1,step)); d,i=T.query(np.c_[X.ravel(),Y.ravel()]); cells=collections.defaultdict(list)
    for x,y,dd,k in zip(X.ravel(),Y.ravel(),d,i):
        if dd<=maxd: cells[n[k]].append(box(x-step/2,y-step/2,x+step/2,y+step/2))
    o={}
    for k,c in cells.items():
        g=unary_union(c).intersection(area)
        if cut is not None: g=g.difference(cut)
        g=g.buffer(-.15).buffer(.15).simplify(.05); o[k]=[q for q in (g.geoms if hasattr(g,'geoms') else [g]) if q.area>1.0]
    return o
def add(d,layer,pr,solid=1):
    for n,q in d.items():
        for g in q: Z.append([n,layer,list(g.exterior.coords)[:-1],pr,solid,[list(h.coords)[:-1] for h in g.interiors if Polygon(h).area>.5]])
brd=box(70.5,50.5,219.5,149.5)
# In4: designed corridors from the regulator to the processor (checked against the via map)
core=('VDDCORE','VDDCPU','VDDGPU')
IN4=[('VDDCPU',22,[(105.6,99.2),(108.9,97.6),(110.4,96.5),(134.2,96.5),(134.6,99.0),(137.3,99.0),(138.3,100.0),(139.4,100.1),(140.6,101.4),(142.0,101.5),(141.9,102.6),(140.0,102.7),(139.5,103.55),(137.6,103.55),(133.6,102.0),(131.2,100.0),(127.0,99.6),(119.0,99.6),(118.8,102.6),(114.0,104.6),(110.7,104.2),(108.6,103.5),(105.6,103.3)]),
 ('VDDCORE',21,[(119.0,99.8),(126.9,99.8),(131.0,100.2),(133.5,102.2),(137.5,103.75),(139.7,103.7),(140.2,103.0),(141.0,103.0),(141.9,104.2),(141.9,105.4),(140.6,106.6),(140.0,109.0),(137.6,111.9),(133.0,111.6),(130.6,105.6),(128.5,104.6),(126.2,104.6),(125.8,108.0),(121.0,107.9),(119.0,106.2)]),
 ('VDDGPU',20,[(126.4,104.8),(128.4,104.8),(130.3,105.7),(132.7,111.8),(137.7,112.1),(140.2,109.1),(140.8,106.8),(142.1,105.5),(142.1,104.0),(141.2,102.8),(142.1,102.7),(142.1,101.7),(145.3,101.6),(145.6,104.0),(147.4,107.6),(147.4,115.6),(131.0,115.8),(123.2,116.0),(122.8,111.3),(126.0,108.2)]),
 ('VDD_DDR',15,[(102.2,110.2),(102.2,92.2),(135.0,92.2),(135.0,96.3),(110.2,96.3),(108.8,97.4),(105.4,99.0),(105.4,103.5),(106.6,110.2)]),
 ('+3V3_M2',12,[(83,105),(83,51.2),(174.6,51.2),(174.6,93.4),(167,93.4),(166.5,75),(166.5,55.4),(88.6,55.4),(88.6,105)]),
 ('+5V',12,[(91.5,55.8),(166.2,55.8),(166.2,59.4),(101.9,59.4),(101.9,110.5),(122.5,110.5),(122.5,115.9),(98,115.9),(95.6,112),(95.6,65),(91.5,65)]),
 ('+5V',12,[(174.3,55.8),(196,55.8),(196,65),(190,65),(190,59.4),(174.3,59.4)]),
 ('VTT_DDR',24,[(106.5,91.9),(106.5,61.5),(154.5,61.5),(154.5,67.4),(112.9,67.4),(112.9,91.9)]),
 ('VDD_DDR',23,[(144.3,100.6),(146.0,100.6),(146.0,101.9),(144.75,101.9),(144.75,101.2),(144.3,101.2)])]
for n,pr,p in IN4: Z.append([n,4,p,pr,1,[]])
# In3: every other rail, nearest-seed split, clear under ribbon-header tracks on In2
rails=[r for r in RAIL2 if r not in core+('VTT_DDR','VREF_DDR')]
s=[v for v in vias if v[0] in rails]
for t in tracks:
    if t[1]==3 and t[0] in rails:
        L=math.dist(t[3:5],t[5:7]); s+=[[t[0],t[3]+(t[5]-t[3])*k/(int(L)+1),t[4]+(t[6]-t[4])*k/(int(L)+1)] for k in range(int(L)+2)]
hd=[LineString([t[3:5],t[5:7]]).buffer(.5) for t in tracks if t[1]==2 and 'HEADER' in b['cls'].get(t[0],'') and t[3:5]!=t[5:7]]
add(vor(s,brd,.5,14,unary_union(hd) if hd else None),3,10)
for i,z in enumerate(q for q in Z if q[1]==3): z[3]=100+i   # KiCad wants distinct priorities
# F.Cu: local power copper round pads of 0.8 mm or more
s=[]
for p in P:
    if p['net'] in RAIL2 and 0 in p['layers'] and p['poly'] and not p['net'].startswith('VTT'):
        X=[q[0] for q in p['poly']];Y=[q[1] for q in p['poly']]
        if min(max(X)-min(X),max(Y)-min(Y))<.75 and not(p['ref']=='U101'): continue
        for x in np.arange(min(X),max(X)+.01,.25):
            for y in np.arange(min(Y),max(Y)+.01,.25): s.append([p['net'],float(x),float(y)])
add(vor(s,brd,.25,2.0),0,15)
for l in (0,5): Z.append(['GND',l,[(70.5,50.5),(219.5,50.5),(219.5,149.5),(70.5,149.5)],0,0,[]])
json.dump(Z,open(out,'w')); print(collections.Counter((z[0],z[1]) for z in Z).most_common(50))
