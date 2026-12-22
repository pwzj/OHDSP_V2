"""Independent check from the .kicad_pcb file: copper path length U1->U201 per DDR net vs ST's board, plus gaps"""
import re,sys,json,math,collections,heapq
S,f=sys.argv[1:3]; t=open(f,encoding='utf8').read(); o=json.load(open(S+'/ours.json')); D=json.load(open(S+'/evall.json'))
def path(segs,a,b,tol,vs=[]):
    P=[a,b]+list(vs); nf=len(P) if vs else 0
    def nid(p):
        for i,q in enumerate(P):
            if math.dist(p,q)<(.21 if i<nf and i>1 else tol): return i
        P.append(p);return len(P)-1
    A,B=nid(a),nid(b); adj=collections.defaultdict(list)
    for p,q in segs: i,j=nid(p),nid(q); L=math.dist(p,q); adj[i].append((j,L)); adj[j].append((i,L))
    d={A:0};h=[(0,A)]
    while h:
        x,u=heapq.heappop(h)
        if u==B: return x
        for v,L in adj[u]:
            if x+L<d.get(v,1e9): d[v]=x+L; heapq.heappush(h,(x+L,v))
pad={r:{p[1].split('/')[-1]:p[2:4] for p in o[r]['pads']} for r in('U1','U201')}
ours=collections.defaultdict(list)
for m in re.finditer(r'\n\t\(segment\n(.*?)\n\t\)',t,re.S):
    b=m[1]; n=re.search(r'\(net "([^"]*)"',b)[1].split('/')[-1]; g=lambda k:tuple(float(v) for v in re.search(r'\(%s ([\d.-]+) ([\d.-]+)'%k,b).groups()); ours[n].append((g('start'),g('end')))
st=collections.defaultdict(list); sv=collections.defaultdict(list)
for d in D:
    if d['k']=='via': sv[d['net']].append(tuple(d['at']))
    else: st[d['net']].append((tuple(d['start']),tuple(d['end'])))
R={}
for n in pad['U201']:
    if n.startswith('DDR_') and n in pad['U1'] and 'RESET' not in n: R[n]=(path(ours[n],pad['U1'][n],pad['U201'][n],.02),path(st[n],pad['U1'][n],pad['U201'][n],.06,sv[n]))
bad=[n for n,v in R.items() if None in v]; print('no path',bad)
grp=lambda n:'byte0' if re.search(r'DQ[0-7]$|DQ[MS]0',n) else 'byte1' if 'DQ' in n else 'addr/cmd'
ref={}
for g,s in(('byte0','DDR_DQS0'),('byte1','DDR_DQS1'),('addr/cmd','DDR_CLK')): ref[g]=[(R[s+'_N'][i]+R[s+'_P'][i])/2 for i in(0,1)]; print(g,'strobe/clock length ours %.2f ST %.2f'%tuple(ref[g]))
out=collections.defaultdict(list)
for n,v in R.items():
    if None in v: continue
    g=grp(n); out[g].append((round((v[0]-ref[g][0])-(v[1]-ref[g][1]),2),n,round(v[0],2),round(v[1],2)))
for g in out: print(g,len(out[g]),'worst change in matching vs ST: %.2f mm'%max(abs(x[0]) for x in out[g]),sorted(out[g])[:2],sorted(out[g])[-2:])
for g in('byte0','byte1'): print(g,'strobe to clock ours %.2f, ST %.2f'%(ref[g][0]-ref['addr/cmd'][0],ref[g][1]-ref['addr/cmd'][1]))
