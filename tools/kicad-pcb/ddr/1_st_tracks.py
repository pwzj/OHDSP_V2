# text-parse EV1 DDR copper -> json in our board coordinates
import re,json,sys,math,collections
S=sys.argv[1]; t=open('Temp/MB1936E/Altium_Designer/KiCad/MB1936.kicad_pcb',encoding='utf8').read()
nn=dict(re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',t))
def net(b):
    m=re.search(r'\n\t\t\(net (?:(\d+)|"([^"]*)")',b); return (nn.get(m[1],m[1]) if m[1] else m[2]) if m else ''
def xy(b,k):
    m=re.search(r'\(%s ([\d.-]+) ([\d.-]+)\)'%k,b); return (float(m[1]),float(m[2])) if m else None
e=json.load(open(S+'/ev1.json'));o=json.load(open(S+'/ours.json'))
A={p[0]:p for p in e['U27']['pads']};B={p[0]:p for p in o['U1']['pads']}
a1,a2,b1,b2=A['A1'],A['A22'],B['A1'],B['A22']
th=math.atan2(b2[3]-b1[3],b2[2]-b1[2])-math.atan2(a2[3]-a1[3],a2[2]-a1[2]);c,s=round(math.cos(th)),round(math.sin(th))
T=lambda p:(round(b1[2]+c*(p[0]-a1[2])-s*(p[1]-a1[3]),4),round(b1[3]+s*(p[0]-a1[2])+c*(p[1]-a1[3]),4))
out=[]
for m in re.finditer(r'\n\t\((segment|arc|via)\n(.*?)\n\t\)',t,re.S):
    k,b=m[1],m[0]; n=net(b)
    if not ('DDR' in n or n=='GND'): continue
    d=dict(k=k,net=n)
    if k=='via': d.update(at=T(xy(b,'at')),size=float(re.search(r'\(size ([\d.]+)',b)[1]),drill=float(re.search(r'\(drill ([\d.]+)',b)[1]),layers=re.search(r'\(layers ([^)]*)',b)[1])
    else:
        d.update(start=T(xy(b,'start')),end=T(xy(b,'end')),w=float(re.search(r'\(width ([\d.]+)',b)[1]),layer=re.search(r'\(layer "([^"]+)',b)[1])
        if k=='arc': d['mid']=T(xy(b,'mid'))
    out.append(d)
json.dump(out,open(S+'/evall.json','w'))
L=collections.defaultdict(lambda:collections.Counter())
for d in out:
    n=d['net']
    if d['k']=='via': L[n]['via%s/%s'%(d['size'],d['drill'])]+=1
    else: L[n][d['layer']]+=math.dist(d['start'],d['end']); L[n]['w%s'%d['w']]+=1; L[n][d['k']]+=1
for n in sorted(L): print(n,{k:round(v,2) for k,v in L[n].items()})
print('xform check', [(q,T((dict((p[0],p) for p in e['U29']['pads'])[q][2:4])),[p[2:4] for p in o['U201']['pads'] if p[0]==q]) for q in('A1','T9')])
