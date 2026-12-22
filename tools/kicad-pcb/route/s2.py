import os,sys,json,math,time; S=sys.argv[1]; sys.path.insert(0,S+'/rt'); from lib import *
VAR=sys.argv[5] if len(sys.argv)>5 else ''; TAG='s2'+VAR+os.environ.get('BT',''); IT,TM=int(sys.argv[2]),float(sys.argv[3])
b=json.load(open(S+'/rt/b'+os.environ.get('BT','')+'.json')); T,E=pairtracks(S); 
capsU={p['ref'] for p in b['pads'] if p['side']=='B' and p['ref'][0]=='C' and 130<p['x']<154 and 93<p['y']<114}
if 'c' in VAR: b['pads']=[p for p in b['pads'] if p['ref'] not in capsU]
PRE=[('VDDGPU',119.35,107.2,119.95,106.95,1,.1),('+5V',119.35,107.6,121.7,107.6,0,.3),('VDD_EMMC',119.35,109.2,120.0,109.2,1,.1),
     ('+3V3',112.65,108.4,111.95,108.4,1,.1),('VTT_DDR',112.65,104.8,109.6,104.8,0,.1),('VTT_DDR',109.6,104.8,109.5,105.35,0,.1)]
for n,x,y,x2,y2,v,w in PRE:
    T.append([n,0,w,x,y,x2,y2])
for r in('U101','U801'):   # ground pins straight to the centre pad
    q=[p for p in b['pads'] if p['ref']==r and p['poly']]; a=lambda p:(max(z[0] for z in p['poly'])-min(z[0] for z in p['poly']),max(z[1] for z in p['poly'])-min(z[1] for z in p['poly'])); e=max(q,key=lambda p:a(p)[0]*a(p)[1]); ex,ey=a(e)[0]/2-.1,a(e)[1]/2-.1
    for p in q:
        if p is not e and p['net']=='GND' and a(p)[0]<1.5:
            dx,dy=p['x']-e['x'],p['y']-e['y']; w,h=a(p); x2,y2=(e['x']+math.copysign(ex,dx),p['y']) if w>h else (p['x'],e['y']+math.copysign(ey,dy))
            if abs(x2-e['x'])<=ex+.01 and abs(y2-e['y'])<=ey+.01: T.append(['GND',0,min(w,h)-.02,p['x'],p['y'],x2,y2])
I=In(b); I.board()
for x0,y0,x1,y1 in((105.92,60.12,114.62,61.73),(103.72,50.67,106.28,52.02),(114.62,52.83,115.33,60.42),(115.67,58.23,116.42,61.83),(115.67,63.02,116.42,66.28)): I.poly(9999,1,[(x0+.09,y0+.09),(x1-.09,y0+.09),(x1-.09,y1-.09),(x0+.09,y1-.09)])   # card socket keep-outs
I.poly(9999,33,[(197.65+3.45*math.cos(a*math.pi/16),82+3.45*math.sin(a*math.pi/16)) for a in range(32)])   # M.2 screw post
done={t[0] for t in b['tracks'] if '/DDR/' in t[0]}; tc=touched(b,None); P=b['pads']
u=json.load(open(S+'/rt/u1'+os.environ.get('UT','')+'.json')); X2=u['stub']; EP=json.load(open(S+'/rt/ep.json')); V2=sorted({tuple(v) for v in u['vias']+EP+[[q[0],q[3],q[4]] for q in PRE if q[5]]}); R={}
at={(p['net'],round(p['x'],2),round(p['y'],2)):i for i,p in enumerate(P) if p['ref']=='U1'}
vs={tuple(v) for v in u['vias']}
for t in X2:
    i=at.get((t[0],round(t[3],2),round(t[4],2)))
    if i is not None: R[i]=next((tuple(v[1:3]) for v in u['vias'] if v[0]==t[0] and t[0].endswith('CLKOUT_P')),tuple(t[5:7]))
strap=[]
T+=X2
for i,p in enumerate(b['pads']):      # pads already tied down by the fixed copper above
    if p['ref'] in('U101','U801') and p['net']=='GND' and any(t[0]=='GND' and abs(t[3]-p['x'])<.02 and abs(t[4]-p['y'])<.02 for t in T): tc.add(i)
    if p['ref']=='U101' and p['net']=='VDDGPU': tc.add(i)
XV=[('L103','2',5),('L102','2',4),('L104','2',4),('L105','2',3),('L106','2',4),('L107','2',4),('L108','2',3),('L1301','2',4),('L1302','2',3),('J701','2',2),('J701','72',2),('JP101','2',4),('U1001','5',2),('C415','1',1),('C403','1',1)]
def xvias():
    """extra fixed vias beside heavily loaded pads, clear of everything already fixed"""
    from shapely.geometry import Polygon,LineString,Point; from shapely.strtree import STRtree; global T,V2
    V2=[tuple(v) for v in V2]; O=[(None if p['npth'] else p['net'] or '-',Polygon(p['poly']).buffer(0)) for p in b['pads'] if p['poly']]+[('*',Point(p['x'],p['y']).buffer(p['drill']/2+.15)) for p in b['pads'] if p['drill']]
    O+=[(t[0],(LineString([t[3:5],t[5:7]]) if tuple(t[3:5])!=tuple(t[5:7]) else Point(t[3:5])).buffer(t[2]/2)) for t in list(b['tracks'])+[list(t) for t in T]]; O+=[(v[0],Point(v[1:3]).buffer(.25)) for v in list(b['vias'])+V2]; tr=STRtree([o[1] for o in O])
    H=[tuple(v[1:3]) for v in list(b['vias'])+V2]; av=[(p['x'],p['y']) for p in b['pads'] if 'VLX' in p['net'] and p['ref'][0]=='L']
    for r,m,c in XV:
        p=next(p for p in b['pads'] if (p['ref'],p['num'])==(r,m)); g=Polygon(p['poly']); x0,y0,x1,y1=g.bounds; C=[]; got=0; l=p['layers'][0]
        for i in range(int((x1-x0+2.4)/.1)+1):
            for j in range(int((y1-y0+2.4)/.1)+1):
                x,y=round(round(x0-1.2,1)+i*.1,1),round(round(y0-1.2,1)+j*.1,1); d=g.distance(Point(x,y))
                if .32<=d<=1.1: C.append((d+(.0 if min((math.dist(a,(x,y)) for a in av),default=9)>1.2 else 5),x,y))
        for d,x,y in sorted(C):
            if got>=c: break
            q=Point(x,y)
            if any(math.dist(h,(x,y))<.62 for h in H): continue
            near=min(max(x,x0+.1),x1-.1),min(max(y,y0+.1),y1-.1); s=LineString([near,(x,y)]).buffer(.15)
            if any((O[k][0]!=p['net'] and O[k][1].distance(q)<.36) or (O[k][1] is not None and O[k][0]==p['net'] and O[k][1].geom_type=='Polygon' and O[k][1].distance(q)<.2 and False) for k in tr.query(q.buffer(.4))): continue
            if any(z['net']==p['net'] and z['poly'] and Polygon(z['poly']).distance(q)<.27 for z in b['pads'] if abs(z['x']-x)<3 and abs(z['y']-y)<3): continue
            if any(O[k][0]!=p['net'] and O[k][1].distance(s)<.11 for k in tr.query(s.buffer(.2)) if l==0): continue
            got+=1; H.append((x,y)); V2.append((p['net'],x,y)); T.append([p['net'],l,.3,*near,x,y])
        print('extra vias',r,m,got,'of',c)
    # VTT: 0.6 mm feeder on In3 from the regulator to the VTT area
    for v in ((112.1,105.0),(112.1,91.0),(111.4,91.0)): V2.append(('VTT_DDR',*v))
    T.extend([['VTT_DDR',0,.1,112.65,104.8,112.1,105.0],['VTT_DDR',3,.6,112.1,105.0,112.1,91.0],['VTT_DDR',3,.6,112.1,91.0,111.4,91.0]])
xvias(); T=[list(t) for t in T]; json.dump([T,V2],open(S+'/rt/fixed'+TAG+'.json','w'))
for t in T: I.L.append('C %d %d %.4f %.4f %.4f %.4f %.4f'%(I.net(t[0]),t[1],t[2]/2,*t[3:]))
for v in V2: I.L.append('V %d %.4f %.4f'%(I.net(v[0]),v[1],v[2]))
tc|=set(R)|{i for i,_ in strap}; nets=collections.defaultdict(list)
for i,p in enumerate(P):
    if i in I.pi and p['net'] and not p['net'].startswith('unconn'): nets[p['net']].append(i)
ends=collections.defaultdict(list); PE={}
for n,l,w,Q in E:
    ids=[]
    for a,c in ((Q[0],Q[1]),(Q[-1],Q[-2])):
        ids.append(I.circ(n,1<<l,a[0],a[1],.09))
    PE[n]=(l,[(Q[0],ids[0]),(Q[-1],ids[1])])
for i,c in R.items():
    if P[i]['net'] not in PLANE: j=I.circ(P[i]['net'],63,*c,.12); I.L.append('U %d %d'%(I.pi[i],j))
# keep exit lanes free beside fine-pitch chips
cen={}
for p in P: cen.setdefault(p['ref'],[]).append((p['x'],p['y']))
cen={r:(sum(q[0] for q in v)/len(v),sum(q[1] for q in v)/len(v)) for r,v in cen.items() if len(v)>=8}
for i,p in enumerate(P):
    if i not in I.pi: continue
    w=max(q[0] for q in p['poly'])-min(q[0] for q in p['poly']);h=max(q[1] for q in p['poly'])-min(q[1] for q in p['poly'])
    if min(w,h)>=1.6 and p['net'] in PLANE and not p['drill']: I.L.append('O %d'%I.pi[i])
    if p['ref'] in cen and p['ref'][0]=='U' and min(w,h)<=.31 and max(w,h)>=.4 and p['net'] and not p['net'].startswith('unconn'):
        dx,dy=(math.copysign(1,p['x']-cen[p['ref']][0]),0) if w>h else (0,math.copysign(1,p['y']-cen[p['ref']][1]))
        if 0: I.L.append('R %d .39 %.3f %.3f %.3f %.3f'%(I.net(p['net']),p['x'],p['y'],p['x']+dx*1.3,p['y']+dy*1.3))
for r in ('U101','U801'):   # nothing but ground inside the pin ring
    q=[p for p in P if p['ref']==r and p['poly']]; e=max(q,key=lambda p:max(a[0] for a in p['poly'])-min(a[0] for a in p['poly'])); g=.12
    X=[a[0] for a in e['poly']];Y=[a[1] for a in e['poly']]; o=[p for p in q if p is not e]
    lx=max(max(a[0] for a in p['poly']) for p in o if max(a[0] for a in p['poly'])<min(X)); hx=min(min(a[0] for a in p['poly']) for p in o if min(a[0] for a in p['poly'])>max(X))
    ly=max(max(a[1] for a in p['poly']) for p in o if max(a[1] for a in p['poly'])<min(Y)); hy=min(min(a[1] for a in p['poly']) for p in o if min(a[1] for a in p['poly'])>max(Y))
    print(r,'ring',round(lx,2),round(hx,2),round(ly,2),round(hy,2)); I.poly(I.net('GND'),1,[(lx+g,ly+g),(hx-g,ly+g),(hx-g,hy-g),(lx+g,hy-g)])
name={};k=0
for n in sorted(nets):
    if 'VLX' in n:
        I.task('W',k,n,.5,.0,0,[1,0,0,0,0,0],[I.pi[i] for i in nets[n]]); name[k]=('W',n); k+=1
base=lambda n:n.split('/')[-1]
u1=lambda i:0 if P[i]['ref']=='U1' else 1
AREA={'GND','VDDCORE','VDDCPU','VDDGPU','VDD_DDR'} if 'r' in VAR else set(PLANE)
epp={(v[1],v[2]) for v in EP}
inep=lambda p:p['net']=='GND' and any(min(q[0] for q in p['poly'])<=v[0]<=max(q[0] for q in p['poly']) and min(q[1] for q in p['poly'])<=v[1]<=max(q[1] for q in p['poly']) for v in epp)
F=[i for n in nets if n in AREA or n=='GND' for i in nets[n] if not P[i]['drill'] and i not in tc and not inep(P[i])]
F.sort(key=lambda i:(u1(i),-min(max(q[0] for q in P[i]['poly'])-min(q[0] for q in P[i]['poly']),.3)))
if 's' not in VAR:
    for i in F:
        big=min(max(q[a] for q in P[i]['poly'])-min(q[a] for q in P[i]['poly']) for a in(0,1)); hw=.05
        I.task('F',k,P[i]['net'],hw,.1,4,[1,0,0,0,0,1],[I.pi[i]]); name[k]=('F',i); k+=1
if 'r' in VAR:
    for n in PLANE:
        if n in AREA or n not in nets: continue
        q=nets[n]; q=[i for i in q]; inn={q[0]}; out={i:(math.dist((P[i]['x'],P[i]['y']),(P[q[0]]['x'],P[q[0]]['y'])),q[0]) for i in q[1:]}
        while out:
            i=min(out,key=lambda i:out[i][0]); d,j=out.pop(i); inn.add(i)
            if d>.01: I.task('Sr',k,n,.05,.2,8,[1,0,1.2,.8,.6 if n in('VDDCORE','VDDCPU','VDDGPU','VDD_DDR') else 0,1.1],[I.pi[j],I.pi[i]]); name[k]=('R',[n,j,i]); k+=1
            for m in out:
                e=math.dist((P[i]['x'],P[i]['y']),(P[m]['x'],P[m]['y']))
                if e<out[m][0]: out[m]=(e,i)
TIES=[('C119','1','C115','1'),('R404','1','C411','1'),('C401','1','U1','L12'),('C136','1','C149','1'),('U101','46','U101','43'),('U101','21','L104','2'),('C421','1','U1','R12'),('U1','R14','U1','P15')]
ID={(P[i]['ref'],P[i]['num']):i for i in I.pi}
for a,c,d,e in TIES:
    i,j=ID[a,c],ID[d,e]; assert P[i]['net']==P[j]['net']; I.task('Sr',k,P[i]['net'],.05,.2,8,[1,0,1.2,.8,0,1.1],[I.pi[i],I.pi[j]]); name[k]=('R',[P[i]['net'],i,j]); k+=1
done={t[0] for t in b['tracks'] if '/DDR/' in t[0]}
for n,(l,ee) in PE.items():      # each end of a pair is its own local job, on the pair's layer where the pads allow it
    gr=[[],[]]
    for i in nets[n]: gr[min((0,1),key=lambda z:math.dist((P[i]['x'],P[i]['y']),ee[z][0]))].append(i)
    for z in(0,1):
        if gr[z]:
            f=all(l in P[i]['layers'] for i in gr[z]); lc=[0]*6
            if f: lc[l]=1
            else: lc=[1,0,2,2,0,1]
            if n.startswith('USB3DR') and z==1: lc=[1,0,1.5,1.5,0,1]
            I.task('S',k,n,.05,.2,8,lc,[I.pi[i] for i in gr[z]]+[ee[z][1]]); name[k]=('R',[n,'pair end',z]); k+=1
for n,q in nets.items():
    if n in PE: continue
    if n in PLANE or n in done or 'VLX' in n or len(q)+len(ends[n])<2: continue
    c=b['cls'].get(n,''); lc=[1,0,1.1,0,0,1]
    if 'SE_50R' in c: lc=[1,0,2,0,0,1.1]
    elif 'HEADER' in c: lc=[1,0,.7,0,0,1.2]
    elif 'DIFF' in c: lc=[1,0,3,0,0,1.2]
    if '3' in VAR: lc[3]=1.1
    I.task('S',k,n,.05,.2,8,lc,[I.pi[i] for i in q]+ends[n]); name[k]=('S',n); k+=1
if os.environ.get('INITJ'):
    old={json.dumps(a):(o,pp) for a,(o,pp,w) in json.load(open(os.environ['INITJ']))}; g=open(f'{S}/rt/{TAG}.init','w')
    for q,nm in name.items():
        o,pp=old.get(json.dumps(list(nm)),(0,[]))
        if o and nm[0]!='W': g.write('%d %d\n'%(q,len(pp))+''.join('%d '%len(p)+' '.join('%d %.3f %.3f'%tuple(z) for z in p)+'\n' for p in pp))
    g.close(); os.environ['INIT']=f'{S}/rt/{TAG}.init'
e,out=I.run(S,TAG,IT,TM,float(sys.argv[4])); L=e.split('\n'); X=[t for t in (name[int(l.split()[1])] for l in L if l.startswith('X ')) if t[0]=='S']; open(f'{S}/rt/{TAG}.err','w').write(e); json.dump(name,open(f'{S}/rt/{TAG}.name','w')); print('buck',[(name[int(l.split()[1])][1],l.split()[2:]) for l in L if l.startswith('W ')]); L=[l for l in L if l[:2] not in('X ','W ','Z ')]; print('no path',[(n,[(P[i]['ref'],P[i]['num'],P[i]['side']) for i in nets[n]][:7]) for t,n in X]); print('\n'.join(L[:3]+L[-14:]))
bad=[name[k] for k in out if not out[k][0]]
print('failed fanout',[(P[i]['ref'],P[i]['num'],P[i]['net'],round(P[i]['x'],1),round(P[i]['y'],1)) for t,i in bad if t=='F'][:25]); print('failed rails',[(n[0],P[n[1]]['ref'],P[n[1]]['num'],P[n[2]]['ref'],P[n[2]]['num']) for t,n in bad if t=='R' and n[1]!='pair end'],[n for t,n in bad if t=='R' and n[1]=='pair end']); print('failed nets',[n for t,n in bad if t=='S'])
json.dump([(name[k],out[k]) for k in out],open(f'{S}/rt/{TAG}.json','w'))
