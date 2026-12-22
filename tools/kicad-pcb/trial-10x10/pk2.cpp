// rectangle packing by annealing: fixed cluster (movable as one) + blocks, two sides
#include <bits/stdc++.h>
using namespace std; typedef double D;
struct B{string n;D w,h;int side/*0 F,1 B,2 both,3 either(SMT)*/;int edge/*0 free,1 right,2 any edge,3 M2 rear any*/;D pull;int trio;D x,y;int r,s;};
mt19937 g; D U(){return uniform_real_distribution<D>(0,1)(g);}
D W=100,H=100,GAP=.5; vector<array<D,5>> T; D tx,ty; vector<B> b; D U1x=80,U1y=46,RJx=0,RJy=0;
D ov(D a,D c,D w,D h,D x,D y,D w2,D h2){D p=min(a+w,x+w2)-max(a,x)+GAP,q=min(c+h,y+h2)-max(c,y)+GAP;return p>0&&q>0?p*q+.3*min(p,q):0;}
void dim(const B&q,D&w,D&h){w=q.r&1?q.h:q.w;h=q.r&1?q.w:q.h;}
void snap(B&q){D w,h;dim(q,w,h);if(q.edge==1){q.r=0;dim(q,w,h);q.x=W-w;}
 else if(q.edge==2){D d[4]={q.x,W-q.x-w,q.y,H-q.y-h};int k=min_element(d,d+4)-d; if(q.n[0]!='J'||q.n=="J601"||q.n=="J901"){} if(k<2){if(!(q.r&1))q.r=1;dim(q,w,h);q.x=k?W-w:0;}else{if(q.r&1)q.r=0;dim(q,w,h);q.y=k==3?H-h:0;}}
 q.x=min(max(q.x,0.),W-w);q.y=min(max(q.y,0.),H-h);}
bool cs(int a,int c){return a==2||c==2||a==c;}
bool tall(const B&q){return q.s==2||q.n=="inp"||q.n.substr(0,2)=="SW"||q.n=="J501";}
int HI=-1;void hat(D&x,D&y,D&w,D&h){B&q=b[HI];D bw,bh;dim(q,bw,bh);if(q.r&1){h=65;w=54;y=q.y+bh/2-32.5;x=q.r==1?q.x-w:q.x+bw;}else{w=65;h=54;x=q.x+bw/2-32.5;y=q.r==0?q.y-h:q.y+bh;}}
D hatov(int i){if(HI<0||i==HI||!tall(b[i]))return 0;D x,y,w,h,a,c;hat(x,y,w,h);dim(b[i],a,c);return ov(b[i].x,b[i].y,a,c,x,y,w,h);}
D one(int i){B&q=b[i];D w,h,e=0;dim(q,w,h);for(auto&t:T)if(cs(q.s,(int)t[4]))e+=ov(q.x,q.y,w,h,t[0]+tx,t[1]+ty,t[2],t[3]);
 for(int c=0;c<4;c++){D cx=c&1?W-8.3:0,cy=c&2?H-8.3:0;e+=ov(q.x,q.y,w,h,cx,cy,8.3,8.3);}
 for(int j=0;j<(int)b.size();j++)if(j!=i&&cs(q.s,b[j].s)){D w2,h2;dim(b[j],w2,h2);e+=ov(q.x,q.y,w,h,b[j].x,b[j].y,w2,h2);} if(i==HI){for(int j=0;j<(int)b.size();j++)e+=hatov(j);}else e+=hatov(i);return e;}
D soft(int i){B&q=b[i];D w,h;dim(q,w,h);if(q.pull<=0)return 0;D z=q.pull*hypot(q.x+w/2-(U1x+tx),q.y+h/2-(U1y+ty));if(q.n=="phy"){static int J=-1;if(J<0)for(int k=0;k<(int)b.size();k++)if(b[k].n=="J801")J=k;z+=.8*hypot(q.x+w/2-b[J].x,q.y+h/2-b[J].y-8.8);}return z;}
D trioE(){D e=0;for(auto&t:T){for(int c=0;c<4;c++){D cx=c&1?W-8.3:0,cy=c&2?H-8.3:0;e+=ov(t[0]+tx,t[1]+ty,t[2],t[3],cx,cy,8.3,8.3);} }return e;}
D tot(D&s){D e=0;s=0;for(int i=0;i<(int)b.size();i++){D a=one(i),k=0;for(auto&t:T){B&q=b[i];if(!cs(q.s,(int)t[4]))continue;D w,h;dim(q,w,h);k+=ov(q.x,q.y,w,h,t[0]+tx,t[1]+ty,t[2],t[3]);}
  B&q=b[i];D w,h;dim(q,w,h);D m=0;for(int c=0;c<4;c++){D cx=c&1?W-8.3:0,cy=c&2?H-8.3:0;m+=ov(q.x,q.y,w,h,cx,cy,8.3,8.3);} e+=k+m+(a-k-m)/2;s+=soft(i);}return e+trioE();}
int main(int c,char**v){ // blocks file, seed, iterations, gap
 ifstream f(v[1]);g.seed(atoi(v[2]));long N=atol(v[3]);GAP=atof(v[4]);string k;D bx0=1e9,by0=1e9,bx1=-1e9,by1=-1e9;
 while(f>>k){if(k=="W"){f>>W>>H;}else if(k=="T"){array<D,5>t;for(auto&z:t)f>>z;T.push_back(t);bx0=min(bx0,t[0]);by0=min(by0,t[1]);bx1=max(bx1,t[0]+t[2]);by1=max(by1,t[1]+t[3]);}
  else{B q;f>>q.n>>q.w>>q.h>>q.side>>q.edge>>q.pull;q.s=q.side==3?0:q.side;q.r=0;q.x=U()*W;q.y=U()*H;if(q.n=="J1101"&&!getenv("NOHAT"))HI=b.size();b.push_back(q);}}
 D lx=-bx0,hx=W-bx1,ly=-by0,hy=H-by1;tx=lx+U()*(hx-lx);ty=ly+U()*(hy-ly);for(auto&q:b)snap(q);
 D best=1e18,bs=0;vector<B>bb;D btx=0,bty=0;D s,e=tot(s);
 for(long n=0;n<N;n++){D t=60*pow(.0008,(D)n/N);D z=U();
  if(z<.03){D ox=tx,oy=ty,s2;tx=min(max(tx+(U()-.5)*8,lx),hx);ty=min(max(ty+(U()-.5)*8,ly),hy);D e2=tot(s2);if(e2+s2<e+s||U()<exp((e+s-e2-s2)/t)){e=e2;s=s2;}else{tx=ox;ty=oy;}}
  else{int i=U()*b.size(),j=-1;B o=b[i],o2;D a,sa;
   if(z<.25){j=U()*b.size();if(j==i||i==HI||j==HI)continue;o2=b[j];a=one(i)+one(j);{D w,h,w2,h2;dim(o,w,h);dim(o2,w2,h2);if(cs(o.s,o2.s))a-=ov(o.x,o.y,w,h,o2.x,o2.y,w2,h2);}sa=soft(i)+soft(j);swap(b[i].x,b[j].x);swap(b[i].y,b[j].y);swap(b[i].r,b[j].r);if(b[i].side==3&&b[j].side==3)swap(b[i].s,b[j].s);snap(b[i]);snap(b[j]);D a2=one(i)+one(j);D w,h,w2,h2;dim(b[i],w,h);dim(b[j],w2,h2);if(cs(b[i].s,b[j].s))a2-=ov(b[i].x,b[i].y,w,h,b[j].x,b[j].y,w2,h2);D s2=soft(i)+soft(j);D d=a2+s2-a-sa;if(d<0||U()<exp(-d/t)){e+=a2-a;s+=s2-sa;}else{b[i]=o;b[j]=o2;}}
   else{a=one(i);sa=soft(i);D m=n>N*.6?6:40;if(z<.4){D w,h,w2,h2;dim(b[i],w,h);b[i].r=(b[i].r+1+2*(i==HI&&U()<.3))%4;dim(b[i],w2,h2);b[i].x+=(w-w2)/2;b[i].y+=(h-h2)/2;}else if(z<.5){b[i].x=U()*W;b[i].y=U()*H;if(b[i].side==3)b[i].s=U()<.5;}else{b[i].x+=(U()-.5)*m*U();b[i].y+=(U()-.5)*m*U();}snap(b[i]);D a2=one(i),s2=soft(i),d=a2+s2-a-sa;if(d<0||U()<exp(-d/t)){e+=a2-a;s+=s2-sa;}else b[i]=o;}}
  if(e+s<best){best=e+s;bs=s;bb=b;btx=tx;bty=ty;}}
 b=bb;tx=btx;ty=bty;e=tot(s);printf("E %.2f %.2f T %.2f %.2f\n",e,s,tx,ty);for(auto&q:b){D w,h;dim(q,w,h);printf("%s %.2f %.2f %.2f %.2f %d %d\n",q.n.c_str(),q.x,q.y,w,h,q.s,q.r);}}
