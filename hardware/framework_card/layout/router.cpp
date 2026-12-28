// Grid router for the two boards (MIT). Negotiated congestion (PathFinder) on a fixed grid, called by route.py.
// Every net may first cross others at a price; the price rises until no two nets need the same place.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <queue>
#include <algorithm>
#include <cstdint>
#include <string>
#include <cstring>
using namespace std;
typedef vector<int16_t> Own; typedef vector<uint8_t> Cnt;
int W,H,L,NC; double G,X0,Y0; vector<double> wid; long A;
double VR,HR,CL,H2C,H2H,VCOST;           // via pad radius, hole radius, clearance, hole to copper, hole to hole
vector<vector<Own>> fix; vector<vector<Cnt>> cnt; Own vfix; Cnt vcnt; vector<uint8_t> vhole; vector<vector<float>> hist; vector<float> vhist;
struct Shape{int net,layers,circ;double x0,y0,x1,y1,clr,hole;int smd;};
struct Pin{vector<int> cells;int layers;double x,y;};
struct Net{int id,cls,plane;string name;vector<Pin> pins;vector<double> lc;};
struct Node{int c;int8_t l;int8_t k;};
struct Path{vector<Node> n;};
struct Route{vector<Path> p;};
inline int cx(double x){return lround((x-X0)/G);} inline int cy(double y){return lround((y-Y0)/G);}
void own(Own&a,double x0,double y0,double x1,double y1,int circ,double r,int net){
  int ax=max(0,(int)floor((x0-r-X0)/G)),bx=min(W-1,(int)ceil((x1+r-X0)/G)),ay=max(0,(int)floor((y0-r-Y0)/G)),by=min(H-1,(int)ceil((y1+r-Y0)/G));
  double mx=(x0+x1)/2,my=(y0+y1)/2,cr=(x1-x0)/2;
  for(int y=ay;y<=by;y++)for(int x=ax;x<=bx;x++){double px=X0+x*G,py=Y0+y*G,d;
    if(circ)d=hypot(px-mx,py-my)-cr;else{double ex=max(max(x0-px,px-x1),0.),ey=max(max(y0-py,py-y1),0.);d=hypot(ex,ey);}
    if(d<r-1e-6){int16_t&v=a[(long)y*W+x];if(v==0)v=net;else if(v!=net)v=-1;}}}
void seg(Own&a,double x0,double y0,double x1,double y1,double r,int net){
  int ax=max(0,(int)floor((min(x0,x1)-r-X0)/G)),bx=min(W-1,(int)ceil((max(x0,x1)+r-X0)/G)),ay=max(0,(int)floor((min(y0,y1)-r-Y0)/G)),by=min(H-1,(int)ceil((max(y0,y1)+r-Y0)/G));
  double dx=x1-x0,dy=y1-y0,q=dx*dx+dy*dy;
  for(int y=ay;y<=by;y++)for(int x=ax;x<=bx;x++){double px=X0+x*G,py=Y0+y*G,t=q>0?((px-x0)*dx+(py-y0)*dy)/q:0;t=min(1.,max(0.,t));
    if(hypot(px-x0-t*dx,py-y0-t*dy)<r-1e-6){int16_t&v=a[(long)y*W+x];if(v==0)v=net;else if(v!=net)v=-1;}}}
vector<vector<int>> disc;      // offsets per radius index
struct Stamp{vector<vector<int>> t; vector<int> v; vector<int> h;};  // per class*layer cells, via cells, hole cells
vector<pair<int,int>> mkdisc(double r){vector<pair<int,int>> o;int n=ceil(r/G);for(int y=-n;y<=n;y++)for(int x=-n;x<=n;x++)if(hypot(x*G,y*G)<r-1e-6)o.push_back({x,y});return o;}
vector<vector<vector<pair<int,int>>>> DT; vector<vector<pair<int,int>>> DTV,DVT; vector<pair<int,int>> DVV,DHH;
vector<uint32_t> mark;uint32_t mk=0;
void collect(const Route&r,Stamp&s){s.t.assign(NC*L,{});s.v.clear();s.h.clear();
  auto put=[&](vector<int>&o,int c,const vector<pair<int,int>>&d){int x=c%W,y=c/W;for(auto&q:d){int nx=x+q.first,ny=y+q.second;if(nx<0||ny<0||nx>=W||ny>=H)continue;int i=ny*W+nx;if(mark[i]!=mk){mark[i]=mk;o.push_back(i);}}};
  for(int k=0;k<NC;k++)for(int l=0;l<L;l++){mk++;auto&o=s.t[k*L+l];for(auto&p:r.p)for(size_t i=0;i<p.n.size();i++){auto&n=p.n[i];if(n.l==l)put(o,n.c,DT[n.k][k]);if(i&&p.n[i-1].l!=n.l)put(o,n.c,DVT[k]);}}
  mk++;for(auto&p:r.p)for(size_t i=0;i<p.n.size();i++){auto&n=p.n[i];put(s.v,n.c,DTV[n.k]);if(i&&p.n[i-1].l!=n.l)put(s.v,n.c,DVV);}
  mk++;for(auto&p:r.p)for(size_t i=1;i<p.n.size();i++)if(p.n[i-1].l!=p.n[i].l)put(s.h,p.n[i].c,DHH);}
vector<vector<Cnt>> cntG;Cnt vcntG,hcnt;   // the part of the counts that comes from ground: ground does not disturb ground
void stamp(const Stamp&s,int d,bool gnd){for(int k=0;k<NC;k++)for(int l=0;l<L;l++)for(int c:s.t[k*L+l]){cnt[k][l][c]+=d;if(gnd)cntG[k][l][c]+=d;}for(int c:s.v){vcnt[c]+=d;if(gnd)vcntG[c]+=d;}for(int c:s.h)hcnt[c]+=d;}
vector<float> g,vsoft;   // vsoft: extra price of a via that is not ground, under the cage; 9999: none at all
vector<int> par;vector<uint8_t> kk;vector<uint32_t> ver;uint32_t cv=0;
static const int DX[8]={1,1,0,-1,-1,-1,0,1},DY[8]={0,1,1,1,0,-1,-1,-1};
double NARROW[4]={0,1,2.5,40};   // price of a supply track that is one, two or three steps narrower than wanted
int FLOOR[4]={0,0,1,2};           // narrowest width step a supply takes because of other tracks; pads and edges may force it further
double PRES; vector<uint8_t> ob; vector<int> obl;   // drills of the net being routed: a second one keeps its distance or uses the same place
// cost of a track cell: widest class that fits without conflict, else the narrowest with the congestion price
inline float cc(const Net&n,int l,int c,const vector<Cnt*>&own_,int&k){
  for(int q=n.cls;q>=0;q--){int16_t f=fix[q][l][c];if(f&&f!=n.id)continue;int m=cnt[q][l][c]-(n.plane?cntG[q][l][c]:0);if(!m){k=q;return (1+NARROW[n.cls-q])*n.lc[l];}
    if(q<=FLOOR[n.cls]){k=q;return ((1+NARROW[n.cls-q])*n.lc[l]+hist[l][c])*(1+PRES*m);}}
  k=-1;return -1;}
bool route(Net&n,Route&r,bool plane){r.p.clear();size_t P=n.pins.size();vector<char> done(P,0);
  vector<Cnt*> dummy;vector<int> tree;
  static vector<int16_t> tm;if(tm.size()!=(size_t)A*L)tm.assign(A*L,0);
  for(size_t i=0;i<P;i++)for(int c:n.pins[i].cells)for(int l=0;l<L;l++)if(n.pins[i].layers>>l&1)tm[l*A+c]=i+1;
  auto clean=[&]{for(size_t i=0;i<P;i++)for(int c:n.pins[i].cells)for(int l=0;l<L;l++)if(n.pins[i].layers>>l&1)tm[l*A+c]=0;};
  auto add=[&](int i){done[i]=1;for(int c:n.pins[i].cells)for(int l=0;l<L;l++)if(n.pins[i].layers>>l&1)tree.push_back(l*A+c);};
  size_t left=P;
  bool ok=true;if(ob.size()!=(size_t)A)ob.assign(A,0);
  auto drill=[&](const Path&p){for(size_t i=1;i<p.n.size();i++)if(p.n[i-1].l!=p.n[i].l){int c=p.n[i].c;if(ob[c]==2)continue;for(auto&d:DHH){int x=c%W+d.first,y=c/W+d.second;if(x<0||y<0||x>=W||y>=H)continue;int z=y*W+x;if(!ob[z]){ob[z]=1;obl.push_back(z);}}ob[c]=2;obl.push_back(c);}};
  auto run=[&](bool pl)->bool{
    cv++;priority_queue<pair<float,int>,vector<pair<float,int>>,greater<pair<float,int>>> q;
    int bx0=W,bx1=0,by0=H,by1=0;if(!pl)for(size_t i=0;i<P;i++)if(!done[i])for(int c:n.pins[i].cells){bx0=min(bx0,c%W);bx1=max(bx1,c%W);by0=min(by0,c/W);by1=max(by1,c/W);}
    double lm=1e9;for(double v:n.lc)lm=min(lm,v);
    auto heu=[&](int c)->float{if(pl)return 0;int x=c%W,y=c/W;int dx=max(max(bx0-x,x-bx1),0),dy=max(max(by0-y,y-by1),0);return 1.4f*lm*((dx>dy)?dx+.414*dy:dy+.414*dx);};
    for(int s:tree){int c=s%A;int k;float e=cc(n,s/A,c,dummy,k);if(k<0)continue;if(ver[s]!=cv){ver[s]=cv;g[s]=0;par[s]=-1;kk[s]=k;q.push({heu(c),s});}}
    static vector<uint32_t> cl;if(cl.size()!=g.size())cl.assign(g.size(),0);
    while(!q.empty()){auto t=q.top();q.pop();int s=t.second;if(cl[s]==cv)continue;cl[s]=cv;int l=s/A,c=s%A;
      int m=tm[s];bool goal=false;if(!pl&&m>0&&!done[m-1])goal=true;
      int16_t vf=vfix[c];bool vok=(vf==0||vf==n.id)&&!vhole[c]&&ob[c]!=1;
      int vm=vcnt[c]-(n.plane?vcntG[c]-hcnt[c]:0);if(pl&&vok&&vm==0)goal=true;
      if(goal){Path p;for(int z=s;z>=0;z=par[z])p.n.push_back({(int)(z%A),(int8_t)(z/A),(int8_t)kk[z]});reverse(p.n.begin(),p.n.end());
        if(pl){Node e=p.n.back();e.l=(e.l==0)?L-1:0;p.n.push_back(e);}
        for(auto&e:p.n)tree.push_back(e.l*A+e.c);if(!pl){add(m-1);left--;}r.p.push_back(p);drill(p);return true;}
      int x=c%W,y=c/W;int pd=-1;if(par[s]>=0&&par[s]/A==l){int o=par[s]%A;int ddx=x-o%W,ddy=y-o/W;for(int d=0;d<8;d++)if(DX[d]==ddx&&DY[d]==ddy)pd=d;}
      for(int d=0;d<8;d++){int nx=x+DX[d],ny=y+DY[d];if(nx<0||ny<0||nx>=W||ny>=H)continue;
        float tc=0;if(pd>=0){int df=abs(pd-d);if(df>4)df=8-df;if(df>2)continue;tc=df==0?0:df==1?.6:3;}
        int nc=ny*W+nx,ns=l*A+nc;if(cl[ns]==cv)continue;int k;float e=cc(n,l,nc,dummy,k);if(k<0)continue;
        float ng=g[s]+e*(d&1?1.4142f:1.f)+tc;if(ver[ns]!=cv||ng<g[ns]){ver[ns]=cv;g[ns]=ng;par[ns]=s;kk[ns]=k;q.push({ng+heu(nc),ns});}}
      if(vok&&(n.plane||vsoft[c]<9999))for(int l2=0;l2<L;l2++)if(l2!=l){int ns=l2*A+c;if(cl[ns]==cv)continue;int k;float e=cc(n,l2,c,dummy,k);if(k<0)continue;
        float ng=g[s]+(VCOST+vhist[c])*(1+PRES*vm)+(n.plane?0:vsoft[c])+ (cnt[k][l2][c]-(n.plane?cntG[k][l2][c]:0)>0?e:0);if(ver[ns]!=cv||ng<g[ns]){ver[ns]=cv;g[ns]=ng;par[ns]=s;kk[ns]=k;q.push({ng+heu(c),ns});}}
    }
    return false;};
  add(0);left--;
  if(plane){ if(!run(true)){ // allow a crowded via, at the congestion price
      ok=false;}
  } else while(left){if(!run(false)){ok=false;break;}}
  clean();for(int z:obl)ob[z]=0;obl.clear();return ok;}
int main(int c,char**v){FILE*f=fopen(v[1],"r");int iters=atoi(v[3]);if(c>4)for(auto&q:NARROW)q*=atof(v[4]);double vs=c>5?atof(v[5]):1;if(c>6)FLOOR[3]=atoi(v[6]);char nm[400];
  if(fscanf(f,"%d %d %d %lf %lf %lf",&W,&H,&L,&G,&X0,&Y0)!=6)return 1;A=(long)W*H;
  if(fscanf(f,"%lf %lf %lf %lf %lf %lf",&VR,&HR,&CL,&H2C,&H2H,&VCOST)!=6)return 1;VCOST*=vs;
  if(fscanf(f,"%d",&NC)!=1)return 1;wid.resize(NC);for(auto&w:wid)if(fscanf(f,"%lf",&w)!=1)return 1;
  fix.assign(NC,vector<Own>(L,Own(A,0)));cnt.assign(NC,vector<Cnt>(L,Cnt(A,0)));vfix.assign(A,0);vcnt.assign(A,0);vcntG=vcnt;hcnt=vcnt;cntG=cnt;vhole.assign(A,0);hist.assign(L,vector<float>(A,0));vhist.assign(A,0);vsoft.assign(A,0);mark.assign(A,0);
  g.resize(A*L);par.resize(A*L);kk.resize(A*L);ver.assign(A*L,0);
  int vip;if(fscanf(f,"%d",&vip)!=1)return 1;
  vector<Net> nets;char t[16];vector<double> dl;
  while(fscanf(f,"%15s",t)==1){string s=t;
    if(s=="P"){int net,ly,ci,smd;double x0,y0,x1,y1,clr,hole;if(fscanf(f,"%d %d %d %lf %lf %lf %lf %lf %lf %d",&net,&ly,&ci,&x0,&y0,&x1,&y1,&clr,&hole,&smd)!=10)return 1;
      double mx=(x0+x1)/2,my=(y0+y1)/2;
      for(int k=0;k<NC;k++)for(int l=0;l<L;l++)if(ly>>l&1){own(fix[k][l],x0,y0,x1,y1,ci,clr+wid[k]/2,net);if(hole>0)own(fix[k][l],mx-hole,my-hole,mx+hole,my+hole,1,.28+wid[k]/2,net);}
      if(ly){own(vfix,x0,y0,x1,y1,ci,max(clr+VR,H2C+HR),net);if(smd&&!vip)own(vfix,x0,y0,x1,y1,ci,VR+.05,-1);}
      if(hole>0){own(vfix,x0,y0,x1,y1,ci,.28+HR,net);Own h(A,0);own(h,mx-hole,my-hole,mx+hole,my+hole,1,H2H+HR,1);for(long i=0;i<A;i++)if(h[i])vhole[i]=1;own(vfix,mx-hole,my-hole,mx+hole,my+hole,1,.28+VR,net);}}
    else if(s=="T"){int net,l;double x0,y0,x1,y1,w,clr;if(fscanf(f,"%d %d %lf %lf %lf %lf %lf %lf",&net,&l,&x0,&y0,&x1,&y1,&w,&clr)!=8)return 1;
      for(int k=0;k<NC;k++)seg(fix[k][l],x0,y0,x1,y1,w/2+clr+wid[k]/2,net);seg(vfix,x0,y0,x1,y1,w/2+max(clr+VR,H2C+HR),net);}
    else if(s=="V"){int net;double x,y,clr;if(fscanf(f,"%d %lf %lf %lf",&net,&x,&y,&clr)!=4)return 1;
      for(int k=0;k<NC;k++)for(int l=0;l<L;l++)seg(fix[k][l],x,y,x,y,max(VR+clr,HR+H2C)+wid[k]/2,net);seg(vfix,x,y,x,y,max(max(2*VR+clr,VR+HR+H2C),2*HR+H2H),net);Own h(A,0);seg(h,x,y,x,y,2*HR+H2H,1);for(long i=0;i<A;i++)if(h[i])vhole[i]=1;}
    else if(s=="K"){int ly,via;double x0,y0,x1,y1;int ro;if(fscanf(f,"%d %d %lf %lf %lf %lf %d",&ly,&via,&x0,&y0,&x1,&y1,&ro)!=7)return 1; // keepout; ro: inverted (board area)
      for(int k=0;k<NC;k++)for(int l=0;l<L;l++)if(ly>>l&1)own(fix[k][l],x0,y0,x1,y1,0,1e-3+(ro?wid[k]/2:0),-1);if(via>1){Own h(A,0);own(h,x0,y0,x1,y1,0,1e-3+(ro?VR:0),1);for(long i=0;i<A;i++)if(h[i])vsoft[i]=max(vsoft[i],(float)via);}else if(via)own(vfix,x0,y0,x1,y1,0,1e-3+(ro?VR:0),-1);}
    else if(s=="E"){double x0,y0,x1,y1,r;if(fscanf(f,"%lf %lf %lf %lf %lf",&x0,&y0,&x1,&y1,&r)!=5)return 1;for(int k=0;k<NC;k++)for(int l=0;l<L;l++)seg(fix[k][l],x0,y0,x1,y1,r+wid[k]/2,-1);seg(vfix,x0,y0,x1,y1,r+VR,-1);}
    else if(s=="O"){double x,y;if(fscanf(f,"%lf %lf",&x,&y)!=2)return 1; // flood the outside from this point
      vector<int> st{cy(y)*W+cx(x)};vector<char> seen(A,0);seen[st[0]]=1;while(!st.empty()){int q=st.back();st.pop_back();if(vfix[q]==-1)continue;vfix[q]=-1;for(int k=0;k<NC;k++)for(int l=0;l<L;l++)fix[k][l][q]=-1;
        for(int d=0;d<8;d+=2){int nx=q%W+DX[d],ny=q/W+DY[d];if(nx<0||ny<0||nx>=W||ny>=H)continue;int z=ny*W+nx;if(!seen[z]){seen[z]=1;st.push_back(z);}}}}
    else if(s=="N"){Net n;int np;if(fscanf(f,"%d %d %d %d %399s",&n.id,&n.cls,&n.plane,&np,nm)!=5)return 1;n.name=nm;n.lc.resize(L);for(auto&q:n.lc)if(fscanf(f,"%lf",&q)!=1)return 1;
      for(int i=0;i<np;i++){Pin p;int ci;double x0,y0,x1,y1;if(fscanf(f,"%d %d %lf %lf %lf %lf",&p.layers,&ci,&x0,&y0,&x1,&y1)!=6)return 1;double mx=(x0+x1)/2,my=(y0+y1)/2;p.x=mx;p.y=my;
        double ix=max(0.,(x1-x0)/2-.05),iy=max(0.,(y1-y0)/2-.05);if(ci)ix=iy=ix*.7;
        for(int y=cy(my-iy);y<=cy(my+iy);y++)for(int x=cx(mx-ix);x<=cx(mx+ix);x++)if(x>=0&&y>=0&&x<W&&y<H&&fabs(X0+x*G-mx)<=ix+1e-6&&fabs(Y0+y*G-my)<=iy+1e-6)p.cells.push_back(y*W+x);
        if(p.cells.empty())p.cells.push_back(cy(my)*W+cx(mx));n.pins.push_back(p);}
      nets.push_back(n);}
  }
  fclose(f);
  DT.assign(NC,vector<vector<pair<int,int>>>(NC));DTV.resize(NC);DVT.resize(NC);for(int a=0;a<NC;a++){for(int b=0;b<NC;b++)DT[a][b]=mkdisc(wid[a]/2+CL+wid[b]/2);DTV[a]=mkdisc(wid[a]/2+max(CL+VR,H2C+HR));DVT[a]=mkdisc(max(VR+CL,HR+H2C)+wid[a]/2);}DVV=mkdisc(max(max(2*VR+CL,VR+HR+H2C),2*HR+H2H));DHH=mkdisc(2*HR+H2H);
  int N=nets.size();vector<Route> R(N);vector<Stamp> S(N);vector<char> has(N,0),good(N,0);
  vector<int> ord(N);for(int i=0;i<N;i++)ord[i]=i;auto span=[&](int i){double a=1e9,b=-1e9,c=1e9,d=-1e9;for(auto&p:nets[i].pins){a=min(a,p.x);b=max(b,p.x);c=min(c,p.y);d=max(d,p.y);}return b-a+d-c;};
  sort(ord.begin(),ord.end(),[&](int a,int b){return span(a)<span(b);});
  auto conf=[&](int i,bool add)->int{ // cells of this net where others are too
    int q=0;for(auto&p:R[i].p)for(size_t j=0;j<p.n.size();j++){auto&n=p.n[j];if(cnt[n.k][n.l][n.c]-(nets[i].plane?cntG[n.k][n.l][n.c]:1)>0){q++;if(add)hist[n.l][n.c]+=1.0;}
      if(j&&p.n[j-1].l!=n.l&&vcnt[n.c]-(nets[i].plane?vcntG[n.c]-hcnt[n.c]+1:1)>0){q++;if(add)vhist[n.c]+=VCOST*.5;}}return q;};
  PRES=.5;vector<char> todo(N,1);int best=1<<30;vector<Route> BR;vector<string> where;
  for(int it=0;it<iters;it++){int nr=0;
    for(int i:ord)if(todo[i]){if(has[i])stamp(S[i],-1,nets[i].plane);
      // a net of the same id (single ground pads) does not disturb itself
      good[i]=route(nets[i],R[i],nets[i].plane);collect(R[i],S[i]);stamp(S[i],1,nets[i].plane);has[i]=1;nr++;}
    int bad=0,un=0;for(int i=0;i<N;i++){int q=conf(i,true);todo[i]=q>0||!good[i]||(it>30&&it%25==0);if(q)bad++;if(!good[i])un++;}
    if(it%5==0||!bad)printf("round %d: %d routed again, %d in conflict, %d unfinished\n",it,nr,bad,un),fflush(stdout);
    if(bad+un<best){best=bad+un;BR=R;where.clear();for(int i=0;i<N;i++){bool d=false;for(auto&p:R[i].p)for(size_t j=0;j<p.n.size()&&!d;j++){auto&n=p.n[j];bool tr=cnt[n.k][n.l][n.c]-(nets[i].plane?cntG[n.k][n.l][n.c]:1)>0,vi=j&&p.n[j-1].l!=n.l&&vcnt[n.c]-(nets[i].plane?vcntG[n.c]-hcnt[n.c]+1:1)>0;
      if(tr||vi){char z[300];snprintf(z,300,"%s layer %d (%.2f, %.2f)%s",nets[i].name.c_str(),n.l,X0+(n.c%W)*G,Y0+(n.c/W)*G,vi?" via":"");where.push_back(z);d=true;}}}}
    PRES=min(PRES*1.25,60.);if(!bad&&!un)break;if(!bad&&it>30)break;}
  R=BR;f=fopen(v[2],"w");for(int i=0;i<N;i++){if(!good[i])fprintf(f,"U %s %.2f %.2f\n",nets[i].name.c_str(),nets[i].pins[0].x,nets[i].pins[0].y);
    for(auto&p:R[i].p){for(auto&n:p.n)fprintf(f,"%d %.4f %.4f %.3f ",n.l,X0+(n.c%W)*G,Y0+(n.c/W)*G,wid[n.k]);fprintf(f,"@ %s\n",nets[i].name.c_str());}}
  fclose(f);printf("best: %d nets left with a problem\n",best);for(auto&z:where)puts(z.c_str());}
