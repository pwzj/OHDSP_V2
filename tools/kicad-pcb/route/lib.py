import json,math,re,collections,subprocess,sys
R=None
RAIL2=['VDDIO','VDD_DDR','+1V8','VTT_DDR','+5V','VDDCORE','VDDCPU','VDDGPU','+3V3_AUX','+3V3_M2','VIN_DC','VDDIO_SDCARD','VDD_EMMC','+3V3','/Pi_Header/PI_3V3','VPP_DDR','VREF_DDR','VDDA1V8_AON']
PLANE=['GND']+RAIL2
PAIRS=[(a+'P'+(')' if '(' in a else ''),a+'N'+(')' if '(' in a else '')) for a in('/Ethernet/MDI0_','/Ethernet/MDI1_','/Ethernet/MDI2_','/Ethernet/MDI3_','/PCIe_M2/PCIE_RX','/PCIe_M2/PCIE_TX','Net-(U1E-COMBOPHY_TX1','/PCIe_M2/M2_REFCLK_','/PCIe_M2/CLK0_')]+[('USBH_DP','USBH_DM'),('USB3DR_DP','USB3DR_DM')]
class In:
    def __init__(s,b,alias={},step=.1):
        s.b=b;s.n={};s.L=[];s.k=0;s.alias=alias;s.pi={}
        s.L.append('G 70 50 1501 1001 %g'%step)
        s.box(70,50,220,150)
    def net(s,n):
        n=s.alias.get(n,n); return s.n.setdefault(n,len(s.n)+1)
    def box(s,a,b,c,d):
        t=.45
        for r in((a-1,b-1,c+1,b+t),(a-1,d-t,c+1,d+1),(a-1,b-1,a+t,d+1),(c-t,b-1,c+1,d+1)): s.poly(-5,63,[(r[0],r[1]),(r[2],r[1]),(r[2],r[3]),(r[0],r[3])])
    def poly(s,net,mask,p,grow=0,tht=0,pad=0,c=None):
        c=c or (sum(q[0] for q in p)/len(p),sum(q[1] for q in p)/len(p))
        s.L.append('P %d %d %d %g %d %.4f %.4f %d '%(net,mask,tht,grow,pad,c[0],c[1],len(p))+' '.join('%.4f %.4f'%tuple(q) for q in p))
        if pad: s.k+=1; return s.k-1
    def board(s,skipnc=()):
        for i,p in enumerate(s.b['pads']):
            nc=not p['net'] or p['net'].startswith('unconn')
            if p['drill']:
                s.L.append('H %.4f %.4f %.4f'%(p['x'],p['y'],p['drill']/2))
            if p['npth']:
                r=p['drill']/2; s.poly(-3,63,[(p['x']+(r+.155)*math.cos(t*math.pi/8),p['y']+(r+.155)*math.sin(t*math.pi/8)) for t in range(16)]); continue
            if not p['poly'] or not p['layers']: continue
            if nc and p['ref'] in skipnc: continue
            m=sum(1<<l for l in p['layers']); s.pi[i]=s.poly(-100-i if nc else s.net(p['net']),m,p['poly'],0,int(p['drill']>0),1,(p['x'],p['y']))
        for n,l,w,a,b,c,d in s.b['tracks']: s.L.append('C %d %d %.4f %.4f %.4f %.4f %.4f'%(s.net(n),l,w/2,a,b,c,d))
        for v in s.b['vias']: s.L.append('V %d %.4f %.4f'%(s.net(v[0]),v[1],v[2]))
        for a,b,c,d,nt,nv in s.b['keep']:
            if nt: s.poly(-6,63,[(a,b),(c,b),(c,d),(a,d)],-.1)
    def pad(s,net,mask,p): return s.poly(s.net(net),mask,p,0,1,1)
    def circ(s,net,mask,x,y,r): return s.pad(net,mask,[(x+r*math.cos(t*math.pi/4+.39),y+r*math.sin(t*math.pi/4+.39)) for t in range(8)])
    def task(s,ty,name,net,hw,prox,vc,lc,pd): s.L.append('T %s %d %d %g %g %g %s %d %s'%(ty,name,s.net(net),hw,prox,vc,' '.join('%g'%c for c in lc),len(pd),' '.join(map(str,pd))))
    def run(s,S,tag,it,tmax,t2=5):
        open(f'{S}/rt/{tag}.in','w').write('\n'.join(s.L)+'\n')
        r=subprocess.run([f'{S}/rt/router.exe',f'{S}/rt/{tag}.in',f'{S}/rt/{tag}.out',str(it),str(tmax),str(t2)],capture_output=True,text=True); 
        if r.returncode: print('ROUTER FAILED',r.returncode)
        return r.stderr,parse(f'{S}/rt/{tag}.out')
def parse(f):
    out={};L=open(f).read().split('\n');i=0
    while i<len(L) and L[i]:
        _,name,net,ok,n,w=L[i].split(); P=[]
        for k in range(int(n)):
            q=L[i+1+k].split()[1:]; P.append([(int(q[j]),float(q[j+1]),float(q[j+2])) for j in range(0,len(q),3)])
        out[int(name)]=(int(ok),P,float(w)); i+=1+int(n)
    return out
def simp(P):
    """path -> segments [(l,a,b)] and vias"""
    seg=[];via=[];i=0
    while i<len(P)-1:
        if P[i][0]!=P[i+1][0]: via.append(P[i][1:]); i+=1; continue
        j=i+1; d=(round(P[j][1]-P[i][1],3),round(P[j][2]-P[i][2],3))
        while j+1<len(P) and P[j+1][0]==P[i][0] and (round(P[j+1][1]-P[j][1],3),round(P[j+1][2]-P[j][2],3))==d: j+=1
        seg.append((P[i][0],P[i][1:],P[j][1:])); i=j
    return seg,via
def touched(b,nets):
    """pad indexes already joined by a track or via of the same net"""
    by=collections.defaultdict(list)
    for n,l,w,x1,y1,x2,y2 in b['tracks']: by[n]+=[(l,x1,y1),(l,x2,y2)]
    r=set()
    for i,p in enumerate(b['pads']):
        for l,x,y in by.get(p['net'],[]):
            if l in p['layers'] and math.hypot(x-p['x'],y-p['y'])<.12: r.add(i);break
    return r

def offset(seg,d):
    """offset an octilinear polyline [(x,y)...] by d to the left, mitred"""
    n=[];o=[]
    for a,b in zip(seg,seg[1:]): L=math.dist(a,b); n.append((-(b[1]-a[1])/L,(b[0]-a[0])/L))
    o.append((seg[0][0]+d*n[0][0],seg[0][1]+d*n[0][1]))
    for i in range(1,len(seg)-1):
        a,b=n[i-1],n[i]; k=1+a[0]*b[0]+a[1]*b[1]; o.append((seg[i][0]+d*(a[0]+b[0])/k,seg[i][1]+d*(a[1]+b[1])/k))
    o.append((seg[-1][0]+d*n[-1][0],seg[-1][1]+d*n[-1][1])); return o
def pairtracks(S):
    T=[];E=[]
    for k,w,g,ends,paths in json.load(open(S+'/rt/pairs.json')):
        seg,_=simp([tuple(q) for q in paths[0]])
        if not seg: continue
        l=seg[0][0]; pl=[seg[0][1]]+[s[2] for s in seg]; d=(w+g)/2
        A=offset(pl,d);B=offset(pl,-d); P1,N1,P2,N2=ends
        if math.dist(pl[0],P1[2:4])+math.dist(pl[0],N1[2:4])>math.dist(pl[-1],P1[2:4])+math.dist(pl[-1],N1[2:4]): P1,N1,P2,N2=P2,N2,P1,N1
        s=lambda X,Y:math.dist(X[0],P1[2:4])+math.dist(Y[0],N1[2:4]); e=lambda X,Y:math.dist(X[-1],P2[2:4])+math.dist(Y[-1],N2[2:4])
        if s(A,B)+e(A,B)>s(B,A)+e(B,A): A,B=B,A
        if k==4 and A[-1][1]<B[-1][1]: A,B=B,A   # PCIe RX: P passes under N at the processor so both ends are planar
        for n,Q in zip(PAIRS[k],(A,B)):
            T+=[[n,l,w,*a,*b] for a,b in zip(Q,Q[1:])]; E.append((n,l,w,Q))
    return T,E
