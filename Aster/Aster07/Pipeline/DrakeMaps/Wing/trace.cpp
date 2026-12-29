// Direction-independent receiver-space visibility on triangle UVs; Embree 4.
#include <embree4/rtcore.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <vector>
#include <fstream>
using namespace std;
struct V {
    float x,y,z;
    V operator + (V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator - (V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator * (float s) const {return {x*s,y*s,z*s};}
};
static float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static V normal(V a){return a*(1.f/sqrtf(max(1.e-24f,dot(a,a))));}
static V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
struct Point {V p,n;float u,v;float group,receiver,thickness,id;};
struct Sample {V p,n,g;unsigned mask;int next;float thickness,id;};
// On membrane texels measure distance to actual leading-edge/finger triangles.
// All positions are Blender rest coordinates in millimetres.
struct Face {V a,b,c,lo,hi,n;};
static float sq(V p){return dot(p,p);}
static float segment(V p,V a,V b){
    V d=b-a;
    return sq(p-(a+d*clamp(dot(p-a,d)/max(1.e-20f,sq(d)),0.f,1.f)));
}
static float triangle(V p,const Face& f){
    V a=f.a,b=f.b,c=f.c;
    float d=dot(f.n,p-a);
    V q=p-f.n*d;
    if(dot(cross(b-a,q-a),f.n)>=0 && dot(cross(c-b,q-b),f.n)>=0 && dot(cross(a-c,q-c),f.n)>=0)return d*d;
    return min({segment(p,a,b),segment(p,b,c),segment(p,c,a)});
}
static V vmin(V a,V b){return {min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
static V vmax(V a,V b){return {max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
struct Grid{
    // Fixed domain checked before export for the single positive-X wing.
    static constexpr float falloff=14.f;
    vector<Face> faces;
    vector<vector<size_t>> cells;
    int cell(float f){return clamp(int(f*.1f),0,47);}
    size_t addr(int x,int y,int z)const{return (z*48+y)*48+x;}
    Grid(const vector<Point>& data):cells(48*48*48){
        V pad={falloff,falloff,falloff};
        for(size_t k=0;k<data.size();k+=3){
            if(data[k].id!=128.f)continue;
            V a=data[k].p,b=data[k+1].p,c=data[k+2].p;
            V lo=vmin(a,vmin(b,c)),hi=vmax(a,vmax(b,c));
            faces.push_back({a,b,c,lo,hi,normal(cross(b-a,c-a))});
            lo=lo-pad;hi=hi+pad;
            for(int z=cell(lo.z-400);z<=cell(hi.z-400);z++)
            for(int y=cell(lo.y);y<=cell(hi.y);y++)
            for(int x=cell(lo.x);x<=cell(hi.x);x++)
                cells[addr(x,y,z)].push_back(faces.size()-1);
        }
    }
    float gate(V p) {
        float lim=falloff*falloff;
        for(auto k:cells[addr(cell(p.x),cell(p.y),cell(p.z-400))]){
            const auto& f=faces[k];
            if(sq(vmax(f.lo,vmin(f.hi,p))-p)>=lim)continue;
            lim=min(lim,triangle(p,f));
            if(lim<.25f)return 0;
        }
        float t=clamp((sqrtf(lim)-.65f)/(falloff-.65f),0.f,1.f);
        return t*t*(3.f-2.f*t);
    }
};
extern "C" __declspec(dllexport) int runBake(int argc,char** argv){
    if(argc!=7)return 1;
    const int size=atoi(argv[3]),count=atoi(argv[4]),workers=min(8,max(1,atoi(argv[6])));
    const float radius=float(atof(argv[5]));
    ifstream src(argv[1],ios::binary|ios::ate);
    if(!src)return 2;
    vector<Point> data(size_t(src.tellg())/sizeof(Point));
    src.seekg(0); src.read(reinterpret_cast<char*>(data.data()),data.size()*sizeof(Point));src.close();
    RTCDevice dev=rtcNewDevice("threads=8");
    if(!dev)return 3;
    RTCScene scene=rtcNewScene(dev);
    if(!rtcGetDeviceProperty(dev,RTC_DEVICE_PROPERTY_RAY_MASK_SUPPORTED))return 7;
    for(int group=0;group<24;group++) {
    size_t groupSize=0;
    for(auto &p:data) if(int(p.group)==group) ++groupSize;
    if(!groupSize)continue;
    auto geom=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
    rtcSetGeometryMask(geom,1u<<group);
    auto* vs=(V*)rtcSetNewGeometryBuffer(geom,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,groupSize);
    auto* idx=(unsigned*)rtcSetNewGeometryBuffer(geom,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,12,groupSize/3);
    size_t next=0;
    for(auto &p:data) if(int(p.group)==group){vs[next]=p.p;idx[next]=unsigned(next);next++;}
    rtcCommitGeometry(geom);rtcAttachGeometry(scene,geom);rtcReleaseGeometry(geom);
    }
    rtcCommitScene(scene);
    if(rtcGetDeviceError(dev)!=RTC_ERROR_NONE)return 4;
    Grid grid(data);
    int texels=0,overlap=0,deg=0;
    vector<Sample> samples;
    samples.reserve(size*size);
    vector<int> head(size*size,-1);
    for(size_t k=0;k<data.size();k+=3){
        Point a=data[k], b=data[k+1], c=data[k+2]; if(!a.receiver)continue;
        float u0=a.u*size,v0=a.v*size,u1=b.u*size,v1=b.v*size,u2=c.u*size,v2=c.v*size;
        float det=(u1-u0)*(v2-v0)-(v1-v0)*(u2-u0);
        if(abs(det)<1.e-9f){deg++;continue;}
        V g=normal(cross(b.p-a.p,c.p-a.p));
        for(int y=int(min({v0,v1,v2})); y<=int(max({v0,v1,v2})); y++)
        for(int x=int(min({u0,u1,u2})); x<=int(max({u0,u1,u2})); x++){
            float r=((x+.5f-u0)*(v2-v0)-(y+.5f-v0)*(u2-u0))/det;
            float s=((u1-u0)*(y+.5f-v0)-(v1-v0)*(x+.5f-u0))/det;
            float t=1.f-r-s;
            if(min({r,s,t})<-.0001f)continue;
            int j=y*size+x;
            V p=a.p*t+b.p*r+c.p*s;
            V n=normal(a.n*t+b.n*r+c.n*s);
            if(dot(n,g)<.01f)n=g;
            bool duplicate=false;
            for(int h=head[j];h!=-1;h=samples[h].next) {
                V dp=samples[h].p-p;
                if(dot(dp,dp)<1e-6f && dot(samples[h].n,n)>.995f){duplicate=true;break;}
            }
            if(duplicate)continue;
            if(head[j]<0)texels++;else overlap++;
            samples.push_back({p,n,g,1u<<int(a.group),head[j],a.thickness*t+b.thickness*r+c.thickness*s,a.id});
            head[j]=int(samples.size())-1;
        }
    }
    printf("%d triangles, %d texels with %d overlaps, %d UV zero-area triangles\n",int(data.size()/3),texels,overlap,deg);
    if(texels==0||deg)return 5;
    vector<V> dirs(count);
    for(int i=0;i<count;i++){
        float r=(i+.5f)/count;
        dirs[i]={sqrtf(r)*cosf(i*2.39996323f),sqrtf(r)*sinf(i*2.39996323f),sqrtf(1.f-r)};
    }
    vector<float> result(5*size*size,0.f);
    atomic<int> row(0);
    auto trace=[&](){
        for(int y;(y=row.fetch_add(1))<size;){
            
            for(int x=0;x<size;x++){
                int i=y*size+x;
                for(int h=head[i];h!=-1;h=samples[h].next){
                auto s=samples[h];
                if(dot(s.g,s.g)<.5f)continue;
                float theta=6.2831853f*fmodf(.754877666f*float(x)+.569840296f*float(y),1.f);
                V z=s.n;
                V tx=normal(cross(abs(z.z)<.92?V{0,0,1}:V{1,0,0},z));
                V X=tx*cosf(theta)+cross(z,tx)*sinf(theta);
                V Y=cross(z,X);
                V org=s.p+s.g*.025f;
                float blocked=0;
                int valid=0;
                RTCRayHit ray{};
                ray.ray.org_x=org.x;ray.ray.org_y=org.y;ray.ray.org_z=org.z;
                ray.ray.tnear=.018f; ray.ray.mask=s.mask;
                for(auto dir:dirs){
                    V d=X*dir.x+Y*dir.y+z*dir.z;
                    if(dot(d,s.g)<.0001f)continue;
                    valid++;
                    ray.ray.dir_x=d.x;ray.ray.dir_y=d.y;ray.ray.dir_z=d.z;
                    ray.ray.tfar=radius; ray.hit.geomID=RTC_INVALID_GEOMETRY_ID;
                    rtcIntersect1(scene,&ray);
                    if(ray.hit.geomID!=RTC_INVALID_GEOMETRY_ID){
                        float v=ray.ray.tfar/radius;
                        blocked+=1.f-v*v*(3.f-2.f*v);
                    }
                }
                result[5*i]+=1.f-blocked/float(max(valid,1));result[5*i+1]+=1;
                result[5*i+2]+=s.thickness;
                result[5*i+3]+=(s.id==64.f?grid.gate(s.p):0.f);
                result[5*i+4]+=s.id;
                }
            }
        }
    };
    vector<thread> threads;
    for(int i=0;i<workers;i++)threads.emplace_back(trace);
    for(auto& t:threads)t.join();
    rtcReleaseScene(scene);rtcReleaseDevice(dev);
    ofstream dst(argv[2],ios::binary);
    dst.write((const char*)result.data(),result.size()*sizeof(float));return dst?0:6;
}
