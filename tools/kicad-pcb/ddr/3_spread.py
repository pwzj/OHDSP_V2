"""Spacing optimiser: keeps each track's direction, moves vertices, maximises clearance, holds matched lengths."""
import json,sys,math,re,collections,time,pickle; import numpy as np, scipy.sparse as sp
from scipy.optimize import linprog
S=sys.argv[1]; LAY=sys.argv[2]; N=int(sys.argv[3])
D=json.load(open(S+'/evall.json')); o=json.load(open(S+'/ours2.json')); T=json.load(open(S+'/term.json'))
RS=[d for d in D if d['net']=='DDR_RESETN' and d['k']=='via' and d['at'][1]>95][0]['at']
D=[d for d in D if not(d['net']=='DDR_RESETN' and (d['k']!='via' and d['layer']=='B.Cu' or d['k']=='via' and d['at'][1]>95))]
def sg(l,*P): return [dict(k='segment',net='DDR_RESETN',layer=l,w=.1,start=list(a),end=list(b)) for a,b in zip(P,P[1:])]
RB=[p for p in o['U1']['pads'] if 'RESETN' in p[1]][0][2:4]
D=[d for d in D if not(d['net']=='DDR_RESETN' and d['k']=='segment' and d['start'][1]>95)]
D+=sg('F.Cu',RB,(137.2,RB[1]-(RB[0]-137.2)),(137.2,93.6),(138.5,92.3),(138.5,79.41),(138.71,79.2),(139.6,79.2))+sg('B.Cu',(139.6,79.2),(144.875,79.1996))+[dict(k='via',net='DDR_RESETN',at=[139.6,79.2])]
SIG=lambda n:re.match(r'DDR_(A\d|BA|BG|CAS|RAS|WE|CS|CKE|ODT|ACT|CLK|RESET|DQ[0-9]$|DQ1[0-5]$|DQ[MS][01])',n)
AC=lambda n:not re.match(r'DDR_(DQ|RESET)',n)
inU201=lambda p:145.6<p[0]<153.6 and 73.5<p[1]<87.2
inU1=lambda p:133<p[0]<151 and 94<p[1]<100.3
pads=[(p[2],p[3],p[4],p[5],p[6],p[1].split('/')[-1],r,p[0],f['side']) for r,f in o.items() for p in f['pads']]
pads=[p for p in pads if 130<p[0]<165 and 55<p[1]<105]
vias=[d for d in D if d['k']=='via' and (inU201(d['at']) or inU1(d['at']) or (d['net']=='DDR_RESETN' and d['at'][1]>74))and (SIG(d['net']) or d['net'] in('GND','VDD_DDR','VPP_DDR','VREF_DDR'))]
VR=float(sys.argv[4])
V=[(d['at'][0],d['at'][1],VR,d['net']) for d in vias]
V=[(153.08,86.93,r,n) if abs(x-153.03)<.03 and abs(y-86.86)<.03 else (x,y,r,n) for x,y,r,n in V]
import os
def snap(v):
    if not inU1(v): return v
    cx=min((132.8+.4*0+.8*i+1.2-.8 for i in range(40)),key=lambda q:abs(q-v[0])); cy=min((94.6+.4+.8*i for i in range(-1,9)),key=lambda q:abs(q-v[1])); d=math.dist((cx,cy),v[:2]); return (round(cx,3),round(cy,3),v[2],v[3]) if .035<d<.22 else v
V=[snap(v) for v in V]
V0=list(V)
if sys.argv[5]!='power': V=[tuple(v) for v in json.load(open(S+'/vmove.json'))]
if LAY=='F.Cu': V+=[(x,y,VR,n) for n,x,y in T['vias'].values()] if isinstance(T['vias'],dict) else []
# --- chains
def chains(net):
    segs=[(tuple(d['start']),tuple(d['end'])) for d in D if d['k']=='segment' and d['layer']==LAY and d['net']==net and math.dist(d['start'],d['end'])>5e-4]
    segs+=[(tuple(d['start']),tuple(d['end'])) for d in D if d['k']=='arc' and d['layer']==LAY and d['net']==net]
    anchor=[(v[0],v[1]) for v in V if v[3]==net]+([(p[0],p[1]) for p in pads if p[5]==net and p[8]+'.Cu'==LAY])
    P=list(anchor); fix={i:q for i,q in enumerate(anchor)}
    # split at T junctions
    pts=[q for s_ in segs for q in s_]; S2=[]
    for a,b in segs:
        L=math.dist(a,b); d=((b[0]-a[0])/L,(b[1]-a[1])/L); ts=[0,L]
        for q in pts:
            t=(q[0]-a[0])*d[0]+(q[1]-a[1])*d[1]; h=abs(-(q[0]-a[0])*d[1]+(q[1]-a[1])*d[0])
            if h<.004 and .02<t<L-.02: ts.append(t)
        ts=sorted(set(round(t,3) for t in ts)); S2+=[((a[0]+u*d[0],a[1]+u*d[1]),(a[0]+v*d[0],a[1]+v*d[1])) for u,v in zip(ts,ts[1:])]
    def nid(p):
        for i,q in enumerate(P):
            if math.dist(p,q)<(.21 if i in fix else .012): return i
        P.append(p); return len(P)-1
    adj=collections.defaultdict(set)
    for a,b in S2:
        i,j=nid(a),nid(b)
        if i!=j: adj[i].add(j);adj[j].add(i)
    ends=[i for i in adj if i in fix or len(adj[i])!=2]; out=[];seen=set()
    for s in ends:
        for n in adj[s]:
            if (s,n) in seen: continue
            c=[s,n]
            while c[-1] not in ends:
                k=[x for x in adj[c[-1]] if x!=c[-2]]; c.append(k[0])
            seen.add((c[0],c[1]));seen.add((c[-1],c[-2]))
            out.append(([P[i] for i in c],fix.get(c[0]),fix.get(c[-1])))
    return out
def simp(p):
    q=[p[0]]
    for a in p[1:]:
        if math.dist(a,q[-1])>2e-3: q.append(a)
    r=[q[0]]
    for i in range(1,len(q)-1):
        a,b,c=r[-1],q[i],q[i+1]; cr=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])
        if abs(cr)>.004*math.dist(a,b)*math.dist(b,c)+1e-7: r.append(b)
    return r+[q[-1]]
C=[]  # net, pts, fixed start, fixed end/target, matched?
warn=[]
for net in sorted({d['net'] for d in D if SIG(d['net'])}):
    for p,f0,f1 in chains(net):
        ys=[q[1] for q in p]
        if LAY=='B.Cu' and AC(net):
            if f0 is None and f1 is None: continue
            if f0 is None: p,f0,f1=p[::-1],f1,f0
            if f1 is None:      # exit: cut at y=71 and run up to its terminator via
                if p[0][1]>90: warn.append((net,'open',p[0],p[-1])); continue
                k=next((i for i in range(1,len(p)) if p[i][1]<71),None)
                if k is None: warn.append((net,'noexit',p[-1])); continue
                a,b=p[k-1],p[k]; t=(71-a[1])/(b[1]-a[1]); q=(a[0]+t*(b[0]-a[0]),71.)
                tv=T['vias'][net]; C.append(dict(net=net,p=simp(p[:k]+[q])+[(q[0],tv[2])],a=f0,b=(tv[1],tv[2]),slide=True,m=False)); continue
            if max(ys)<73: continue
        if f0 is None or f1 is None:
            if min(ys)<70 or max(ys)>100 or not any(134<q[0]<156 for q in p): continue
            warn.append((net,LAY,'dangling',p[0],p[-1],round(sum(math.dist(a,b) for a,b in zip(p,p[1:])),2))); continue
        L=sum(math.dist(a,b) for a,b in zip(p,p[1:]))
        C.append(dict(net=net,p=simp(p),a=f0,b=f1,slide=False,m=L>8 and 'RESET' not in net,L=L))
if __name__=='__main__': print('chains',len(C),'segs',sum(len(c['p'])-1 for c in C)); print('warn',warn)
for c in C:
    if c['net']=='DDR_DQ11' and LAY=='F.Cu':
        q=c['p'] if c['p'][0][1]>94 else c['p'][::-1]; x,y=q[0]; q=[q[0],(x,y-.35),(x-.05,y-.4)]+[(x-.05,q[1][1])]+list(q[2:]); rev=c['p'][0][1]<94; c['p']=q[::-1] if rev else q
nm=collections.Counter(c['net'] for c in C if c['m'])
# --- flatten
off=[];X=[]
for c in C: off.append(len(X)); X+=c['p']
X=np.array(X,float); n=len(X); PH=sys.argv[5]; NV=len(V) if PH!='fixed' else 0
if NV: X=np.vstack([X,[[v[0],v[1]] for v in V]])
XV0=X[n:].copy()
SEG=[(off[k]+i,off[k]+i+1,k,i) for k,c in enumerate(C) for i in range(len(c['p'])-1)]
dirs=[]
for a,b,k,i in SEG:
    v=X[b]-X[a]; th=round(math.atan2(v[1],v[0])/(math.pi/4))*math.pi/4; dirs.append((math.cos(th),math.sin(th)))
dirs=np.array(dirs); sa=np.array([s[0] for s in SEG]);sb=np.array([s[1] for s in SEG]);sk=np.array([s[2] for s in SEG]);si=np.array([s[3] for s in SEG])
single=np.array([len(C[k]['p'])==2 or len({tuple(np.round(np.abs(dirs[j]),3)) for j in range(len(SEG)) if sk[j]==k})<2 for k in sk])
net=[c['net'] for c in C]; vk=np.concatenate([[k]*len(c['p']) for k,c in enumerate(C)]);vi=np.concatenate([range(len(c['p'])) for c in C])
pair=lambda a,b:a!=b and a[:-1]==b[:-1] and re.search('(CLK|DQS\\d)_[NP]$',a) and re.search('(CLK|DQS\\d)_[NP]$',b)
# fixed obstacles: points with radius
OB=[(v[0],v[1],v[2],v[3]) for v in V]
SG=lambda v:v[3] not in('GND','VDD_DDR','VPP_DDR','VREF_DDR')
VBOX=lambda v:(1e-7 if SG(v) else .35 if v[0]>151.8 and v[1]<77 else .12 if v[0]>151.8 and v[1]<81 else .02) if PH=='power' else (.07 if SG(v) else .001 if v[0]>151.8 and v[1]<81 else .06)
TV=[(x,y,VR,nn) for nn,x,y in T['vias'].values()] if LAY=='B.Cu' else []
LOOSE=set(T.get('loose',[]))
for x,y,w,h,r,nn,ref,num,sd in pads:
    if sd+'.Cu'!=LAY or (ref in LOOSE and sd=='B'): continue
    if abs(w-h)<.01 and w<.5: OB.append((x,y,.14 if ref=='U1' and num in T['shave'] else w/2,nn)); continue
    if r%180>45: w,h=h,w
    for sx in(-1,1):
        for sy in(-1,1): OB.append((x+sx*(w/2-.03),y+sy*(h/2-.03),.03,nn))
    m=min(w,h)/2; k=max(1,int(round((max(w,h)/2-m)/.12)))    # rounded rect -> discs
    for t in np.linspace(-1,1,2*k+1): OB.append((x+(t*(w/2-m) if w>h else 0),y+(t*(h/2-m) if h>=w else 0),m*1.02,nn))
BALL=[(p[0],p[1],.14 if p[6]=='U1' and p[7] in T['shave'] else p[2]/2,p[5]) for p in pads if p[6] in('U1','U201')]
for x,y,w,h in T.get('keep',{}).get(LAY,[]): OB.append((x,y,w,'keep'))
GR=lambda nn:'ac' if AC(nn) else ('b0' if re.search(r'DQ[0-7]$|DQ[MS]0',nn) else 'b1')
groups=sorted({GR(c['net']) for c in C if c['m']}); 
tolr=[.17]; FR=[0]
def step(X,TR,w3=1.):
    rows=[];rhs=[];er=[];eb=[];cost=[];nv=2*(n+NV)
    sl=[]  # slack costs
    def con(coef,b,slk): # sum coef*x + slacks >= b
        rows.append((coef,slk)); rhs.append(b)
    def tiers(coef,cur_rhs,ts,wt):
        # expression >= t - slack for each tier
        for t,cw in ts:
            sl.append(cw*(max(wt,1) if cw>=1000 else wt)); con(coef,cur_rhs+t,len(sl)-1)
    A=X[sa];B=X[sb]
    def vs(v,ts_fn):pass
    # vertex-segment
    Ls=np.einsum('ij,ij->i',B-A,dirs); nrm=np.stack([-dirs[:,1],dirs[:,0]],1)
    for v in range(n):
        d=X[v]-A; t=np.einsum('ij,ij->i',d,dirs); h=np.einsum('ij,ij->i',d,nrm)
        near=np.where((np.abs(h)<.75)&(t>-.6)&(t<Ls+.6))[0]
        kv=vk[v]
        for j in near:
            k=sk[j]
            if k==kv:
                if abs(si[j]-vi[v])<=1 or si[j]+1==vi[v]: continue
                # which segment of v is antiparallel to j?
                nb=[q for q in (v-1,v) if 0<=q<n-1 and vk[q]==kv and vk[q+1]==kv]
                sg=[np.dot(X[q+1]-X[q],dirs[j]) for q in nb]
                if not any(s<-.05 for s in sg): continue
            elif net[k]==net[kv]: continue
            if -1e-9<=t[j]<=Ls[j]+1e-9: u=nrm[j]*(1 if h[j]>=0 else -1); q=(sa[j],); 
            else:
                q=(sa[j],) if t[j]<0 else (sb[j],); e=X[v]-X[q[0]]; r=np.hypot(*e)
                if r>.7: continue
                u=e/r if r>1e-6 else nrm[j]
            if k!=kv and pair(net[k],net[kv]): ts=[(.2005,20000),(.25,60)]
            else: ts=[(.2065,20000),(.27,20),(.375,3),(.495,w3)]
            nbL=max([np.hypot(*(X[z]-X[v])) for z in (v-1,v+1) if 0<=z<n and vk[z]==kv]); wt=min(max(.05,min(nbL,max(Ls[j],0))/2),4)*(.5 if k==kv else 1)
            tiers([(2*v,u[0]),(2*v+1,u[1]),(2*q[0],-u[0]),(2*q[0]+1,-u[1])],0,ts,wt)
    # obstacles
    for oi,(x,y,r,nn) in enumerate(OB):
        mov=oi<NV
        if mov: x,y=X[n+oi]
        d=np.array([x,y])-A; t=np.einsum('ij,ij->i',d,dirs); h=np.einsum('ij,ij->i',d,nrm)
        for j in np.where((np.abs(h)<r+.5)&(t>-r-.4)&(t<Ls+r+.4))[0]:
            if net[sk[j]]==nn: continue
            if 0<=t[j]<=Ls[j]: u=-nrm[j]*(1 if h[j]>=0 else -1); q=sa[j]
            else:
                q=sa[j] if t[j]<0 else sb[j]; e=X[q]-np.array([x,y]); rr=np.hypot(*e); u=e/max(rr,1e-6)
            tiers([(2*q,u[0]),(2*q+1,u[1])]+([(2*(n+oi),-u[0]),(2*(n+oi)+1,-u[1])] if mov else []),0 if mov else u[0]*x+u[1]*y,[(r+.151,20000),(r+.2025,15),(r+.27,2)],min(max(Ls[j],.05),.5))
    for z in range(NV):
        for x,y,r,nn in BALL:
            e=X[n+z]-np.array([x,y]); rr=np.hypot(*e)
            if nn!=V[z][3] and rr<1.: u=e/rr; tiers([(2*(n+z),u[0]),(2*(n+z)+1,u[1])],u[0]*x+u[1]*y,[(r+VR+.101,20000),(r+VR+.15,20)],1)
        for q in range(z+1,NV):
            e=X[n+z]-X[n+q]; rr=np.hypot(*e)
            if rr<1.: u=e/rr; tiers([(2*(n+z),u[0]),(2*(n+z)+1,u[1]),(2*(n+q),-u[0]),(2*(n+q)+1,-u[1])],0,[(2*VR+(.101 if V[z][3]!=V[q][3] else .02),20000)],1)
    # directions and ordering
    for j,(a,b,k,i) in enumerate(SEG):
        if not single[j]:
            nx,ny=nrm[j]; cf_=[(2*b,nx),(2*b+1,ny),(2*a,-nx),(2*a+1,-ny)]
            if (i==0 or b==off[k]+len(C[k]['p'])-1) and not(C[k]['slide'] and i>0):
                con(cf_,-tolr[0],None); con([(q_,-w_) for q_,w_ in cf_],-tolr[0],None)
            else: er.append(cf_);eb.append(0)
            c_=dirs[j]; con([(2*b,c_[0]),(2*b+1,c_[1]),(2*a,-c_[0]),(2*a+1,-c_[1])],0,None)
    # matched lengths: L = L_ST + group offset +- slack
    go={g:i for i,g in enumerate(groups)}; ng=len(groups)
    ln=[]
    for k,c in enumerate(C):
        if c['m']: ln.append((k,[(2*b,dirs[j][0]) for j,(a,b,kk,i) in enumerate(SEG) if kk==k]+[(2*b+1,dirs[j][1]) for j,(a,b,kk,i) in enumerate(SEG) if kk==k]+[(2*a,-dirs[j][0]) for j,(a,b,kk,i) in enumerate(SEG) if kk==k]+[(2*a+1,-dirs[j][1]) for j,(a,b,kk,i) in enumerate(SEG) if kk==k]))
    ns=len(sl); nl=len(ln); tot=nv+ns+ng+nl
    I=[];J=[];W=[];h_=[]
    for r,((cf,s),b) in enumerate(zip(rows,rhs)):
        for q,w in cf: I.append(r);J.append(q);W.append(-w)
        if s is not None: I.append(r);J.append(nv+s);W.append(-1.)
        h_.append(-b)
    R=len(rows)
    TOL={'ac':.35}
    for z,(k,cf) in enumerate(ln):
        g=GR(net[k]); tol=.12 if re.search('DQS|CLK',net[k]) else TOL.get(g,.3)
        for sgn in(1,-1):
            for q,w in cf: I.append(R);J.append(q);W.append(sgn*w)
            I.append(R);J.append(nv+ns+go[g]);W.append(-sgn); I.append(R);J.append(nv+ns+ng+z);W.append(-1.); h_.append(sgn*C[k]['L']+tol); R+=1
    lb=np.concatenate([X.ravel()-TR,np.zeros(ns),[.6 if LAY=='F.Cu' else -9]*ng,np.zeros(nl)]);ub=np.concatenate([X.ravel()+TR,np.full(ns,np.inf),[1.2 if LAY=='F.Cu' else 9]*ng,np.full(nl,np.inf)])
    cst=np.concatenate([np.zeros(nv),sl,[0]*ng,[200.]*nl])
    for j,(a,b,k,i) in enumerate(SEG):
        if C[k]['slide']:
            for q_ in(0,1): cst[2*b+q_]+=2*dirs[j][q_]; cst[2*a+q_]-=2*dirs[j][q_]
    for k,c in enumerate(C):
        s=off[k];e=s+len(c['p'])-1
        for idx,tg in((s,c['a']),(e,c['b'])):
            tgt=np.array(tg,float)
            if c['slide'] and idx==e:
                mv=np.clip(tgt-X[idx],-TR,TR); p=X[idx]+mv
            else: p=tgt
            if c['slide'] and idx==e: # soft: pull with bound toward the target
                e0=C[k]['p'][-1][0]; xx=e0+(tgt[0]-e0)*FR[0]; lb[2*idx]=xx-1e-6; ub[2*idx]=xx+1e-6; lb[2*idx+1]=ub[2*idx+1]=tgt[1]
            else:
                vi_=next((z for z in range(NV) if V[z][3]==c['net'] and math.dist(V[z][:2],tg)<.01),None)
                if vi_ is None: lb[2*idx]=ub[2*idx]=p[0];lb[2*idx+1]=ub[2*idx+1]=p[1]
                else:
                    for q_ in(0,1): er.append([(2*idx+q_,1.),(2*(n+vi_)+q_,-1.)]); eb.append(0); lb[2*idx+q_]=-np.inf; ub[2*idx+q_]=np.inf
    for z in range(NV):
        for q_ in(0,1): lb[2*(n+z)+q_]=XV0[z][q_]-VBOX(V[z]); ub[2*(n+z)+q_]=XV0[z][q_]+VBOX(V[z])
    EI=[];EJ=[];EW=[]
    for r,cf in enumerate(er):
        for q,w in cf: EI.append(r);EJ.append(q);EW.append(w)
    Aeq=sp.csr_matrix((EW,(EI,EJ)),shape=(len(er),tot))
    r=linprog(cst,A_ub=sp.csr_matrix((W,(I,J)),shape=(R,tot)),b_ub=h_,A_eq=Aeq,b_eq=np.zeros(len(er)),bounds=np.stack([lb,ub],1),method='highs-ipm',options=dict(time_limit=60))
    if r.x is None: return None,r.message
    bad=[(net[ln[z][0]],round(v,2)) for z,v in enumerate(r.x[nv+ns+ng:]) if v>.02]
    return r.x[:nv].reshape(-1,2),(round(r.fun,1),'groups',dict(zip(groups,np.round(r.x[nv+ns:nv+ns+ng],2))),'len',bad,'hard',round(sum(v for v,c_ in zip(r.x[nv:nv+ns],np.array(sl)) if v>1e-3 and c_>=40),3))
if __name__=='__main__':
    t0=time.time(); prev=None
    for it in range(N):
        tolr[0]=.17 if it==0 else max(.01,tolr[0]*.6)
        FR[0]=min(1,(it+1)/9)
        if it==9 and TV: OB+=TV; TV=[]
        Y,info=step(X,[.3,.25,.2,.15][min(it//5,3)] if it<N-4 else .05)
        if Y is None: print(it,info); break
        X=Y; print(it,round(time.time()-t0,1),info,flush=True)
        if time.time()-t0>95: break
    if NV:
        V=[(float(X[n+z][0]),float(X[n+z][1]),V[z][2],V[z][3]) for z in range(NV)]; OB[:NV]=V; json.dump([v for v in V if v[1]>72],open(S+'/vmove.json','w'))
    pickle.dump(dict(C=[dict(c,p=X[off[k]:off[k]+len(c['p'])].tolist()) for k,c in enumerate(C)],V=V,OB=OB),open(S+'/sol_'+LAY[0]+'.pkl','wb'))
