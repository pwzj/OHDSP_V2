"""nearest clear rear/front spot for loose capacitors"""
import json,sys,pickle,math,copy
from shapely.geometry import LineString,Point,box; from shapely.ops import unary_union
S=sys.argv[1]; o=json.load(open(S+'/ours2.json')); T=json.load(open(S+'/term.json')); ev=json.load(open(S+'/ours.json'))
R={l:pickle.load(open(S+f'/sol_{l}.pkl','rb')) for l in 'FB'}
LO=T['loose']; V=R['B']['V']+[(x,y,.25,n) for n,x,y in T['vias'].values()]
trk={l:unary_union([LineString(c['p']).buffer(.0675) for c in R[l]['C']]) for l in 'FB'}
def rect(p,g=0):
    w,h=p[4:6]
    if p[6]%180>45: w,h=h,w
    return box(p[2]-w/2-g,p[3]-h/2-g,p[2]+w/2+g,p[3]+h/2+g)
thr=[rect(p) for r,f in o.items() for p in f['pads'] if p[4]>.8 and p[5]>.8 and r[0]=='J']
# signal vias of U1 further south not known yet -> balls' centres left open
out={}
def cy(f,g):
    q=[p for p in f['pads'] if p[1]]; m=min(max(p[4],p[5]) for p in q); g=.3 if m>.75 else .2 if m>.5 else .16
    a=unary_union([rect(p) for p in f['pads']]).bounds; return box(a[0]-g,a[1]-g,a[2]+g,a[3]+g)
for r in sorted(LO,key=lambda r:('C4' in r,r)):
    f=o[r]; tx,ty=ev[r]['x'],ev[r]['y']; sm=len(f['pads'])>2; best=None
    if r=='C207': tx,ty=145.4,86
    if r=='C206': tx,ty=154.5,75.5
    if r=='C208': tx,ty=155,78
    if r=='C213': tx,ty=146.0,74.7
    occ=unary_union([cy(g,.14) for q,g in o.items() if q!=r and g['side']=='B' and q not in LO and 130<g['x']<165 and 55<g['y']<108]+[out[q][1] for q in out])
    tv=unary_union([Point(v[:2]).buffer(v[2]) for v in V if v[3] in('GND','VDD_DDR','VPP_DDR','VREF_DDR')])
    for i in range(-60,61):
        for j in range(-60,61):
            x,y=tx+i*.1,ty+j*.1; d=math.hypot(i,j)*.1
            if best and d>=best[0]: continue
            for rot in(0,90):
                g=copy.deepcopy(f); th=math.radians(rot-f['r']);c,s=math.cos(th),math.sin(th)
                for p in g['pads']:
                    dx,dy=p[2]-f['x'],p[3]-f['y']; p[2],p[3]=x+dx*c+dy*s,y-dx*s+dy*c; p[6]+=rot-f['r']
                P=[rect(p) for p in g['pads']]; cb=cy(g,0)
                if cb.intersects(occ): continue
                if any(q.distance(trk['B'])<.11 for q in P): continue
                if any(math.hypot(max(b.bounds[0]-v[0],0,v[0]-b.bounds[2]),max(b.bounds[1]-v[1],0,v[1]-b.bounds[3]))<v[2]+.102 and not(v[3] in {p[1] for p in g['pads']} and 0) for b in P for v in V): continue
                best=(d,x,y,rot,cb)
    if best: out[r]=((round(best[1],2),round(best[2],2),best[3],'B'),best[4]); print(r,'moved',round(best[0],2),out[r][0])
    else: print(r,'NO SPOT')
json.dump({r:v[0] for r,v in out.items()},open(S+'/caps.json','w'))
