import sys,json,math; S=sys.argv[1]; sys.path.insert(0,S+'/rt'); from lib import *
b=json.load(open(S+'/rt/b.json')); al={}
for p,n in PAIRS: al[n]=p
I=In(b,al); I.board()
P=b['pads']; f=lambda r,n:next(p for p in P if p['ref']==r and p['num']==n)
def mid(pr,A,B,off,l=0):
    a,c=f(*A),f(*B); x,y=(a['x']+c['x'])/2+off[0],(a['y']+c['y'])/2+off[1]; return I.circ(pr,1<<l,x,y,.16),(a,c,x,y)
J=[]
def pair(k,A1,B1,o1,A2,B2,o2,w,g): # A=P pad, B=N pad
    pr=PAIRS[k][0]; m1,e1=mid(pr,A1,B1,o1); m2,e2=mid(pr,A2,B2,o2); I.task('S',len(J),pr,w+g/2,.25,0,[1,0,0,0,0,0],[m1,m2]); J.append((k,w,g,e1,e2))
for i,(pp,pn,jp,jn) in enumerate((('1','2','1','2'),('4','5','3','4'),('6','7','7','8'),('9','10','9','10'))): pair(i,('U801',pp),('U801',pn),(1.0,0),('J801',jp),('J801',jn),(-2.6,0),.12,.2)
pair(4,('U1','AA20'),('U1','AB20'),(1.3,-.4),('J701','41'),('J701','43'),(-1.5,0),.14,.15)
pair(6,('U1','AA19'),('U1','AB19'),(1.3,-.4),('C701','1'),('C702','1'),(-1.0,0),.14,.15)
pair(5,('C701','2'),('C702','2'),(.7,0),('J701','35'),('J701','37'),(-1.2,0),.14,.15)

pair(8,('U702','11'),('U702','10'),(-.8,0),('R706','1'),('R707','1'),(.9,0),.14,.15)
def raw(k,A1,B1,x1,y1,A2,B2,x2,y2,w,g,l):
    pr=PAIRS[k][0]; m1=I.circ(pr,1<<l,x1,y1,.16);m2=I.circ(pr,1<<l,x2,y2,.16); lc=[0]*6; lc[l]=1
    I.task('S',len(J),pr,w+g/2,.25,0,lc,[m1,m2]); J.append((k,w,g,(f(*A1),f(*B1),x1,y1),(f(*A2),f(*B2),x2,y2)))
raw(9,('U1','AA16'),('U1','AB16'),152.0,101.0,('U1002','1'),('U1002','3'),195.4,65.4,.14,.15,0)
raw(10,('U1','W17'),('U1','Y17'),152.6,100.8,('U1003','1'),('U1003','3'),210.2,80.0,.14,.15,5)
raw(7,('R710','2'),('R711','2'),160.6,90.6,('J701','47'),('J701','49'),162.3,79.5,.14,.15,5)
e,out=I.run(S,'s1',25,40); print(e)
for n,(ok,p,_) in out.items(): print(PAIRS[J[n][0]][0],ok,[len(q)*.1 for q in p])
json.dump([(J[n][0],J[n][1],J[n][2],[(q['ref'],q['num'],q['x'],q['y']) for q in J[n][3][:2]+J[n][4][:2]],out[n][1]) for n in out if out[n][0]],open(S+'/rt/pairs.json','w'))
