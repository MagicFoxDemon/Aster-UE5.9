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
struct Point {V p,n;float u,v;};
struct Sample {V p,n,g;};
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
    auto geom=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
    auto* vs=(V*)rtcSetNewGeometryBuffer(geom,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,data.size());
    auto* idx=(unsigned*)rtcSetNewGeometryBuffer(geom,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,12,data.size()/3);
    for(size_t i=0;i<data.size();i++){vs[i]=data[i].p;idx[i]=unsigned(i);}
    rtcCommitGeometry(geom);rtcAttachGeometry(scene,geom);rtcReleaseGeometry(geom);
    rtcCommitScene(scene);
    if(rtcGetDeviceError(dev)!=RTC_ERROR_NONE)return 4;
    int texels=0,overlap=0,deg=0;
    vector<Sample> samples(size*size);
    for(size_t k=0;k<data.size();k+=3){
        Point a=data[k], b=data[k+1], c=data[k+2];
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
            auto& rec=samples[y*size+x];
            if(dot(rec.g,rec.g)>.5f){
                if(min({r,s,t})>.001f)overlap++; continue;
            }
            V n=normal(a.n*t+b.n*r+c.n*s);
            if(dot(n,g)<.01f)n=g;
            rec={a.p*t+b.p*r+c.p*s,n,g};
            texels++;
        }
    }
    printf("%d triangles, %d texels with %d overlaps, %d UV zero-area triangles\n",int(data.size()/3),texels,overlap,deg);
    if(overlap>0||texels==0)return 5;
    vector<V> dirs(count);
    for(int i=0;i<count;i++){
        float r=(i+.5f)/count;
        dirs[i]={sqrtf(r)*cosf(i*2.39996323f),sqrtf(r)*sinf(i*2.39996323f),sqrtf(1.f-r)};
    }
    vector<float> result(size*size,-1.f);
    atomic<int> row(0);
    auto trace=[&](){
        for(int y;(y=row.fetch_add(1))<size;){
            if(y%256==0){printf("scanline %d / %d\n",y,size);fflush(stdout);}
            for(int x=0;x<size;x++){
                int i=y*size+x;
                auto s=samples[i];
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
                ray.ray.tnear=.018f; ray.ray.mask=~0u;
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
                result[i]=1.f-blocked/float(max(valid,1));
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
