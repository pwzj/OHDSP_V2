"""own connectivity check on a dumped board (KiCad's list stops at 499): joins pads/tracks/vias/filled zones"""
import json,sys,collections; from shapely.geometry import Polygon,LineString,Point; from shapely.strtree import STRtree
b=json.load(open(sys.argv[1])); it=[]
for i,p in enumerate(b['pads']):
    if p['net'] and not p['net'].startswith('unconn') and p['layers'] and p['poly']: it.append((p['net'],set(p['layers']),Polygon(p['poly']).buffer(0),'P',i))
for t in b['tracks']: it.append((t[0],{t[1]},LineString([t[3:5],t[5:7]]).buffer(t[2]/2,quad_segs=4),'T',0))
for v in b['vias']: it.append((v[0],set(range(6)),Point(v[1],v[2]).buffer(.25,quad_segs=4),'V',0))
for z in b.get('fills',[]): it.append((z[0],{z[1]},Polygon(z[2],z[3] if len(z)>3 else []).buffer(0),'Z',0))
par=list(range(len(it)))
def f(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
by=collections.defaultdict(list)
for i,q in enumerate(it): by[q[0]].append(i)
bad={}
for n,q in by.items():
    tr=STRtree([it[i][2] for i in q])
    for a,i in enumerate(q):
        for c in tr.query(it[i][2],predicate='intersects'):
            j=q[c]
            if j>i and it[i][1]&it[j][1]: par[f(i)]=f(j)
    g=collections.defaultdict(set)
    for i in q:
        if it[i][3]=='P': p=b['pads'][it[i][4]]; g[f(i)].add(p['ref']+'.'+p['num'])
    if len(g)>1: bad[n]=sorted((sorted(v) for v in g.values()),key=len)
print('nets with gaps',len(bad),'missing links',sum(len(v)-1 for v in bad.values()))
for n,g in sorted(bad.items()): print(' ',n,len(g)-1,' | '.join(','.join(x[:4]) for x in g[:-1])[:170])
