"""DC drop on every rail: python power.py S dump.json  (0.1 mm mesh on real filled copper, 1 oz, 0.2 mm vias with 20 um plating)"""
import sys,json,math,collections,numpy as np; from PIL import Image,ImageDraw; import scipy.sparse as sp; from scipy.sparse.linalg import spsolve; from scipy import ndimage
S,f=sys.argv[1:3]; only=sys.argv[3:] ; b=json.load(open(f)); st=.1; X0,Y0=70,50; W,H=1501,1001; RS=.0172/35*1000/1000*1000/1000  # ohm/sq
RS=1.72e-8/35e-6; G1=1/RS; zc=[0,.155,.62,.83,1.29,1.45]
# rail: (source pads, total A, load selector) ; currents are planning figures, not measurements
R={'VDDCORE':([('L103','2')],2.0,'U1'),'VDDCPU':([('L102','2')],2.0,'U1'),'VDDGPU':([('L104','2')],2.0,'U1'),'VDD_DDR':([('L107','2')],1.2,'U1,U201'),'VTT_DDR':([('U101','44')],.5,'R'),
 'VDDIO':([('L105','2')],.8,'*'),'+1V8':([('L106','2')],.8,'*'),'+3V3':([('L108','2')],1.0,'*'),'+5V':([('JP101','2')],3.0,'U101,U1001'),'+3V3_M2':([('L1301','2')],2.5,'J701'),'+3V3_AUX':([('L1302','2')],.6,'L801,L802,U901,U902,X901,X902'),'VPP_DDR':([('U101','7')],.1,'U201'),'VDDIO_SDCARD':([('U101','2')],.1,'*'),'VDD_EMMC':([('U101','16')],.2,'U603'),'VDDA1V8_AON':([],.05,'*')}
def run(n):
    P=[p for p in b['pads'] if p['net']==n and p['poly']]; src,I,sel=R[n]; s=[p for p in P if (p['ref'],p['num']) in src]
    if not s:
        c=[p for p in P if p['ref'][0]=='L' or p['ref'][:2]=='U1' and len(p['ref'])==5]; s=c[:1] or [max(P,key=lambda p:(max(a[0] for a in p['poly'])-min(a[0] for a in p['poly']))*(max(a[1] for a in p['poly'])-min(a[1] for a in p['poly'])))]
    s0=[(p['ref'],p['num']) for p in s]
    M=np.zeros((6,H,W),bool); q=lambda x,y:((x-X0)/st,(y-Y0)/st)
    im=[Image.new('1',(W,H)) for _ in range(6)]; D=[ImageDraw.Draw(i) for i in im]
    for m,l,p,h in b['fills']:
        if m==n:
            t=Image.new('1',(W,H)); d=ImageDraw.Draw(t); d.polygon([q(*a) for a in p],fill=1); [d.polygon([q(*a) for a in k],fill=0) for k in h]; M[l]|=np.array(t)
    tw=[t for t in b['tracks'] if t[0]==n]
    for p in P:
        for l in p['layers']: D[l].polygon([q(*a) for a in p['poly']],fill=1)
    for l in range(6): M[l]|=np.array(im[l])
    C=M*1.0   # conductance scale per cell: thin tracks get width/pitch
    for t in tw:
        k=max(1,int(math.dist(t[3:5],t[5:7])/st*2)); w=t[2]
        for j in range(k+1):
            x,y=q(t[3]+(t[5]-t[3])*j/k,t[4]+(t[6]-t[4])*j/k); r=max(0,(w/2)/st-.5); xi,yi=int(round(x)),int(round(y)); ri=int(r+.5)
            for a in range(-ri,ri+1):
                for c in range(-ri,ri+1):
                    if a*a+c*c<=r*r+.3 and 0<=yi+c<H and 0<=xi+a<W: C[t[1],yi+c,xi+a]=max(C[t[1],yi+c,xi+a],1)
    idx=-np.ones(C.shape,int); on=C>0; idx[on]=np.arange(on.sum()); N=on.sum(); r_=[];c_=[];g_=[]
    for ax,sl in((1,'y'),(2,'x')):
        A=idx[:,:-1,:] if ax==1 else idx[:,:,:-1]; B=idx[:,1:,:] if ax==1 else idx[:,:,1:]; ok=(A>=0)&(B>=0); r_.append(A[ok]);c_.append(B[ok]);g_.append(np.full(ok.sum(),G1))
    for sy in(1,-1):   # diagonal links only where there is no square link
        A=idx[:,:-1,:-1] if sy==1 else idx[:,1:,:-1]; B=idx[:,1:,1:] if sy==1 else idx[:,:-1,1:]; E=idx[:,:-1,1:] if sy==1 else idx[:,1:,1:]; F=idx[:,1:,:-1] if sy==1 else idx[:,:-1,:-1]; ok=(A>=0)&(B>=0)&(E<0)&(F<0); r_.append(A[ok]);c_.append(B[ok]);g_.append(np.full(ok.sum(),G1*.7))
    V=[]; area=math.pi*.2e-3*20e-6
    for v in b['vias']:
        if v[0]!=n: continue
        x,y=q(v[1],v[2]); x,y=int(round(x)),int(round(y)); L=[l for l in range(6) if idx[l,y,x]>=0]
        for a,c in zip(L,L[1:]): V.append((v[1],v[2],a,c,idx[a,y,x],idx[c,y,x],area/(1.72e-8*(zc[c]-zc[a])*1e-3)))
    for p in P:
        if p['drill']:
            x,y=q(p['x'],p['y']); x,y=int(round(x)),int(round(y)); L=[l for l in range(6) if idx[l,y,x]>=0]
            for a,c in zip(L,L[1:]): r_.append([idx[a,y,x]]);c_.append([idx[c,y,x]]);g_.append([5e3])
    if V: r_.append([v[4] for v in V]);c_.append([v[5] for v in V]);g_.append([v[6] for v in V])
    r_=np.concatenate(r_);c_=np.concatenate(c_);g_=np.concatenate(g_)
    A=sp.coo_matrix((np.r_[-g_,-g_],(np.r_[r_,c_],np.r_[c_,r_])),shape=(N,N)).tocsr(); A=A-sp.diags(np.asarray(A.sum(1)).ravel())
    def cells(p):
        t=Image.new('1',(W,H)); ImageDraw.Draw(t).polygon([q(*a) for a in p['poly']],fill=1); ys,xs=np.nonzero(np.array(t)); l=p['layers'][0]; k=idx[l,ys,xs]; return k[k>=0]
    ld=[p for p in P if p not in s and (sel=='*' and p['ref'][0] not in 'CL' or any(p['ref'].startswith(z) and (z=='R' or p['ref']==z) for z in sel.split(',')))]
    if not ld: ld=[p for p in P if p not in s]
    J=np.zeros(N)
    for p in ld: k=cells(p); J[k]-=I/len(ld)/len(k)
    fix=np.unique(np.concatenate([cells(p) for p in s])); nc,lab=sp.csgraph.connected_components(A,False); good=np.isin(lab,np.unique(lab[fix])); fr=np.ones(N,bool);fr[fix]=False; fr&=good
    v=np.zeros(N); v[fr]=spsolve(A[fr][:,fr].tocsc(),J[fr]); worst=min(ld,key=lambda p:v[cells(p)].mean())
    iv=sorted(((abs(v[a]-v[c])*g,round(x,1),round(y,1),i,j) for x,y,i,j,a,c,g in V),reverse=True)[:3]
    # hottest copper: current density (A per mm) from cell gradients
    vv=np.full(C.shape,np.nan); vv[on]=v; gx=np.abs(np.diff(vv,axis=2))*G1/st; gy=np.abs(np.diff(vv,axis=1))*G1/st; gx=np.nan_to_num(gx); k=np.unravel_index(gx.argmax(),gx.shape); gy=np.nan_to_num(gy); m=np.unravel_index(gy.argmax(),gy.shape); k,mx=(k,gx.max()) if gx.max()>gy.max() else (m,gy.max())
    print(f"{n:13s} {I:4.1f} A from {s0}: drop {-v[cells(worst)].mean()*1e3:6.1f} mV at {worst['ref']}.{worst['num']}; via peak {', '.join('%.2fA@%s,%s'%q[:3] for q in iv)}; copper peak {mx:.0f} A/mm L{k[0]} @{X0+k[2]*st:.1f},{Y0+k[1]*st:.1f}",'' if good.all() else 'islands')
for n in (only or R):
    try: run(n)
    except Exception as e: print(n,'ERR',repr(e)[:150])
