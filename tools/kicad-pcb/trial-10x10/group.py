import json,sys,collections,math
S=sys.argv[1]; o=json.load(open(S+'/sm/cy.json')); C=json.load(open(S+'/sm/clus.json')); 
F={r:[v[0]-70,v[1]-50,v[2]-70,v[3]-50] for r,v in o.items()}
G={}
for k in C:
    for r in C[k]: G[r]='trio' if k in('core','emmc','pmic') else k
big=[r for r in F if (r[0]=='J' or r[:2]=='SW' or r in('U903','JP101'))]
for r in big: G[r]=r
def d(a,b): return math.hypot(max(0,a[0]-b[2],b[0]-a[2]),max(0,a[1]-b[3],b[1]-a[3]))
b=json.load(open(S+'/rt/bP12.json')); nets=collections.defaultdict(set)
for p in b['pads']:
    if p['net']: nets[p['ref']].add(p['net'])
cnt=collections.Counter(n for r in nets for n in nets[r]); trio=[r for r in G if G[r]=='trio']
for r in F:
    if r in G or r.startswith('MNT'): continue
    # nearest group, but prefer groups sharing a signal net
    s={n for n in nets[r] if cnt[n]<12}; best=min((d(F[r],F[q])-(6 if s&nets[q] else 0),G[q]) for q in list(G) if q in C or q in F); G[r]=best[1] if True else 0
Q=collections.defaultdict(list)
for r,g in G.items(): Q[g].append(r)
for g,q in sorted(Q.items(),key=lambda t:-len(t[1])):
    x=[min(F[r][0] for r in q),min(F[r][1] for r in q),max(F[r][2] for r in q),max(F[r][3] for r in q)]
    print(g,len(q),'%.1fx%.1f'%(x[2]-x[0],x[3]-x[1]),'at %.1f,%.1f'%(x[0],x[1]),'rear',sum(o[r][4]=='B' for r in q), ' '.join(q) if len(q)<9 else '')
json.dump(G,open(S+'/sm/grp.json','w'))
T=[t for t in b['tracks']]; print('ddr tracks box',min(min(t[3],t[5]) for t in T)-70,min(min(t[4],t[6]) for t in T)-50,max(max(t[3],t[5]) for t in T)-70,max(max(t[4],t[6]) for t in T)-50)
