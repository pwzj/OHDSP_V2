"""Terminator grid and part moves -> ours2.json, term.json"""
import json,sys,math
S=sys.argv[1]; o=json.load(open(S+'/ours.json')); c0=143.2;P=1.04
mv={}
L=['A11','A2','A8','A0','A6','A4','BA0','A10','BG0','ACTN','WEN','ODT','CKE'];Rr=['CSN','RASN','A12','CASN','A3','BA1','A1','A5','A9','A7','A13']
ref={p[1].split('/')[-1]:r for r,f in o.items() if r[0]=='R' and any(p[1]=='VTT_DDR' for p in f['pads']) for p in f['pads'] if p[1]!='VTT_DDR'}
vias={}
for side,l in((-1,L),(1,Rr)):
    for k,n in enumerate(l):
        x=round(c0+side*(1+.5*k)*P,3); B=k%2==0; n='DDR_'+n
        if B: vias[n]=(n,x,61.1); mv[ref[n]]=(x,62.55,'n','F')
        else: vias[n]=(n,x,68.65); mv[ref[n]]=(x,67.19,'s','F')
for q,s in(('N',-1),('P',1)): vias['DDR_CLK_'+q]=('DDR_CLK_'+q,round(c0+s*.5*P,3),68.65)
mv['R204']=(c0,67.7,'clk','F')
caps=['C%d'%i for i in range(216,226)]
for i,r in enumerate(caps): mv[r]=(round(c0+(-4.5+2*(i%5))*P+.0-.51,3),65.5 if i<5 else 64.05,'gndE','F')
mv['C226']=(154.1,64.8,'gndE','F'); mv['C227']=(c0+7.6,64.8,'gndE','F')
# chip decoupling clear of the data tracks
mv.update({'C201':(144.74,81.4,90,'F'),'C214':(144.74,83.4,90,'F'),'C203':(154.43,82.6,90,'F'),'C212':(154.43,84.7,90,'F'),'R201':(154.43,78.0,90,'F'),'C202':(154.6,76.0,90,'F'),'C210':(156.15,77.0,90,'F'),'C204':(157.6,76.8,90,'F'),'C207':(147.0,69.5,0,'B'),'R203':(138.2,79.2,180,'F')})
LOOSE=['C206','C208','C431','C433','C434','C205','C213','C215','C209','C207','C432','C435','C437']
json.dump(dict(vias=vias,mv=mv,loose=LOOSE,shave=[p[0] for p in o['U1']['pads'] if 142.2<p[2]<143.4 and 95<p[3]<96.5 or p[3]<94.7 and (141.5<p[2]<142.5 or 144.7<p[2]<145.7)]),open(S+'/term.json','w'))
def place(f,x,y,rot,side):
    th=math.radians(rot-f['r']); c,s=math.cos(th),math.sin(th)
    flip=False
    for p in f['pads']:
        dx,dy=p[2]-f['x'],p[3]-f['y']
        p[2],p[3]=round(x+dx*c+dy*s,4),round(y-dx*s+dy*c,4); p[6]=(p[6]+rot-f['r'])%360
    f['x'],f['y'],f['r']=x,y,rot
rots={}
for r,(x,y,m,sd) in mv.items():
    f=o[r]; f['side']=sd
    if isinstance(m,str):
        best=None
        for rot in(0,90,180,270):
            import copy; g=copy.deepcopy(f); place(g,x,y,rot,sd); nn=[p for p in g['pads'] if p[1]]
            a=[p for p in nn if p[1] in('VTT_DDR','GND') or 'CLK_N' in p[1]]; v=[p for p in nn if 'VTT' in p[1]]; gd=[p for p in nn if p[1]=='GND']; k=[p for p in nn if 'CLK_N' in p[1]]
            ok={'n':lambda:v[0][3]>y+.2,'s':lambda:v[0][3]<y-.2,'clk':lambda:k[0][2]<x-.2,'gndE':lambda:gd[0][2]>x+.2,'gndW':lambda:gd[0][2]<x-.2}[m]()
            if ok: best=rot
        m=best
    place(f,x,y,m,sd); rots[r]=(x,y,m,sd)
json.dump(rots,open(S+'/moves.json','w')); json.dump(o,open(S+'/ours2.json','w'))
