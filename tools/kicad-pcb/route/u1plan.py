import sys,json,math,collections; S=sys.argv[1]; sys.path.insert(0,S+'/rt'); from lib import *
from shapely.geometry import Point,Polygon,LineString,box; from shapely.strtree import STRtree; from shapely.ops import unary_union; from shapely import affinity
b=json.load(open(S+'/rt/b.json')); P=b['pads']; T,E=pairtracks(S); tc=touched(b,None); done={t[0] for t in b['tracks'] if '/DDR/' in t[0]}
ref=collections.defaultdict(list)
for i,p in enumerate(P): ref[p['ref']].append(i)
caps=[r for r,q in ref.items() if P[q[0]]['side']=='B' and r[0]=='C' and all(130<P[i]['x']<154 and 93.5<P[i]['y']<114 for i in q) and any(P[i]['net'] in PLANE and P[i]['net']!='GND' for i in q)]
caps+=[r for r in 'R701 R702 R703 R403 C448 C449 C450 C451 C452 C453 C454 C455'.split() if r not in caps]
U=ref['U1']; nc=lambda n:not n or n.startswith('unconn')
xs=sorted({round(P[i]['x'],2) for i in U});ys=sorted({round(P[i]['y'],2) for i in U}); grid={(round(P[i]['x'],2),round(P[i]['y'],2)):i for i in U}
O=[(p['net'],Polygon(p['poly']),1) for p in P if p['ref']!='U1' and p['ref'] not in caps and p['poly'] and p['layers'] and 130<p['x']<154 and 92<p['y']<115]
for n,l,w,a,c,d,e in b['tracks']+T:
    if 130<a<154 and 92<c<115: O.append((n,(LineString([(a,c),(d,e)]) if (a,c)!=(d,e) else Point(a,c)).buffer(w/2),0))
VX=[v for v in b['vias'] if 129<v[1]<155 and 91<v[2]<116]
def legal(c,net,vs):
    q=Point(c)
    for n,g,k in O:
        d=q.distance(g)
        if n!=net and d<.3505 or k and d<.27: return False
    for i in U:
        p=P[i]
        if p['net']!=net and math.dist(c,(p['x'],p['y']))-.16<.3495: return False
    for v in vs:
        d=math.dist(c,v[1:3])
        if d<(.601 if v[0]!=net else .46): return False
    return True
ring=lambda p:min(xs.index(round(p['x'],2)),ys.index(round(p['y'],2)),21-xs.index(round(p['x'],2)),21-ys.index(round(p['y'],2)))+1
corners=lambda p:[(round(p['x']+a,2),round(p['y']+c,2)) for a in(-.4,.4) for c in(-.4,.4)]
sig=[i for i in U if not nc(P[i]['net']) and P[i]['net'] not in PLANE and P[i]['net'] not in done and i not in tc and ring(P[i])>=3]
FR=[];FC={}
for num in 'T4 G17 H16 H15 J16 U17 W18 R16 L12 J14 V19'.split():   # pins that otherwise lose every via site
    i=next(i for i in U if P[i]['num']==num); p=P[i]; o=[c for c in corners(p) if legal(c,p['net'],VX)]
    near=lambda c:sum(1 for a in(-.4,.4) for d in(-.4,.4) if (j:=grid.get((round(c[0]+a,2),round(c[1]+d,2)))) is not None and P[j]['net']==p['net'])
    hit=[c for c in o if any(v[0]==p['net'] and math.dist(v[1:3],c)<.01 for v in FR)]
    if not o and num!='G17': print('forced: no site',num); continue
    fix={'J16':(139.6,99.8),'U17':(146.8,99.0),'H15':(138.8,100.6),'H16':(138.8,99.8),'G17':(137.98,99.02)}.get(num); hit=[fix] if fix and legal(fix,p['net'],VX) else hit
    c=hit[0] if hit else max(o,key=lambda c:(near(c),c[1]>p['y']))
    if not any(v[0]==p['net'] and math.dist(v[1:3],c)<.01 for v in FR): v=[p['net'],*c]; FR.append(v); VX.append(v)
    FC[i]=c; print('forced',num,c)
sig=[i for i in sig if i not in FC]
C={i:[c for c in corners(P[i]) if legal(c,P[i]['net'],VX)] for i in sig}
# lanes: vias on every other row (west/east exits) or column (south exit)
import os; from scipy.optimize import linear_sum_assignment; import numpy as np
PAR=int(os.environ.get('PAR','0'))
def odd(c):
    dx,dy=c[0]-142,c[1]-103; i=round((c[0]-xs[0]-.4)/.8); j=round((c[1]-ys[0]-.4)/.8)
    return ((i if dy>abs(dx) else j)+PAR)%2
M={};R={}; al=sorted({c for i in sig for c in C[i]}); ix={c:k for k,c in enumerate(al)}
W=np.full((len(sig),len(al)+len(sig)),1e6)
for r,i in enumerate(sig):
    W[r,len(al)+r]=1000 if ('USB' in P[i]['net'] or 'PCI' in P[i]['net'] or 'COMBO' in P[i]['net']) else 100
    for c in C[i]: W[r,ix[c]]=1+4*odd(c)-.02*max(abs(c[0]-142),abs(c[1]-103))
R.update(FC); bad=[]
for r,k in zip(*linear_sum_assignment(W)):
    if k<len(al): M[al[k]]=sig[r];R[sig[r]]=al[k]
    else: bad.append(sig[r])
print('odd-lane signal vias',sum(odd(c) for c in M),'of',len(M))
print('signal balls',len(sig),'no site',[(P[i]['num'],P[i]['net']) for i in bad])
VS=[list(v[:3]) for v in VX]+[[P[i]['net'],*c] for c,i in M.items()]
# power: greedy cover, a via feeds the balls round it
pw=[i for i in U if P[i]['net'] in PLANE and i not in tc and i not in FC]; un=set(pw); pv=[]
while un:
    best=None
    for i in un:
        for c in corners(P[i]):
            k=[j for j in(grid.get((round(c[0]+a,2),round(c[1]+d,2))) for a in(-.4,.4) for d in(-.4,.4)) if j in un and P[j]['net']==P[i]['net']]
            s=len(k)-1.2*odd(c)
            if best and s<=best[0]: continue
            if legal(c,P[i]['net'],VS): best=(s,c,k,P[i]['net'])
        if best and best[0]>=4: break
    if not best: break
    pv.append((best[3],*best[1])); VS.append([best[3],*best[1]])
    for j in best[2]: R[j]=best[1]; un.discard(j)
strap=[]
for i in list(un):
    p=P[i]; nb=next((j for j in list(R)+list(tc) if P[j]['ref']=='U1' and P[j]['net']==p['net'] and abs(math.dist((P[j]['x'],P[j]['y']),(p['x'],p['y']))-.8)<.02),None)
    if nb is not None: strap.append((i,nb)); un.discard(i)
print('odd power',sum(odd(v[1:]) for v in pv)); print('power balls',len(pw),'vias',len(pv),'straps',len(strap),'left',[(P[i]['num'],P[i]['net']) for i in un])
# rear capacitors into the gaps (vectorised over a 0.1 mm grid; pads and bodies as boxes)
import numpy as np
bb=lambda g:g.bounds
occ=[bb(Polygon(p['poly'])) for p in P if p['ref'] not in caps and p['side']=='B' and p['poly'] and 125<p['x']<160 and 88<p['y']<120]
bt=[(n,min(a,d)-w/2,min(c,e)-w/2,max(a,d)+w/2,max(c,e)+w/2) for n,l,w,a,c,d,e in b['tracks']+T if l==5 and 126<a<158 and 88<c<118]
# long diagonal tracks: break into short boxes
bt=[]
for n,l,w,a,c,d,e in b['tracks']+T:
    if l!=5 or not(126<a<158 and 88<c<118): continue
    k=max(1,int(math.dist((a,c),(d,e))/.2))
    for t in range(k):
        x1,y1,x2,y2=a+(d-a)*t/k,c+(e-c)*t/k,a+(d-a)*(t+1)/k,c+(e-c)*(t+1)/k
        bt.append((min(x1,x2)-w/2,min(y1,y2)-w/2,max(x1,x2)+w/2,max(y1,y2)+w/2))
bt=np.array(bt); mv={}; far=[]
old=json.load(open(S+'/rt/mv6.json')); info=json.load(open(S+'/rt/fp.json'))
def need(r): return min((ring(P[i]) for i in U if P[i]['net'] in {P[j]['net'] for j in ref[r]}-{'GND'}),default=9)
GX,GY=np.meshgrid(142+np.arange(-120,121)*.1,103+np.arange(-105,106)*.1); GX=GX.ravel();GY=GY.ravel()
def clash(h,B,m):
    if not len(B): return np.zeros(len(GX),bool)
    out=np.zeros(len(GX),bool)
    for q in B: out|=(GX+h[0]<q[2]+m)&(GX+h[2]>q[0]-m)&(GY+h[1]<q[3]+m)&(GY+h[3]>q[1]-m)
    return out
VS=[v for v in VS if 125<v[1]<160 and 88<v[2]<118]
for r in sorted(caps,key=lambda r:-need(r)):
    x0,y0,rot0=info[r]; gs=[(P[i]['net'],affinity.translate(Polygon(P[i]['poly']),-x0,-y0)) for i in ref[r] if P[i]['layers']]; rail=next(n for n,_ in gs if n!='GND')
    tgt=[(P[i]['x'],P[i]['y']) for i in U if P[i]['net']==rail] or [(x0,y0)]
    dd=(rail=='VDD_DDR')
    if dd: tgt=[(135.5,92.0),(156.5,93.0)]
    cost=np.min([np.hypot(GX-t[0],GY-t[1]) for t in tgt],0)+.15*np.hypot(GX-x0,GY-y0); best=None
    for a in(0,90):
        G=[(n,affinity.rotate(g,-a,origin=(0,0)).bounds) for n,g in gs]; h=(min(g[0] for _,g in G),min(g[1] for _,g in G),max(g[2] for _,g in G),max(g[3] for _,g in G))
        bad=clash(h,occ,.24)|clash(h,bt,.11)
        for n,g in G:
            for v in VS:
                d=np.hypot(np.maximum(np.maximum(GX+g[0]-v[1],v[1]-GX-g[2]),0),np.maximum(np.maximum(GY+g[1]-v[2],v[2]-GY-g[3]),0))
                bad|=d<(.355 if v[0]!=n else .16)
        if dd: bad|=(np.abs(GX-142)<11.5)&(GY>94.5)|(GX<134.9)|(GX>158)|(GY>100.8)
        c=np.where(bad,1e9,cost); k=int(c.argmin())
        if c[k]<1e8 and (best is None or c[k]<best[0]): best=(float(c[k]),float(GX[k]),float(GY[k]),a,h)
    if not best: far.append((r,rail,'none')); continue
    mv[r]=(round(best[1],2),round(best[2],2),(rot0+best[3])%360,'B'); h=best[4]; occ.append((best[1]+h[0]-.07,best[2]+h[1]-.07,best[1]+h[2]+.07,best[2]+h[3]+.07))
    if best[0]>3: far.append((r,rail,round(best[0],1)))
print('caps placed',len(mv),'of',len(caps),'far',far)
old.update(mv); json.dump(old,open(S+'/rt/mv2.json','w'))
stub=[[P[i]['net'],0,.1,P[i]['x'],P[i]['y'],*c] for i,c in R.items()]+[[P[i]['net'],0,.1,P[i]['x'],P[i]['y'],P[j]['x'],P[j]['y']] for i,j in strap]
json.dump(dict(stub=stub,vias=[[P[i]['net'],*c] for c,i in M.items()]+[list(v) for v in pv]+FR),open(S+'/rt/u1.json','w'))
