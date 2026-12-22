"""router output -> tracks/vias, widened where clear. usage: post.py S tag bt ut out.json"""
import os,sys,json,math,collections; S,tag,bt,out=sys.argv[1:5]; sys.path.insert(0,S+'/rt'); from lib import *
from shapely.geometry import Polygon,LineString,Point,box; from shapely.strtree import STRtree
b=json.load(open(f'{S}/rt/b{bt}.json')); P=b['pads']; res=json.load(open(f'{S}/rt/{tag}.json')); T0,V0=json.load(open((S+'/rt/fixed_'+tag+'.json')))
nets=lambda nm:P[nm[1]]['net'] if nm[0]=='F' else nm[1][0] if nm[0]=='R' else nm[1]
tr=[list(t) for t in T0]; vi=[list(v) for v in V0]; openl=[]
for nm,(ok,paths,w) in res:
    n=nets(nm)
    if not ok: openl.append(nm); continue
    for p in paths:
        s,v=simp([tuple(q) for q in p]); tr+=[[n,l,round(w,3),*a,*c] for l,a,c in s]; vi+=[[n,*q] for q in v]
# unique vias / tracks
vi=[list(q) for q in sorted({(v[0],round(v[1],3),round(v[2],3)) for v in vi})]
seen=set(); t2=[]
for t in tr:
    a,c=(round(t[3],3),round(t[4],3)),(round(t[5],3),round(t[6],3))
    if a==c: continue
    k=(t[0],t[1],min(a,c),max(a,c))
    if k in seen: continue
    seen.add(k); t2.append(t)
tr=t2
vv=collections.defaultdict(list); [vv[v[0]].append(v) for v in vi]; keep=[]; fx={(v[0],round(v[1],2),round(v[2],2)) for v in V0}
for n,q in vv.items():
    q.sort(key=lambda v:(v[0],round(v[1],2),round(v[2],2)) not in fx); k=[list(v[:3]) for v in b['vias'] if v[0]==n]; ne=len(k)
    for v in q:
        w=next((w for w in k if math.dist(w[1:3],v[1:3])<.4495),None)
        if w is None: k.append(v)
        else: tr+=[[n,l,.1,v[1],v[2],w[1],w[2]] for l in range(6) if l not in(1,4)]
    keep+=k[ne:]
print('close own vias merged',len(vi)-len(keep)); vi=keep
# widen: class width for signals, up to 0.8 mm for rails, limited by clearance to everything else
CLS={'SE_50R':.15,'HEADER':.10,'DIFF':None,'DDR':None}; rails=set(PLANE)
def want(n):
    if n in rails: return .8
    c=b['cls'].get(n,'')
    for k,v in CLS.items():
        if k in c: return v
    if 'VLX' in n: return 1.2
    if any(k in n for k in('VDD','AVDD','DVDD','VBUS','VCC','VIN','SW)','LDO','Vdd','LED1OUT')): return .4
    return .15
O=collections.defaultdict(list)
for i,p in enumerate(P):
    if p['npth']: g=Point(p['x'],p['y']).buffer(p['drill']/2+.15); [O[l].append((None,g)) for l in range(6)]; continue
    if p['poly']: g=Polygon(p['poly']).buffer(0); [O[l].append((p['net'] or i,g)) for l in p['layers']]
for v in [q[:3] for q in b['vias']]+vi: g=Point(v[1],v[2]).buffer(.25); [O[l].append((v[0],g)) for l in range(6)]
for t in b['tracks']: O[t[1]].append((t[0],LineString([t[3:5],t[5:7]]).buffer(t[2]/2)))
for q in((105.92,60.12,114.62,61.73),(103.72,50.67,106.28,52.02),(114.62,52.83,115.33,60.42),(115.67,58.23,116.42,61.83),(115.67,63.02,116.42,66.28)): O[0].append((None,box(*q).buffer(-.07,join_style=2)))
for l in(0,5): O[l].append((None,Point(197.65,82).buffer(3.4)))
B=box(70,50,220,150)
base={l:STRtree([g for _,g in O[l]]) for l in range(6)}
W=[t[2] for t in tr]; L=[LineString([t[3:5],t[5:7]]) for t in tr]; by=collections.defaultdict(list)
for i,t in enumerate(tr): by[t[1]].append(i)
tree={l:STRtree([L[i] for i in q]) for l,q in by.items()}
order=sorted(range(len(tr)),key=lambda i:(tr[i][0] not in rails and 'VLX' not in tr[i][0],-want(tr[i][0]) if want(tr[i][0]) else 0))
for i in order:
    n,l=tr[i][:2]; w=want(n)
    if not w or w<=W[i]: continue
    lim=w/2; g=L[i]; z=g.buffer(lim+.7)
    for j in base[l].query(z):
        m,h=O[l][j]
        if m!=n: lim=min(lim,g.distance(h)-.1)
    q=by[l]
    for j in tree[l].query(z):
        k=q[j]
        if tr[k][0]!=n: lim=min(lim,g.distance(L[k])-W[k]/2-.1)
    lim=min(lim,min(g.bounds[0]-70,g.bounds[1]-50,220-g.bounds[2],150-g.bounds[3])-.5)
    nw=math.floor(lim*2/.01+1e-6)*.01; W[i]=max(W[i],round(nw,3))
for i,t in enumerate(tr): t[2]=W[i]
# take out the last few hundredths where the 0.1 mm grid sits just inside the clearance
from shapely.ops import nearest_points
tot=0
for rnd in range(4):
    L=[LineString([t[3:5],t[5:7]]) for t in tr]; new=[]; hit=0; bl=collections.defaultdict(list); [bl[t[1]].append(i) for i,t in enumerate(tr)]; tree={l:STRtree([L[i] for i in q]) for l,q in bl.items()}
    for i,t in enumerate(tr):
        n,l,w=t[:3]; g=L[i]; worst=None
        for j in base[l].query(g.buffer(w/2+.1)):
            m,h=O[l][j]
            if m!=n:
                d=g.distance(h)-w/2
                if d<.0995 and (worst is None or d<worst[0]): worst=(d,h)
        for j in tree[l].query(g.buffer(w/2+.5)):
            k=bl[l][j]
            if tr[k][0]!=n:
                h=L[k].buffer(tr[k][2]/2); d=g.distance(h)-w/2
                if d<.0995 and (worst is None or d<worst[0]): worst=(d,h)
        if worst is None: new.append(t); continue
        hit+=1; d,h=worst; e=.1006-d
        if w-2*e>=.0999: new.append([n,l,round(w-2*e,3),*t[3:]]); continue
        a,c=nearest_points(g,h); q=math.dist((a.x,a.y),(c.x,c.y)) or 1; p=(a.x+(a.x-c.x)/q*e,a.y+(a.y-c.y)/q*e)
        if math.dist((a.x,a.y),t[3:5])<1e-6 or math.dist((a.x,a.y),t[5:7])<1e-6: new.append(t); continue
        new+=[[n,l,w,t[3],t[4],*p],[n,l,w,*p,t[5],t[6]]]
    tr=new; tot+=hit
    if not hit: break
print('nudged',tot,'left',hit)
W=[t[2] for t in tr]; L=[LineString([t[3:5],t[5:7]]) for t in tr]
json.dump(dict(tracks=tr,vias=vi,open=openl),open(out,'w'))
print('tracks',len(tr),'vias',len(vi),'open',len(openl)); rl=[(W[i],L[i].length) for i,t in enumerate(tr) if t[0] in rails]
s=sum(x for _,x in rl); print('rail length %.0f mm; share >=0.2 mm wide %.0f%%, >=0.4 %.0f%%'%(s,100*sum(x for w,x in rl if w>=.2)/s,100*sum(x for w,x in rl if w>=.4)/s))
