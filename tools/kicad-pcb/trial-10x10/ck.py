import sys,json; S=sys.argv[1]; from itertools import combinations
sys.path.insert(0,S+'/sm'); import pk; T,_=pk.trio()
def load(f):
    L=open(f).read().split('\n'); h=L[0].split(); tx,ty=float(h[4]),float(h[5]); return tx,ty,[(q[0],*map(float,q[1:5]),int(q[5]),int(q[6])) for q in (l.split() for l in L[1:] if l)]
def check(f):
    tx,ty,B=load(f); R=[(n,x,y,w,h,s) for n,x,y,w,h,s,r in B]; X=[('fixed',t[0]+tx,t[1]+ty,t[2],t[3],t[4]) for t in T]; M=[('mount',a,c,8.3,8.3,2) for a in(0,91.7) for c in(0,91.7)]
    bad=[];ga=9
    for a,b in list(combinations(R,2))+[(a,b) for a in R+M for b in X]+[(a,b) for a in R for b in M]:
        if a[5]!=2 and b[5]!=2 and a[5]!=b[5]: continue
        px=max(a[1]-b[1]-b[3],b[1]-a[1]-a[3]); py=max(a[2]-b[2]-b[4],b[2]-a[2]-a[4]); g=max(px,py); ga=min(ga,g)
        if g<0: bad.append((a[0],b[0],round(g,2)))
    return bad,ga,sum(w*h for n,x,y,w,h,s,r in B if s!=1)+sum(t[2]*t[3] for t in T if t[4]==0),[n for n,x,y,w,h,s,r in B if x<0 or y<0 or x+w>100.01 or y+h>100.01]
if __name__=='__main__':
    for f in sys.argv[2:]: b,g,a,o=check(f); print(f.split('/')[-1],'overlaps',b[:6],'smallest gap %.2f'%g,'front blocks %.0f mm2'%a,'outside',o)
