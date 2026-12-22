"""solution -> ddr.json (widths, dogbones, zones) + independent length report"""
import json,sys,pickle,math,re,collections; import numpy as np
from shapely.geometry import LineString,Point; from shapely.strtree import STRtree
S=sys.argv[1]; o=json.load(open(S+'/ours2.json'));T=json.load(open(S+'/term.json'));cap=json.load(open(S+'/caps.json'));mv=json.load(open(S+'/moves.json'))
R={l:pickle.load(open(S+f'/sol_{l}.pkl','rb')) for l in 'FB'}
V=[tuple(v) for v in json.load(open(S+'/vmove.json'))]; tr=[]
for l in 'FB':
    C=[(c['net'],[tuple(q) for q in c['p']]) for c in R[l]['C']]
    segs=[(n,LineString([a,b])) for n,p in C for a,b in zip(p,p[1:]) if math.dist(a,b)>1e-3]; tree=STRtree([s for _,s in segs]); OB=[(Point(x,y),r,n) for x,y,r,n in R[l]['OB']]; ot=STRtree([p for p,_,_ in OB])
    for n,s in segs:
        a,b=s.coords; L=s.length; k=max(1,int(L/.05)); ok=[]
        for i in range(k):
            p=LineString([s.interpolate(i*L/k),s.interpolate((i+1)*L/k)])
            g=not re.search('DQS|CLK',n) and all(p.distance(segs[j][1])>=.236 for j in tree.query(p.buffer(.3)) if segs[j][0]!=n) and all(p.distance(OB[j][0])>=OB[j][1]+.17 for j in ot.query(p.buffer(.8)) if OB[j][2]!=n); ok.append(g)
        runs=[];st=0
        for i in range(1,k+1):
            if i==k or ok[i]!=ok[st]: runs.append([st,i,ok[st]]);st=i
        for r in runs:
            if r[2] and (r[1]-r[0])*L/k<.3 and not(len(runs)==1): r[2]=False
        m=[]
        for r in runs:
            if m and m[-1][2]==r[2]: m[-1][1]=r[1]
            else: m.append(r)
        for i,j,g in m: tr.append([n,l+'.Cu',.135 if g else .1,s.interpolate(i*L/k).coords[0],s.interpolate(j*L/k).coords[0]])
vs=[[v[3],v[0],v[1]] for v in V]+[list(v) for v in T['vias'].values()]
# dogbones for power balls
F=[(n,LineString([a,b]),w) for n,l,w,a,b in tr if l=='F.Cu']; open_=[]
pads=[(r,p) for r in('U1','U201') for p in o[r]['pads'] if r=='U201' or p[3]<100.3]
def clear(ln,net,w):
    return all(ln.distance(g)>=w/2+ww/2+.0995 for n,g,ww in F if n!=net) and all(ln.distance(Point(p[2],p[3]))>=w/2+p[4]/2+.0995 for r,p in pads if p[1].split('/')[-1]!=net) and all(ln.distance(Point(x,y))>=w/2+.25+.0995 for n,x,y in vs if n!=net)
for r,p in pads:
    n=p[1].split('/')[-1]
    if n not in('GND','VDD_DDR','VPP_DDR','VREF_DDR'): continue
    done=False
    for x,y in sorted([(x,y) for m,x,y in vs if m==n],key=lambda q:math.dist(q,p[2:4]))[:4]:
        if math.dist((x,y),p[2:4])>1.7: break
        dx,dy=x-p[2],y-p[3]; d=min(abs(dx),abs(dy)); mid=(p[2]+math.copysign(d,dx),p[3]+math.copysign(d,dy)); mid2=(x-math.copysign(d,dx),y-math.copysign(d,dy))
        for path in([p[2:4],mid,(x,y)],[p[2:4],mid2,(x,y)],[p[2:4],(x,y)]):
            for w in(.25,.2,.15,.1):
                ln=LineString(path)
                if clear(ln,n,w):
                    for a,b in zip(path,path[1:]):
                        if math.dist(a,b)>.002: tr.append([n,'F.Cu',w,list(a),list(b)]); F.append((n,LineString([a,b]),w))
                    done=True;break
            if done:break
        if done:break
    if not done: open_.append((r,p[0],n))
print('power balls still open',open_)
for n,x,y in T['vias'].values(): # via -> terminator pad
    q=min((p for f in o.values() for p in f['pads'] if p[1].split('/')[-1]==n and p[3]<70),key=lambda p:math.dist(p[2:4],(x,y))); tr.append([n,'F.Cu',.15,[x,y],[q[2],y+ (q[3]-y)]] )
for x,(i) in enumerate(range(5)): # shared GND via between the two VTT cap rows
    g=o['C%d'%(216+i)]; q=[p for p in g['pads'] if p[1]=='GND'][0]; g2=[p for p in o['C%d'%(221+i)]['pads'] if p[1]=='GND'][0]; vs.append(['GND',q[2],64.775]); tr.append(['GND','F.Cu',.3,q[2:4],[g2[2],g2[3]]])
bb=[[70.4,50.4],[219.6,50.4],[219.6,149.6],[70.4,149.6]]; bb=T.get('board',bb)
Z=[['GND','In1',bb,0],['GND','In4',bb,0],['VDD_DDR','In4',[[134.6,60.3],[158.2,60.3],[158.2,101.2],[134.6,101.2]],5],['VTT_DDR','F.Cu',[[135.2,62.95],[156.2,62.95],[156.2,66.95],[135.2,66.95]],5]]
m={k:v for k,v in mv.items() if k not in T['loose']}; m.update(cap)
json.dump(dict(tracks=tr,vias=vs,zones=Z,moves=m,shave=T['shave']),open(S+'/ddr.json','w'))
W=collections.Counter()
for n,l,w,a,b in tr:
    if re.match('DDR_',n) and 'RESET' not in n: W[('data' if 'DQ' in n else 'addr',w)]+=math.dist(a,b)
print({k:round(v) for k,v in W.items()})
