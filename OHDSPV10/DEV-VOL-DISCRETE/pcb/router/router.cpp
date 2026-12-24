// Grid maze router with negotiated congestion, from the Streamer (tools/kicad-pcb/route). Up to 6 layers, any-angle-45. Units mm. Text in, text out.
#include <windows.h>
#undef min
#undef max
#include <malloc.h>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <queue>
#include <string>
#include <cstring>
#include <algorithm>
#include <cstdint>
#include <ctime>
using namespace std; typedef uint32_t u32;
int NX,NY; double X0,Y0,ST; const int L=6; const double VR=.3,VH=.15,CL=.15;   // via radius, hole radius, clearance: this board uses 0.6/0.3 mm vias and 0.15 mm gaps
int A; struct Cell{uint16_t d1,d2;int16_t n1;uint8_t o;uint8_t pad;int s;float h;}; Cell*CE;
#define ACC(N,T,F) struct N##_{inline T&operator[](size_t i)const{return CE[i].F;}} N;
ACC(d1,uint16_t,d1) ACC(d2,uint16_t,d2) ACC(n1,int16_t,n1) ACC(occT,uint8_t,o) ACC(sT,int,s) ACC(hT,float,h)
vector<uint8_t> noVia; vector<uint16_t> hd; vector<int16_t> vo,rs; // hd: distance to nearest hole edge
const double U=.005,CAP=.9;
inline int id(int l,int x,int y){return l*A+y*NX+x;}
void put(int c,int net,double d){ uint16_t v=d<0?0:(uint16_t)((d+2e-4)/U); 
  if(n1[c]==net){ if(v<d1[c]) d1[c]=v; } else if(v<d1[c]){ d2[c]=d1[c]; d1[c]=v; n1[c]=net; } else if(v<d2[c]) d2[c]=v; }
inline double fd(int c,int net){ return (n1[c]==net?d2[c]:d1[c])*U; }
double segd(double px,double py,double ax,double ay,double bx,double by){double dx=bx-ax,dy=by-ay,l=dx*dx+dy*dy,t=l>0?((px-ax)*dx+(py-ay)*dy)/l:0;t=max(0.,min(1.,t));return hypot(px-ax-t*dx,py-ay-t*dy);}
struct Pt{double x,y;};
double polyd(double x,double y,const vector<Pt>&p){bool in=false;double d=1e9;int n=p.size();for(int i=0,j=n-1;i<n;j=i++){d=min(d,segd(x,y,p[j].x,p[j].y,p[i].x,p[i].y));if((p[i].y>y)!=(p[j].y>y)&&x<(p[j].x-p[i].x)*(y-p[i].y)/(p[j].y-p[i].y)+p[i].x)in=!in;}return in?0:d;}
template<class F> void box(double a,double b,double c,double d,double m,F f){int x0=max(0,(int)floor((a-m-X0)/ST)),x1=min(NX-1,(int)ceil((c+m-X0)/ST)),y0=max(0,(int)floor((b-m-Y0)/ST)),y1=min(NY-1,(int)ceil((d+m-Y0)/ST));for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++)f(x,y,X0+x*ST,Y0+y*ST);}
void fPoly(int net,int mask,const vector<Pt>&p,double grow){double a=1e9,b=1e9,c=-1e9,d=-1e9;for(auto&q:p){a=min(a,q.x);b=min(b,q.y);c=max(c,q.x);d=max(d,q.y);}box(a,b,c,d,CAP+grow,[&](int x,int y,double X,double Y){double e=polyd(X,Y,p)-grow;if(e<CAP)for(int l=0;l<L;l++)if(mask>>l&1)put(id(l,x,y),net,e);});}
void fCap(int net,int l,double hw,double ax,double ay,double bx,double by){box(min(ax,bx),min(ay,by),max(ax,bx),max(ay,by),CAP+hw,[&](int x,int y,double X,double Y){double e=segd(X,Y,ax,ay,bx,by)-hw;if(e<CAP)put(id(l,x,y),net,e);});}
void fHole(double X1,double Y1,double r){box(X1,Y1,X1,Y1,CAP+r,[&](int x,int y,double X,double Y){double e=hypot(X-X1,Y-Y1)-r;if(e<CAP){int c=y*NX+x;uint16_t v=e<0?0:(uint16_t)((e+2e-4)/U);if(v<hd[c])hd[c]=v;}});}
void fVia(int net,double x,double y){box(x,y,x,y,VR,[&](int a,int b,double X,double Y){if(hypot(X-x,Y-y)<VR-.05)vo[b*NX+a]=net;});for(int l=0;l<L;l++)fCap(net,l,VR,x,y,x,y);fHole(x,y,VH);}
struct Pad{int net,mask;vector<Pt>p;double x,y;bool tht;vector<int>cells;};
vector<Pad> pads;
struct Task{char type;int net;double hw;double lc[6];double vc;vector<int>pd;vector<vector<int>>paths;vector<int>paintT,paintV,paintH,viaC;bool ok=true;int name;double prox;int fails=0;bool wide=false,share=false;};
vector<Task> T;
inline u32 tk(int n){u32 z=(u32)n+0x9E3779B9u;z=(z^(z>>16))*0x85EBCA6Bu;z=(z^(z>>13))*0xC2B2AE35u;return z^(z>>16);}
vector<uint8_t> occV,occH; vector<int> sV;
inline int oT(int c,int net){int o=occT[c];return o&&(u32)sT[c]!=(u32)o*tk(net)?o:0;}
vector<int16_t> dvN;vector<uint8_t> dvC;
inline bool own(int b,int net){return dvC[b]&&dvN[b]==net;}
inline int oV(int b,int net){int o=occV[b];return (o&&(u32)sV[b]!=(u32)o*tk(net)?o:0)+(own(b,net)?0:occH[b]);} vector<float> hV; // dynamic occupancy
const int NTM=8;int NT=8; struct Node{float g;int par;u32 st,goal;};
#define NAC(N,T,F) struct N##_{Node*p;inline T&operator[](size_t i)const{return p[i].F;}};
NAC(cg,float,g) NAC(cp,int,par) NAC(cs,u32,st) NAC(cq,u32,goal)
struct Ctx{cg_ g;cp_ par;cs_ st;cq_ goalS;u32 stamp=0,gstamp=0;long expanded=0;}; Ctx CX[NTM];
double HW=1.15; int MARG=1000000; double DP=0; int DR[6]={0,0,2,1,0,1};
vector<u32> ps; u32 pst=0;
double pres=1;
inline bool atVia(int b,int net){return vo[b]==net&&hd[b]==0;}
bool viaFix(int x,int y,int net){int c=y*NX+x;if(noVia[c]||hd[c]*U<.25+VH-.0005)return false;for(int l=0;l<L;l++)if(fd(l*A+c,net)<VR+CL-.0005)return false;return true;}
struct Ring{vector<pair<int,int>>o;}; vector<pair<int,int>> disc(double r){vector<pair<int,int>>v;int k=ceil(r/ST);for(int y=-k;y<=k;y++)for(int x=-k;x<=k;x++)if(hypot(x,y)*ST<r-1e-6)v.push_back({x,y});return v;}
vector<pair<int,int>> dTT,dVT,dTV,dVV; // paint discs
int occWide(int c,int l,double hw,int net){ if(n1[l*A+c]==net&&d1[l*A+c]==0)return 0; if(hw<.0501) return oT(l*A+c,net); int k=(int)ceil((hw-.05)/ST-1e-6); int m=0;int x=c%NX,y=c/NX; static const int dx[8]={1,1,0,-1,-1,-1,0,1},dy[8]={0,1,1,1,0,-1,-1,-1}; m=oT(l*A+c,net); for(int r=1;r<=k;r++)for(int i=0;i<8;i++){int a=x+dx[i]*r,b=y+dy[i]*r;if(i&1){a=x+dx[i]*max(1,(int)round(r*.707));b=y+dy[i]*max(1,(int)round(r*.707));}if(a<0||b<0||a>=NX||b>=NY)continue;m=max(m,oT(l*A+b*NX+a,net));}return m;}
struct Q{float f;int c;bool operator<(const Q&o)const{return f>o.f;}};
// route one connection from set S (cells) to goals (stamped). viaGoal: any legal via location ends the search
bool search(Ctx&K,Task&t,const vector<int>&S,int gx0,int gy0,int gx1,int gy1,bool viaGoal,vector<int>&path,double maxg,bool hard){
  auto&g=K.g;auto&par=K.par;auto&st=K.st;auto&goalS=K.goalS;u32 stamp=++K.stamp,gstamp=K.gstamp;const int TT=L*A;priority_queue<Q>q; double mn=1e9;for(int l=0;l<L;l++)if(t.lc[l]>0)mn=min(mn,t.lc[l]);
  auto H=[&](int c){if(viaGoal||c==TT)return 0.f;int x=c%A%NX,y=c%A/NX;int dx=max(0,max(gx0-x,x-gx1)),dy=max(0,max(gy0-y,y-gy1));return (float)(mn*(max(dx,dy)+.4142*min(dx,dy))*HW);};
  for(int c:S)if(t.lc[c/A]>0){g[c]=0;par[c]=-1;st[c]=stamp;q.push({H(c),c});}
  static const int dx[8]={1,1,0,-1,-1,-1,0,1},dy[8]={0,1,1,1,0,-1,-1,-1};
  double need=t.hw+CL-.0005; long n=0; int wx0=gx0,wx1=gx1,wy0=gy0,wy1=gy1;if(viaGoal){wx0=wy0=1<<29;wx1=wy1=-1;}for(int c:S){int x=c%A%NX,y=c%A/NX;wx0=min(wx0,x);wx1=max(wx1,x);wy0=min(wy0,y);wy1=max(wy1,y);}
  int mg=viaGoal?30:t.wide?2000:MARG;wx0-=mg;wy0-=mg;wx1+=mg;wy1+=mg;
  while(!q.empty()){Q e=q.top();q.pop();int c=e.c;float gc=g[c];if(e.f>gc+H(c)+1e-3)continue;K.expanded++;if(++n>(hard?1500000:6000000))return false;
    if(c==TT){path.clear();for(int k=par[TT];k!=-1;k=par[k])path.push_back(k);reverse(path.begin(),path.end());int e=path.back(),b=e%A;if(vo[b]!=t.net)path.push_back(((e/A==0)?5:0)*A+b);return true;}
    int l=c/A,b=c%A,x=b%NX,y=b/NX;
    if(!viaGoal&&goalS[c]==gstamp){path.clear();for(int k=c;k!=-1;k=par[k])path.push_back(k);reverse(path.begin(),path.end());return true;}
    if(viaGoal&&par[c]!=-1){bool own=vo[b]==t.net; if(own||((rs[b]==-9||rs[b]==t.net)&&viaFix(x,y,t.net)&&(!hard||oV(b,t.net)==0))){float ng=gc+(own?0:t.vc*(1+hV[b])*(1+pres*oV(b,t.net)));if(st[TT]!=stamp||ng<g[TT]-1e-4){st[TT]=stamp;g[TT]=ng;par[TT]=c;q.push({ng,TT});}}}
    if(gc>maxg)return false;
    int pd=-1; if(par[c]>=0&&par[c]/A==l){int px=par[c]%A%NX,py=par[c]%A/NX;for(int i=0;i<8;i++)if(px+dx[i]==x&&py+dy[i]==y)pd=i;}
    if(t.lc[l]>0)for(int i=0;i<8;i++){int a=x+dx[i],d=y+dy[i];if(a<1||d<1||a>=NX-1||d>=NY-1||a<wx0||a>wx1||d<wy0||d>wy1)continue;int m=l*A+d*NX+a;
      double f=fd(m,t.net); if(f<need&&goalS[m]!=gstamp)continue; if(f<need&&goalS[m]==gstamp&&f<need-.005)continue;
      int oc=occWide(d*NX+a,l,t.hw,t.net); if(hard&&oc)continue;
      double w=t.lc[l]*((i&1)?1.4142:1); if(DP>0&&DR[l])w*=(i&1)?1+DP*.4:((DR[l]==1)==(dy[i]==0))?1:1+DP; double k=1+hT[m]; if(f<need+t.prox)k+=.5*(1-(f-need)/t.prox)+0; w*=k*(1+pres*oc);if(!oc&&t.share&&CE[m].o)w*=.35;
      if(pd>=0){int td=abs(pd-i);td=min(td,8-td);if(td>2)w+=3;else w+=td*.25;}
      float ng=gc+w;if(st[m]!=stamp||ng<g[m]-1e-4){st[m]=stamp;g[m]=ng;par[m]=c;q.push({ng+H(m),m});}}
    if(t.vc>0&&!viaGoal&&!(par[c]>=0&&par[c]/A!=l)&&(atVia(b,t.net)||viaFix(x,y,t.net))){int oc=atVia(b,t.net)?0:oV(b,t.net);if(!(hard&&oc)){double w=t.vc*(1+hV[b])*(1+pres*oc);if(!oc&&(own(b,t.net)||atVia(b,t.net)))w=.5;for(int k=0;k<L;k++)if(k!=l&&t.lc[k]>0){int m=k*A+b;float ng=gc+w;if(st[m]!=stamp||ng<g[m]-1e-4){st[m]=stamp;g[m]=ng;par[m]=c;q.push({ng+H(m),m});}}}}
  }return false;}
void paint(Task&t,int s){for(int c:t.paintT){occT[c]+=s;sT[c]=(int)((u32)sT[c]+(u32)s*tk(t.net));}for(int c:t.paintV){occV[c]+=s;sV[c]=(int)((u32)sV[c]+(u32)s*tk(t.net));}for(int c:t.paintH)occH[c]+=s;for(int c:t.viaC){if(s>0)dvN[c]=t.net;dvC[c]+=s;}}
void mkpaint(Task&t){t.paintT.clear();t.paintV.clear();t.paintH.clear();t.viaC.clear();static auto dH=disc(.549);pst++;auto dt=disc(t.hw+CL+.05),dv=disc(t.hw+CL+VR);auto addT=[&](int c){if(ps[c]!=pst){ps[c]=pst;t.paintT.push_back(c);}};vector<int>&V=t.paintV;static vector<u32>pv;static u32 pvs=0;if(pv.empty())pv.assign(A,0);pvs++;auto addV=[&](int b){if(pv[b]!=pvs){pv[b]=pvs;V.push_back(b);}};
  for(auto&p:t.paths)for(size_t i=0;i<p.size();i++){int l=p[i]/A,b=p[i]%A,x=b%NX,y=b/NX;bool via=i&&p[i-1]/A!=l;bool in=n1[p[i]]==t.net&&d1[p[i]]==0;
    if(!in)for(auto&o:dt){int a=x+o.first,d=y+o.second;if(a>=0&&d>=0&&a<NX&&d<NY)addT(l*A+d*NX+a);}
    if(!in)for(auto&o:dv){int a=x+o.first,d=y+o.second;if(a>=0&&d>=0&&a<NX&&d<NY)addV(d*NX+a);}
    if(via&&!atVia(b,t.net)){t.viaC.push_back(b);for(auto&o:dH){int a=x+o.first,d=y+o.second;if(a>=0&&d>=0&&a<NX&&d<NY){int q=d*NX+a;if(find(t.paintH.begin(),t.paintH.end(),q)==t.paintH.end())t.paintH.push_back(q);}}for(auto&o:dTV){int a=x+o.first,d=y+o.second;if(a>=0&&d>=0&&a<NX&&d<NY)for(int k=0;k<L;k++)addT(k*A+d*NX+a);}for(auto&o:dVV){int a=x+o.first,d=y+o.second;if(a>=0&&d>=0&&a<NX&&d<NY)addV(d*NX+a);}}}}
int conflicts(Task&t){int n=0;for(auto&p:t.paths)for(size_t i=0;i<p.size();i++){int l=p[i]/A,b=p[i]%A;bool via=i&&p[i-1]/A!=l;if(occWide(b,l,t.hw,t.net)>0)n++;if(via&&!atVia(b,t.net)&&oV(b,t.net)>0)n++;}return n;} // own paint removed
bool routeTask(Task&t,bool hard,Ctx&K=CX[0]){auto&goalS=K.goalS;u32&gstamp=K.gstamp;t.paths.clear();if(t.type=='F'){vector<int>p;t.ok=search(K,t,pads[t.pd[0]].cells,0,0,0,0,true,p,hard?80:1e5,hard);if(t.ok)t.paths={p};return t.ok;}
  vector<int>S;vector<char>done(t.pd.size(),0);
  // start: pad with most cells / first
  for(int c:pads[t.pd[0]].cells)S.push_back(c);done[0]=1;size_t left=t.pd.size()-1;bool ok=true;
  while(left){ // nearest remaining pad to the current tree
    int best=-1;double bd=1e18;for(size_t i=0;i<t.pd.size();i++)if(!done[i]){Pad&p=pads[t.pd[i]];for(size_t k=0;k<S.size();k+=1+S.size()/400){double X=X0+S[k]%A%NX*ST,Y=Y0+S[k]%A/NX*ST;double d=hypot(X-p.x,Y-p.y);if(d<bd){bd=d;best=i;}}}
    gstamp++;int a=1e9,b=1e9,c=-1,d=-1;for(int q:pads[t.pd[best]].cells){goalS[q]=gstamp;int x=q%A%NX,y=q%A/NX;a=min(a,x);c=max(c,x);b=min(b,y);d=max(d,y);}
    vector<int>p;bool r=pads[t.pd[best]].cells.size()&&(search(K,t,S,a,b,c,d,false,p,1e9,hard)||(!hard&&(t.wide=true)&&search(K,t,S,a,b,c,d,false,p,1e9,hard)));
    if(r){t.paths.push_back(p);for(int q:p)S.push_back(q);}else ok=false;
    for(int q:pads[t.pd[best]].cells)if(r)S.push_back(q);done[best]=1;left--;}
  t.ok=ok;return ok;}
void commit(Task&t){for(auto&p:t.paths)for(size_t i=1;i<p.size();i++){int l=p[i]/A;double ax=X0+p[i-1]%A%NX*ST,ay=Y0+p[i-1]%A/NX*ST,bx=X0+p[i]%A%NX*ST,by=Y0+p[i]%A/NX*ST;if(p[i-1]/A!=l)fVia(t.net,bx,by);else fCap(t.net,l,t.hw,ax,ay,bx,by);}}
struct Job{vector<int>*L;int nx,it,done;double dl;CRITICAL_SECTION m;};Job JB;
DWORD WINAPI wk(LPVOID a){Ctx&K=CX[(int)(size_t)a];for(;;){EnterCriticalSection(&JB.m);if(JB.nx>=(int)JB.L->size()||GetTickCount()/1000.>JB.dl){LeaveCriticalSection(&JB.m);return 0;}int i=(*JB.L)[JB.nx++];Task&t=T[i];if(JB.it){paint(t,-1);if(t.ok&&conflicts(t)==0){paint(t,1);LeaveCriticalSection(&JB.m);continue;}JB.done++;}LeaveCriticalSection(&JB.m);
  routeTask(t,false,K);
  if(getenv("TST")&&JB.it==3){int c1=conflicts(t);auto sv=t.paths;bool sk=t.ok;if(c1&&sk){bool h=routeTask(t,true,K);int c2=conflicts(t);EnterCriticalSection(&JB.m);fprintf(stderr,"Y %d %c soft_conf %d hard_ok %d hard_conf %d",t.name,t.type,c1,(int)h,c2);
     if(h&&c1){int m=0;for(auto&p:sv)for(size_t z=0;z<p.size()&&m<4;z++){int l=p[z]/A,b=p[z]%A;bool v=z&&p[z-1]/A!=l;int q=occWide(b,l,t.hw,t.net),w=v?oV(b,t.net):0;if(q||w){m++;fprintf(stderr," [%d %.1f %.1f o%d v%d]",l,X0+b%NX*ST,Y0+b/NX*ST,q,w);}}}fprintf(stderr,"\n");LeaveCriticalSection(&JB.m);t.paths=sv;t.ok=sk;}}
  EnterCriticalSection(&JB.m);if(!t.ok)t.fails++;mkpaint(t);paint(t,1);LeaveCriticalSection(&JB.m);}}
void par4(vector<int>&L,int it,double dl){static bool ini=false;if(!ini){InitializeCriticalSection(&JB.m);ini=true;}JB.L=&L;JB.nx=0;JB.done=0;JB.it=it;JB.dl=it?dl:1e18;HANDLE h[NTM];for(int i=0;i<NT;i++)h[i]=CreateThread(0,8<<20,wk,(LPVOID)(size_t)i,0,0);WaitForMultipleObjects(NT,h,TRUE,INFINITE);for(int i=0;i<NT;i++)CloseHandle(h[i]);}
int main(int c,char**v){setvbuf(stderr,NULL,_IONBF,0);FILE*f=fopen(v[1],"r");FILE*o=fopen(v[2],"w");int IT=atoi(v[3]);if(getenv("NT"))NT=atoi(getenv("NT"));double tmax=atof(v[4]),tmax2=atof(v[5]);char k[8];double t0=clock()/(double)CLOCKS_PER_SEC;
  
  while(fscanf(f,"%7s",k)==1){
    if(k[0]=='G'){if(fscanf(f,"%lf%lf%d%d%lf",&X0,&Y0,&NX,&NY,&ST)!=5)return 1;A=NX*NY;dTV=disc(VR+CL+.05);dVV=disc(2*VR+CL);if(dTV.empty()||dVV.empty()){fprintf(stderr,"empty pattern\n");return 2;}CE=(Cell*)_aligned_malloc((size_t)A*L*sizeof(Cell),64);for(int i=0;i<A*L;i++)CE[i]={(uint16_t)(CAP/U),(uint16_t)(CAP/U),-1,0,0,0,0.f};noVia.assign(A,0);vo.assign(A,-9);rs.assign(A,-9);hd.assign(A,(int)(CAP/U));occV.assign(A,0);occH.assign(A,0);dvN.assign(A,-1);dvC.assign(A,0);sV.assign(A,0);hV.assign(A,0);for(int ki=0;ki<NT;ki++){Ctx&K=CX[ki];Node*q=(Node*)_aligned_malloc((size_t)(A*L+1)*sizeof(Node),64);memset(q,0,(size_t)(A*L+1)*sizeof(Node));K.g.p=q;K.par.p=q;K.st.p=q;K.goalS.p=q;}ps.assign(A*L,0);}
    else if(k[0]=='P'){int net,mask,n,th,pad;double gr,x,y;fscanf(f,"%d%d%d%lf%d%lf%lf%d",&net,&mask,&th,&gr,&pad,&x,&y,&n);vector<Pt>p(n);for(auto&q:p)fscanf(f,"%lf%lf",&q.x,&q.y);fPoly(net,mask,p,gr);
      if(pad){Pad P;P.net=net;P.mask=mask;P.p=p;P.x=x;P.y=y;P.tht=th;double a=1e9,b=1e9,cc=-1e9,d=-1e9;for(auto&q:p){a=min(a,q.x);b=min(b,q.y);cc=max(cc,q.x);d=max(d,q.y);}
        box(a,b,cc,d,0,[&](int X,int Y,double xx,double yy){if(polyd(xx,yy,p)<=1e-9){for(int l=0;l<L;l++)if(mask>>l&1)P.cells.push_back(id(l,X,Y));}});
        {vector<int>in;for(int q:P.cells){double xx=X0+q%A%NX*ST,yy=Y0+q%A/NX*ST,e=1e9;for(int i=0,j=n-1;i<n;j=i++)e=min(e,segd(xx,yy,p[j].x,p[j].y,p[i].x,p[i].y));if(e>=.045)in.push_back(q);}if(in.size())P.cells=in;}
        if(!th&&min(cc-a,d-b)<1.6)box(a,b,cc,d,.3,[&](int X,int Y,double xx,double yy){if(polyd(xx,yy,p)<VR+.02)noVia[Y*NX+X]=1;});
        pads.push_back(P);}}
    else if(k[0]=='C'){int net,l;double hw,a,b,cc,d;fscanf(f,"%d%d%lf%lf%lf%lf%lf",&net,&l,&hw,&a,&b,&cc,&d);fCap(net,l,hw,a,b,cc,d);}
    else if(k[0]=='V'){int net;double x,y;fscanf(f,"%d%lf%lf",&net,&x,&y);fVia(net,x,y);}
    else if(k[0]=='Z'){int net,l,n;double x,y,r;fscanf(f,"%d%d%lf%lf%lf%d",&net,&l,&x,&y,&r,&n);vector<Pt>p(n);for(auto&q:p)fscanf(f,"%lf%lf",&q.x,&q.y); // goal only: cells of a copper area near a pad
      Pad P;P.net=net;P.mask=1<<l;P.p=p;P.x=x;P.y=y;P.tht=false;box(x,y,x,y,r,[&](int X,int Y,double xx,double yy){if(polyd(xx,yy,p)<=1e-9)P.cells.push_back(id(l,X,Y));});pads.push_back(P);}
    else if(k[0]=='N'){int n;double m;fscanf(f,"%lf%d",&m,&n);vector<Pt>p(n);for(auto&q:p)fscanf(f,"%lf%lf",&q.x,&q.y); // the last goal excludes this area
      vector<int>o;for(int q:pads.back().cells)if(polyd(X0+q%A%NX*ST,Y0+q%A/NX*ST,p)>=m)o.push_back(q);pads.back().cells=o;}
    else if(k[0]=='U'){int a,b;fscanf(f,"%d%d",&a,&b);for(int q:pads[b].cells)pads[a].cells.push_back(q);}
    else if(k[0]=='R'){int net;double a,b,cc,d,w;fscanf(f,"%d%lf%lf%lf%lf%lf",&net,&w,&a,&b,&cc,&d);box(min(a,cc),min(b,d),max(a,cc),max(b,d),w,[&](int X,int Y,double xx,double yy){if(segd(xx,yy,a,b,cc,d)<w){int16_t&q=rs[Y*NX+X];q=(q==-9||q==net)?net:-8;}});}
    else if(k[0]=='O'){int j;fscanf(f,"%d",&j);for(int q:pads[j].cells)vo[q%A]=pads[j].net;}
    else if(k[0]=='H'){double x,y,r;fscanf(f,"%lf%lf%lf",&x,&y,&r);fHole(x,y,r);}
    else if(k[0]=='T'){Task t;char ty[4];int n;fscanf(f,"%3s%d%d%lf%lf%lf%lf%lf%lf%lf%lf%lf%d",ty,&t.name,&t.net,&t.hw,&t.prox,&t.vc,&t.lc[0],&t.lc[1],&t.lc[2],&t.lc[3],&t.lc[4],&t.lc[5],&n);t.type=ty[0];t.pd.resize(n);for(int&q:t.pd)fscanf(f,"%d",&q);t.share=ty[1]=='r';T.push_back(t);}
  }
  fprintf(stderr,"loaded %d pads %d tasks %.1fs\n",(int)pads.size(),(int)T.size(),clock()/(double)CLOCKS_PER_SEC-t0);
  for(auto&t:T)if(t.type=='W'){double want=t.hw;bool r=false;for(double hw:{want,.4,.3,.2,.15,.1,.05}){if(hw>want)continue;t.hw=hw;if(routeTask(t,true)){r=true;break;}}if(r)commit(t);fprintf(stderr,"W %d %d %g\n",t.name,(int)r,t.hw*2);}
  auto now=[](){return GetTickCount()/1000.;};double t1=now();
  vector<int>S;for(size_t i=0;i<T.size();i++)if(T[i].type=='S'||T[i].type=='F')S.push_back(i);
  auto span=[&](Task&t){double a=1e9,b=1e9,c_=-1e9,d=-1e9;for(int i:t.pd){a=min(a,pads[i].x);c_=max(c_,pads[i].x);b=min(b,pads[i].y);d=max(d,pads[i].y);}return c_-a+d-b;};
  stable_sort(S.begin(),S.end(),[&](int a,int b){return span(T[a])<span(T[b]);});
  auto ev=[](const char*n,double d){return getenv(n)?atof(getenv(n)):d;};pres=ev("P0",.6);double pg=ev("PG",1.35),pm=ev("PM",60),hi=ev("HI",.5);HW=ev("HW",1.15);MARG=(int)ev("MG",150);DP=ev("DP",0);if(getenv("VC"))for(auto&t:T)if(t.type=='S')t.vc=ev("VC",8);if(getenv("INIT"))IT=0;for(int it=0;it<IT;it++){int fail=0;vector<int>todo;for(int i:S){Task&t=T[i];if(it){paint(t,-1);int cf=conflicts(t);paint(t,1);if(cf==0&&t.ok)continue;if(!t.ok&&t.fails>2){fail++;continue;}}todo.push_back(i);}
    if(it)for(int z=(int)todo.size()-1;z>0;z--)swap(todo[z],todo[(rand()*32768u+rand())%(z+1)]);
    par4(todo,it,t1+tmax+8);for(int i:todo)if(!T[i].ok)fail++;
    int rer=it?JB.done:(int)todo.size();
    int over=0;for(size_t q=0;q<(size_t)A*L;q++)if(occT[q]>1){hT[q]+=.0f;}
    // history only where centre lines really collide
    int nc=0;long cc=0;for(int i:S){Task&t=T[i];paint(t,-1);int c1=conflicts(t);if(c1){nc++;cc+=c1;}for(auto&p:t.paths)for(size_t z=0;z<p.size();z++){int b=p[z]%A;if(z&&p[z-1]/A!=p[z]/A&&oV(b,t.net))hV[b]+=1.f;if(oT(p[z],t.net))hT[p[z]]+=(float)hi;}paint(t,1);}
    fprintf(stderr,"it %d rerouted %d conflicts %d cells %ld failed %d exp %ldM %.1fs\n",it,rer,nc,cc,fail,CX[0].expanded/1000000,now()-t1);
    if(nc==0&&fail==0)break;if(now()-t1>tmax)break;pres=min(pres*pg,pm);}
  for(int i:S)if(!T[i].ok){fprintf(stderr,"X %d",T[i].name);Task&t=T[i];vector<int>r;fprintf(stderr,"\n");}
  if(getenv("DUMP")){FILE*q=fopen(getenv("DUMP"),"w");for(int i:S){Task&t=T[i];for(auto&p:t.paths){fprintf(q,"%d %c %d %g %d",t.name,t.type,t.net,t.hw,(int)p.size());for(int z:p)fprintf(q," %d %d %d",z/A,z%A%NX,z%A/NX);fprintf(q,"\n");}}fclose(q);}
  for(int i:S){Task&t=T[i];paint(t,-1);for(auto&p:t.paths)for(size_t z=0;z<p.size();z++){int l=p[z]/A,b=p[z]%A;bool via=z&&p[z-1]/A!=l;if(occWide(b,l,t.hw,t.net)>0||(via&&oV(b,t.net)>0))fprintf(stderr,"Z %d %d %d %.1f %.1f\n",t.name,l,(int)via,X0+b%NX*ST,Y0+b/NX*ST);}paint(t,1);}
  if(getenv("DBG")){int nn=0;for(int i:S){Task&t=T[i];if(t.type!='S'||!t.ok)continue;paint(t,-1);int c0=conflicts(t);if(c0){auto sv=t.paths;Ctx&K=CX[0];pres=60;long e0=K.expanded;routeTask(t,false);int c1=conflicts(t);long e1=K.expanded;bool h=routeTask(t,true);long e2=K.expanded;
     // where did the strict search reach (last connection)?
     long cnt[6]={0};int x0=1e9,x1=-1,y0=1e9,y1=-1;for(int c=0;c<A*L;c++)if(K.st[c]==K.stamp){cnt[c/A]++;int x=c%A%NX,y=c%A/NX;x0=min(x0,x);x1=max(x1,x);y0=min(y0,y);y1=max(y1,y);}
     int gb=0,gt=0;double gxs=0,gys=0;for(int c=0;c<A*L;c++)if(K.goalS[c]==K.gstamp){gt++;gxs+=c%A%NX;gys+=c%A/NX;if(oT(c,t.net))gb++;}
     fprintf(stderr,"D %d pads %d conf %d resoft %d (%ldk) hard %d (%ldk) reached F%ld I%ld P%ld B%ld box %.1f-%.1f %.1f-%.1f goalcells %d blocked %d at %.1f %.1f\n",t.name,(int)t.pd.size(),c0,c1,(e1-e0)/1000,(int)h,(e2-e1)/1000,cnt[0],cnt[2],cnt[3],cnt[5],X0+x0*ST,X0+x1*ST,Y0+y0*ST,Y0+y1*ST,gt,gb,X0+gxs/gt*ST,Y0+gys/gt*ST);t.paths=sv;t.ok=true;if(++nn>=45){paint(t,1);break;}}paint(t,1);}}
  if(getenv("INIT")){FILE*q=fopen(getenv("INIT"),"r");for(int i:S)T[i].ok=false;int nm,np,good=0,badn=0;vector<int>ix(100000,-1);for(int i:S)ix[T[i].name]=i;
    while(q&&fscanf(q,"%d%d",&nm,&np)==2){vector<vector<int>>ps(np);for(auto&p:ps){int n;fscanf(q,"%d",&n);p.resize(n);for(int&z:p){int l;double x,y;fscanf(q,"%d%lf%lf",&l,&x,&y);z=id(l,(int)lround((x-X0)/ST),(int)lround((y-Y0)/ST));}}
      int i=nm<100000?ix[nm]:-1;if(i<0)continue;Task&t=T[i];bool ok=true;vector<int>all;
      for(auto&p:ps)for(size_t z=0;z<p.size()&&ok;z++){int c=p[z],b=c%A;all.push_back(c);bool in=n1[c]==t.net&&d1[c]==0;if(!in&&fd(c,t.net)<t.hw+CL-.041)ok=false;if(z&&p[z-1]/A!=c/A&&vo[b]!=t.net&&!viaFix(b%NX,b/NX,t.net))ok=false;}
      sort(all.begin(),all.end());for(int k:t.pd){bool h=false;for(int c:pads[k].cells)if(binary_search(all.begin(),all.end(),c)){h=true;break;}if(!h)ok=false;}
      if(ok){t.paths=ps;t.ok=true;mkpaint(t);paint(t,1);good++;}else badn++;}
    if(q)fclose(q);fprintf(stderr,"INIT kept %d, invalid %d\n",good,badn);}
  {vector<uint8_t> chk(A*L,0);long mism=0;int nn=0;for(int i:S)for(int c:T[i].paintT)chk[c]++;for(int c=0;c<A*L;c++)if(chk[c]!=(uint8_t)occT[c])mism++;for(int i:S){Task u=T[i];mkpaint(u);if(u.paintT.size()!=T[i].paintT.size())nn++;}fprintf(stderr,"AUDIT negotiation: grid cells wrong %ld, stale %d\n",mism,nn);}
  // drop conflicting nets, then retry them hard
  vector<int>re;auto clr=[&](Task&u){u.paths.clear();u.paintT.clear();u.paintV.clear();u.paintH.clear();u.viaC.clear();};
  for(int i:S)if(!T[i].ok){paint(T[i],-1);clr(T[i]);if(T[i].type=='S'||getenv("INIT"))re.push_back(i);}
  {vector<int>cf(T.size(),0);auto C=[&](int i){Task&t=T[i];if(!t.ok)return 0;paint(t,-1);int c=conflicts(t);paint(t,1);return c;};
   for(int i:S)cf[i]=C(i);
   // drop the worst offender; refresh lazily
   for(;;){int b=-1;for(int i:S)if(T[i].ok&&cf[i]>0&&(b<0||cf[i]>cf[b]))b=i;if(b<0)break;int c=C(b);if(c<cf[b]){cf[b]=c;continue;}paint(T[b],-1);clr(T[b]);T[b].ok=false;cf[b]=0;re.push_back(b);}}
  auto audit=[&](const char*w){vector<uint8_t> chk(A*L,0);long mism=0,cf=0;for(int i:S){Task&t=T[i];if(!t.ok)continue;for(int c:t.paintT)chk[c]++;}
    for(int c=0;c<A*L;c++)if(chk[c]!=(uint8_t)occT[c])mism++;int nn=0;for(int i:S){Task&t=T[i];if(!t.ok)continue;Task u=t;mkpaint(u);if(u.paintT.size()!=t.paintT.size())nn++;paint(t,-1);if(conflicts(t))cf++;paint(t,1);}
    fprintf(stderr,"AUDIT %s: grid cells wrong %ld, nets with stale paint %d, nets in conflict %ld\n",w,mism,nn,cf);};
  audit("dropped");
  fprintf(stderr,"dropped %d\n",(int)re.size());
  double t2=now();vector<char>inq(T.size(),0);vector<int>rip(T.size(),0);priority_queue<pair<double,int>>q;auto push=[&](int i){inq[i]=1;q.push({-(span(T[i])+rip[i]*3),i});};for(int i:re)push(i);
  int bestN=1<<30;vector<vector<vector<int>>>bestP;int steps=0,rips=0;const int rmax=(int)ev("RM",25);vector<int>openv;while(!q.empty()&&now()-t2<tmax2){int i=q.top().second;q.pop();inq[i]=0;Task&t=T[i];steps++;
    if(routeTask(t,true)){mkpaint(t);paint(t,1);continue;}
    if(rip[i]>rmax){openv.push_back(i);clr(t);t.ok=false;continue;}
    pres=ev("P2",6)+rip[i];if(!routeTask(t,false)){openv.push_back(i);clr(t);continue;}mkpaint(t);paint(t,1);rip[i]++;
    {int op=q.size()+openv.size();if(op<bestN){bestN=op;bestP.assign(T.size(),{});for(int j:S)if(T[j].ok&&j!=i)bestP[j]=T[j].paths;}}
    for(auto&p:t.paths)for(size_t z=0;z<p.size();z++){hT[p[z]]+=.3f;if(z&&p[z-1]/A!=p[z]/A)hV[p[z]%A]+=.3f;}
    for(int j:S)if(j!=i&&!inq[j]&&T[j].paintT.size()&&T[j].ok){Task&u=T[j];paint(u,-1);if(conflicts(u)){rips++;rip[j]++;clr(u);u.ok=false;push(j);}else paint(u,1);}}
  audit("loop");
  if(bestP.size()&&bestN<(int)(q.size()+openv.size())){for(int j:S){if(T[j].paintT.size())paint(T[j],-1);clr(T[j]);T[j].ok=false;}while(!q.empty())q.pop();openv.clear();
    for(int j:S){if(bestP[j].size()){T[j].paths=bestP[j];T[j].ok=true;mkpaint(T[j]);paint(T[j],1);}else q.push({0,j});}}
  audit("restored");
  fprintf(stderr,"best open %d\n",bestN);
  while(!q.empty()){Task&t=T[q.top().second];q.pop();if(now()-t2<tmax2+8&&routeTask(t,true)){static int pr=0;int c1=conflicts(t);if(c1&&pr++<12){fprintf(stderr,"HC %d %c%d n%d cells",t.name,t.type,(int)t.share,c1);int m=0;for(auto&p:t.paths)for(size_t z=0;z<p.size()&&m<5;z++){int l=p[z]/A,b=p[z]%A;bool v=z&&p[z-1]/A!=l;int q1=occWide(b,l,t.hw,t.net),w=v?oV(b,t.net):0;if(q1||w){m++;fprintf(stderr," [%d/%d l%d o%d v%d occV%d H%d]",(int)z,(int)p.size(),l,q1,w,(int)occV[b],(int)occH[b]);}}fprintf(stderr,"\n");}mkpaint(t);paint(t,1);
      int bad=0;static int pq=0;if(pq<12)for(int j:S)if(T[j].ok&&&T[j]!=&t&&T[j].paths.size()){paint(T[j],-1);int k=conflicts(T[j]);paint(T[j],1);if(k){bad++;}}if(bad&&pq++<12)fprintf(stderr,"after %d %c: %d others in conflict, own conflicts %d\n",t.name,t.type,bad,c1);}else{t.paths.clear();t.ok=false;openv.push_back(0);}}
  fprintf(stderr,"finish: steps %d rips %d open %d %.1fs\n",steps,rips,(int)openv.size(),now()-t2);
  audit("end");
  for(auto&t:T){fprintf(o,"T %d %d %d %d %g\n",t.name,t.net,(int)t.ok,(int)t.paths.size(),t.hw*2);for(auto&p:t.paths){fprintf(o,"%d",(int)p.size());for(int q:p)fprintf(o," %d %.3f %.3f",q/A,X0+q%A%NX*ST,Y0+q%A/NX*ST);fprintf(o,"\n");}}
  fclose(o);fflush(stderr);TerminateProcess(GetCurrentProcess(),0);}
