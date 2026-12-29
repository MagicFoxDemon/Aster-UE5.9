// Unit scale in metres. Write occlusion as floats; the Python tool deals with
// UV guard bands and an 8-bit linear visibility image.
#include <cmath>
#include <cstdio>
#include <algorithm>
#include <vector>
#include <thread>
#include <atomic>
using namespace std;
struct V{
 float x,y,z;
 float get(int i)const{return i?i==1?y:z:x;}
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(float f)const{return {x*f,y*f,z*f};}
 float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 V unit()const{return (*this)*(1.f/sqrtf(max(1.e-30f,dot(*this))));}
};
struct InputV {V p,n;float u,v;};
struct Tri {
 InputV pt[3];
 int chart; // 0 head, 1 body, 2/3 arms, 4/5 legs
 V e,f,center;
};
vector<Tri> tris;
struct Box{
 V lo{9,9,9},hi{-9,-9,-9};
 void expand(V p){
  lo={min(lo.x,p.x),min(lo.y,p.y),min(lo.z,p.z)};
  hi={max(hi.x,p.x),max(hi.y,p.y),max(hi.z,p.z)};
 }
 bool hit(V p,V r,float maxT) const {
  float a=(lo.x-p.x)*r.x,b=(hi.x-p.x)*r.x;
  float st=max(.000025f,min(a,b)), en=min(maxT,max(a,b));
  a=(lo.y-p.y)*r.y;b=(hi.y-p.y)*r.y;
  st=max(st,min(a,b));en=min(en,max(a,b));
  a=(lo.z-p.z)*r.z;b=(hi.z-p.z)*r.z;
  return max(st,min(a,b))<=min(en,max(a,b));
 }
};
struct Node {Box box; int start=0,num=0,skip=0;};
vector<Node> tree;
void build(int first,int count){
 int id=int(tree.size());tree.push_back(Node{});
 for(int i=first;i<first+count;i++)for(auto &v:tris[i].pt)tree[id].box.expand(v.p);
 if(count<=5){
  tree[id].start=first;tree[id].num=count;
 }else{
  V e=tree[id].box.hi-tree[id].box.lo;
  int axis=e.x>e.y?(e.x>e.z?0:2):(e.y>e.z?1:2);
  auto a=tris.begin()+first;int mid=count/2;
  nth_element(a,a+mid,a+count,[axis](const Tri &x,const Tri &y){return x.center.get(axis)<y.center.get(axis);});
  build(first,mid);build(first+mid,count-mid);
 }
 tree[id].skip=int(tree.size());
}
float ray(V p,V d,float limit,int self){
 float nearest=limit;
 V r={1.f/d.x,1.f/d.y,1.f/d.z};
 const int from=tris[self].chart;
 for(int i=0;i<int(tree.size());){
  const auto& node=tree[i];
  if(!node.box.hit(p,r,nearest)){i=node.skip;continue;}
  i++;
  for(int j=node.start;j<node.start+node.num;++j){
   if(j==self) continue;
   const Tri& t=tris[j];
   // Do not retain the resting distance between moving limbs. Body and
   // head are a single continuous surface at the neck. Through-joint
   // shading is restricted to a small neighbourhood of each joint.
   if(from!=t.chart){
    if(from>1&&t.chart>1)continue;
    if(max(from,t.chart)>=2 && max(from,t.chart)<=3 && p.z<.765f) continue;
    if(max(from,t.chart)>=4 && p.z<.50f)continue;
    if(min(from,t.chart)==0&&p.z>.860f)continue;
   }
   V h=d.cross(t.f);float det=t.e.dot(h);
   if(det<1e-13f)continue;
   V s=p-t.pt[0].p;float u=s.dot(h);
   if(u<0||u>det)continue;
   V q=s.cross(t.e);float v=d.dot(q);
   if(v<0||u+v>det)continue;
   float z=t.f.dot(q);
   if(z>.000025f*det&&z<nearest*det)nearest=z/det;
  }
 }
 return nearest;
}
vector<V> dirs;
float occ(V p,V n,int id){
 n=n.unit();
 V tangent=(fabsf(n.z)<.93f?V{0,0,1}:V{0,1,0}).cross(n).unit(),bitangent=n.cross(tangent);
 V start=p+n*.000075f;
 float ratio=clamp((p.z-.79f)/.10f,0.f,1.f);
 float radius=.034f-.015f*ratio;
 float accum=0;
 for(const V& l:dirs){
  V d=tangent*l.x+bitangent*l.y+n*l.z;
  float s=ray(start,d,radius,id)/radius;
  accum+=(1.f-s)*(1.f-s)*(1.f+2.f*s);
 }
 return accum/dirs.size();
}
struct Grid{float a[64];};
vector<Grid> grid;
atomic<int> nextTri{0};
void worker(){
 for(int id;(id=nextTri.fetch_add(1))<int(tris.size());){
  const Tri &t=tris[id];
  int k=t.chart==0?3:5;
  for(int u=0;u<=k;++u)for(int v=0;v<=k-u;++v){
   float x=float(u)/k,y=float(v)/k,z=1.f-x-y;
   grid[id].a[u*8+v]=occ(t.pt[0].p*z+t.pt[1].p*x+t.pt[2].p*y,
      t.pt[0].n*z+t.pt[1].n*x+t.pt[2].n*y,id);
  }
 }
}
int main(int argc,char**argv){
 if(argc!=4)return 1;
 FILE*file=fopen(argv[1],"rb");if(!file)return 2;
 int dim=0,num=0,nRays=0;fread(&dim,4,1,file);fread(&num,4,1,file);fread(&nRays,4,1,file);
 tris.resize(num);
 for(Tri &t:tris){
  if(fread(t.pt,sizeof(InputV),3,file)!=3||fread(&t.chart,4,1,file)!=1)return 3;
  t.center=(t.pt[0].p+t.pt[1].p+t.pt[2].p)*(1.f/3.f);
  t.e=t.pt[1].p-t.pt[0].p;t.f=t.pt[2].p-t.pt[0].p;
 }
 fclose(file);
 for(int i=0;i<nRays;++i){
  double theta=(i+.13)*2.39996322972865332;float r2=(i+.5f)/nRays;
  dirs.push_back({sqrtf(r2)*float(cos(theta)),sqrtf(r2)*float(sin(theta)),sqrtf(1-r2)});
 }
 build(0,num);grid.resize(num);
 vector<thread> workers;for(int w=0;w<8;++w)workers.emplace_back(worker);
 for(auto &w:workers)w.join();
 for(int map=0;map<2;++map){
  vector<float> tex(dim*dim,-1.f);
  for(int id=0;id<num;++id){
   auto &t=tris[id];if((t.chart!=0)!=bool(map))continue;
   auto &g=grid[id].a;
   auto a=t.pt[0],b=t.pt[1],c=t.pt[2];
   int k=t.chart==0?3:5;
   int x0=int(dim*min({a.u,b.u,c.u})),x1=int(dim*max({a.u,b.u,c.u}));
   int y0=int(dim*min({a.v,b.v,c.v})),y1=int(dim*max({a.v,b.v,c.v}));
   float e=b.u-a.u,f=b.v-a.v,h=c.u-a.u,i=c.v-a.v,det=e*i-f*h;
   for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x){
    float px=(x+.5f)/dim-a.u,py=(y+.5f)/dim-a.v;
    float u=(px*i-py*h)/det,v=(py*e-px*f)/det;
    if(u<0||v<0||u+v>1)continue;
    u*=k;v*=k;
    int ix=min(k-1,int(u)),iy=min(k-1-ix,int(v));float fx=u-ix,fy=v-iy;
    int j=ix*8+iy;
    float val=fx+fy<=1.f||ix+iy==k-1?
      g[j]*(1-fx-fy)+g[j+8]*fx+g[j+1]*fy :
      g[j+9]*(fx+fy-1)+g[j+1]*(1-fx)+g[j+8]*(1-fy);
    tex[y*dim+x]=max(0.f,val);
   }
  }
  FILE*o=fopen(argv[map+2],"wb");if(!o)return 4;
  fwrite(tex.data(),4,tex.size(),o);fclose(o);
 }
 return 0;
}
