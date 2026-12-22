# real.py S plan drop outtag : move real pads/courtyards to a floorplan -> $S/rt/b<TAG>.json, u1_<TAG>.json, ep_<TAG>.json
import sys,json,math,collections; S,plan,TAG=sys.argv[1:4]; sys.path.insert(0,S+'/sm'); import ck,pk
tx,ty,B=ck.load(plan); X0,Y0=70-tx,50-ty; B={q[0]:q[1:] for q in B}
b=json.load(open(S+'/rt/bP12.json')); o=json.load(open(S+'/sm/cy.json')); G=json.load(open(S+'/sm/grp.json')); C=json.load(open(S+'/sm/clus.json'))
hdr={'SPI':['J301','J302','J303','J304'],'I2C':['J305','J306','J307','J308'],'I2S':['J901','J902','J903']}; name={}
for k,v in hdr.items():
    for i,r in enumerate(v): name[r]=k+str(i)
drop={r for r in name if name[r] not in B}
cy={r:v[:4] for r,v in o.items()}; side={r:v[4] for r,v in o.items()}
def fixedpart(r): v=cy[r]; cx,cy_=(v[0]+v[2])/2-70,(v[1]+v[3])/2-50; return G.get(r)=='trio' and 34.9<cx<92 and 11<cy_<66.5
xf={}   # ref -> function point->point , flip
def mk(box,tgt,rot,flip=False):
    cx,cy_=(box[0]+box[2])/2,(box[1]+box[3])/2; ux,uy=tgt; c,s=[(1,0),(0,1),(-1,0),(0,-1)][rot%4]
    def f(p):
        x,y=p[0]-cx,p[1]-cy_
        if flip: x=-x
        return (ux+c*x-s*y,uy+s*x+c*y)
    return f,flip
def cen(q): return X0+q[0]+q[2]/2,Y0+q[1]+q[3]/2
def edge(q): d={'L':q[0],'R':100-q[0]-q[2],'T':q[1],'B':100-q[1]-q[3]}; return min(d,key=d.get)
turn={'T':0,'R':1,'B':2,'L':3}      # clockwise quarter turns (y down) from "faces up"
for r in cy:
    if r.startswith('MNT') or r in drop or fixedpart(r): continue
    n=name.get(r,r)
    if n in B and n not in('J801','J1001','J1002','U903','J1101','M2'):
        q=B[n]; w,h=cy[r][2]-cy[r][0],cy[r][3]-cy[r][1]; base=0
        if r in('J305','J306','J307','J308'): base=1        # stood on the left edge: L -> up is one turn
        if r in('J901','J902','J903'): base=2
        if r in('J101','J102','J601','J301','J302','J303','J304'): base=0
        rot=(turn[edge(q)]+base)%4 if r[0]=='J' and (r in name or r in('J101','J102','J601')) else 0
        if (w>h+.3)!=(q[2]>q[3]+.3) and abs(w-h)>.3 and rot%2==0 and r not in('J601',): rot+=1
        if r=='J601' : pass
        c=cen(q)
        if r in('J101','J102','J601') or r in name:           # push to the edge
            W,H=(w,h) if rot%2==0 else (h,w); e=edge(q); c={'L':(X0+W/2+.1,c[1]),'R':(X0+100-W/2-.1,c[1]),'T':(c[0],Y0+H/2+.1),'B':(c[0],Y0+100-H/2-.1)}[e]
        xf[r]=mk(cy[r],c,rot,q[4]==1)
for r in('J801','J1001','J1002','U903'):                      # keep overhang at the connector edge
    q=B[r]; v=cy[r]; cx,cy_=(v[0]+v[2])/2,(v[1]+v[3])/2; xf[r]=mk(v,(cx-120+X0,Y0+q[1]+q[3]/2),0)
q=B['J1101']; rot=1 if q[3]>q[2] else 0; xf['J1101']=mk(cy['J1101'],cen(q),rot+(2 if False else 0))
def union(L): return [min(cy[r][0] for r in L),min(cy[r][1] for r in L),max(cy[r][2] for r in L),max(cy[r][3] for r in L)]
for k in('phy','b1','b2','bk5','usbp'):
    q=B[k]; L=C[k]; f=mk(union(L),cen(q),q[5],q[4]==1)
    for r in L: xf[r]=f
q=B['M2']; v=cy['J701']; box=[v[0],v[1],v[0]+38,v[3]]; f=mk(box,cen(q),{0:0,1:1,2:2,3:3}[q[5]],True); xf['J701']=f
def lay(q,refs,rows):                                          # inp / clk large parts in rows
    x0,y0=X0+q[0],Y0+q[1]; y=y0
    for row in rows:
        x=x0; H=0
        for r in row:
            w,h=cy[r][2]-cy[r][0],cy[r][3]-cy[r][1]; xf[r]=mk(cy[r],(x+w/2,y+h/2),0); x+=w+.2; H=max(H,h)
        y+=H+.2
lay(B['inp'],0,[['C101'],['D101','F101']]); lay(B['clk'],0,[['X901','X902'],['U902']])
xf['U702']=mk(cy['U702'],cen(B['m2x']),0)
def bb(r):
    f,fl=xf[r]; v=cy[r]; P=[f(p) for p in((v[0],v[1]),(v[2],v[3]))]; return [min(P[0][0],P[1][0]),min(P[0][1],P[1][1]),max(P[0][0],P[1][0]),max(P[0][1],P[1][1])],('B' if side[r]=='F' else 'F') if fl else side[r]
pads=collections.defaultdict(list)
for p in b['pads']: pads[p['ref']].append(p)
occ={'F':[],'B':[]}; I=lambda a,c,g=0:a[0]<c[2]+g and c[0]<a[2]+g and a[1]<c[3]+g and c[1]<a[3]+g
fixed=[r for r in cy if fixedpart(r)]
for r in fixed: occ[side[r]].append(cy[r])
for r in xf:
    x,s=bb(r); occ[s].append(x)
    if o[r][5]:
        for p in pads[r]:
            if p['drill']: c=xf[r][0]((p['x'],p['y'])); d=p['drill']/2+.3; [occ[z].append([c[0]-d,c[1]-d,c[0]+d,c[1]+d]) for z in 'FB']
        if r!='J701': occ['B'].append(x) if r[0]=='J' and 0 else None
for s in 'FB': occ[s]+=[[133,61,157.4,100.6]]+[[X0+a,Y0+c,X0+a+8.3,Y0+c+8.3] for a in(0,91.7) for c in(0,91.7)]
q=B['M2']; occ['B'].append([X0+q[0],Y0+q[1],X0+q[0]+q[2],Y0+q[1]+q[3]])
u=json.load(open(S+'/rt/u1_13.json')); fv=[v[1:3] for v in u['vias']]+[v[1:3] for v in b['vias']]
occ['B']+=[[x-.27,y-.27,x+.27,y+.27] for x,y in fv]; occ['F']+=[[x-.27,y-.27,x+.27,y+.27] for x,y in fv]
npos=collections.defaultdict(list)
for r in list(fixed)+list(xf):
    for p in pads[r]:
        if p['net']: npos[p['net']].append((p['x'],p['y']) if r in fixed else xf[r][0]((p['x'],p['y'])))
todo=[r for r in cy if r not in xf and r not in fixed and r not in drop and not r.startswith('MNT')]; todo.sort(key=lambda r:-(cy[r][2]-cy[r][0])*(cy[r][3]-cy[r][1])); un=[];rear=0;far=[]
for r in todo:
    t=[min(npos[p['net']],key=lambda c:0) if len(npos[p['net']])==1 else tuple(sum(z)/len(npos[p['net']]) for z in zip(*npos[p['net']])) for p in pads[r] if p['net'] and 0<len(npos[p['net']])<8]
    t=(sum(a[0] for a in t)/len(t),sum(a[1] for a in t)/len(t)) if t else (X0+50,Y0+50); w,h=cy[r][2]-cy[r][0],cy[r][3]-cy[r][1]; best=None
    for s in 'FB':
        for rot in(0,1):
            W,H=(w,h) if rot==0 else (h,w); near=sorted(((i*.4,j*.4) for i in range(-60,61) for j in range(-60,61)),key=lambda d:d[0]**2+d[1]**2) if not globals().get('NR') else NR; NR=near
            for dx,dy in near:
                d=math.hypot(dx,dy)+(3 if s=='B' else 0)
                if best and d>=best[0]: break
                x,y=t[0]+dx,t[1]+dy; bx=[x-W/2,y-H/2,x+W/2,y+H/2]
                if bx[0]<X0+.6 or bx[1]<Y0+.6 or bx[2]>X0+99.4 or bx[3]>Y0+99.4 or any(I(bx,z,.02) for z in occ[s]): continue
                best=(d,x,y,rot,s,bx); break
    if not best: un.append(r); continue
    d,x,y,rot,s,bx=best; xf[r]=mk(cy[r],(x,y),rot,s!=side[r]); occ[s].append(bx); rear+=s=='B'; far.append(d)
    for p in pads[r]:
        if p['net']: npos[p['net']].append(xf[r][0]((p['x'],p['y'])))
print('small parts',len(todo),'unplaced',un,'on rear',rear,'moved from ideal: median %.1f max %.1f'%(sorted(far)[len(far)//2],max(far)))
# report clashes
R=[(r,)+bb(r) for r in xf]+[(r,cy[r],side[r]) for r in fixed]; bad=[(a[0],c[0]) for i,a in enumerate(R) for c in R[:i] if a[2]==c[2] and I(a[1],c[1],-.05)]; print('courtyard clashes',len(bad),bad[:20])
out=[]
for r in list(fixed)+list(xf):
    for p in pads[r]:
        p=dict(p)
        if r in xf:
            f,fl=xf[r]; p['x'],p['y']=f((p['x'],p['y'])); p['poly']=[list(f(z)) for z in p['poly']] if p['poly'] else p['poly']
            if fl: p['layers']=[5-l for l in p['layers']]; p['side']='B' if p['side']=='F' else 'F'
        out.append(p)
b['pads']=out; b['keep']=[]
for a in(5,95):
    for c in(5,95): b['pads'].append(dict(ref='MNT',num='',net='',x=X0+a,y=Y0+c,drill=6.0,npth=True,poly=None,layers=[],side='F'))
b['org']=[X0,Y0]; json.dump(b,open(f'{S}/rt/b{TAG}.json','w'))
u['vias']=[v for v in u['vias']]; json.dump(u,open(f'{S}/rt/u1_{TAG}.json','w'))
ep=json.load(open(S+'/rt/ep.json')); E=[]
for v in ep:
    r=min((p for p in json.load(open(S+'/rt/bP12.json'))['pads'] if p['net']==v[0] and p['poly'] and p['ref'][0]=='U'),key=lambda p:math.dist((p['x'],p['y']),v[1:3]))['ref'] if 1 else 0
    if r in xf: c=xf[r][0](v[1:3]); E.append([v[0],round(c[0],1),round(c[1],1)])
    else: E.append(v)
json.dump(E,open(f'{S}/rt/ep_{TAG}.json','w')); print('origin',X0,Y0,'parts',len({p['ref'] for p in out}),'dropped',sorted(drop))
