// Numerical optical-depth lookup for Aster's sky. Input is a procedural
// population of overlapping lobes, periodic in azimuth, with fBm erosion.
// Channels = cloud coverage, upper sky visibility, sun transmittance.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
#include <random>
using namespace std;
constexpr int W=8192,H=1024;
static unsigned char fieldBytes[H][W][3];
static float tex[128][128][128];
static inline float mix(float a,float b,float t){return a+(b-a)*t;}
static inline float cubic(float t){return t*t*(3.f-2.f*t);}
static inline float noise(float x,float y,float z){
    int ax=int(floorf(x)),ay=int(floorf(y)),az=int(floorf(z));
    float fx=cubic(x-ax),fy=cubic(y-ay),fz=cubic(z-az);
    int x0=ax&127,x1=(ax+1)&127,y0=ay&127,y1=(ay+1)&127,z0=az&127,z1=(az+1)&127;
    auto xy=[&](int k){
        return mix(mix(tex[k][y0][x0],tex[k][y0][x1],fx),mix(tex[k][y1][x0],tex[k][y1][x1],fx),fy);};
    return mix(xy(z0),xy(z1),fz);
}
static inline float norm(float x){return min(1.f,max(0.f,x));}
static float turb(float x,float y,float z,float base,int n){
    float a=1.f,v=0.f;
    x*=base;y*=base;z*=base;
    for(int i=0;i<n;++i){
        v+=a*noise(x,y,z);
        float q=(x*.8f+y*.6f)*2.09f;
        y=(y*.8f-x*.6f)*2.09f;
        x=q;z=z*2.09f+5.71f; a*=.56f;
    }
    return v;
}
struct Puff {float x,y,z,r,aspect;};
static vector<Puff> clouds;
int main(){
    mt19937 gen(9564);
    auto rnd=[&](float a,float b){return a+(b-a)*float(gen()>>8)*(1.f/16777216);};
    for(auto& plan:tex) for(auto& row:plan) for(float &v:row) v=rnd(-1,1);
    auto group=[&](float cx,float bottom,float radius,float depth,float aspect){
        auto put=[&](float x,float y,float z,float r,float h){
            clouds.push_back({x,y,z,r,h});};
        put(cx,bottom+.76f*radius*aspect,depth,radius,aspect);
        for(int k=0;k<26;k++){
            float t=rnd(-1.75f,1.75f);
            float r=radius*rnd(.17f,.58f);
            float y=bottom+max(.26f*r, radius*aspect*(1.2f-abs(t)*.64f)*rnd(.36f,1.34f));
            put(cx+t*radius,y,depth+rnd(-.6f,.85f)*radius,r,aspect*rnd(.45f,1.1f));
        }
    };
    for(float a=-163;a<172;a+=rnd(6,15)) group(a,rnd(.0f,2.f),rnd(1.5f,4.5f),2.f,.6f);
    for(float x:{-143.f,-107.f,-78.f,-43.f,-22.f,18.f,48.f,84.f,127.f,154.f}){
        float r=rnd(4,8.5f);
        group(x,rnd(1.8f,5.f),r,0,1.1f);
        group(x+r*.9f,3.4f,r*.65f,-1.f,.87f);
        group(x-r*1.28f,2.4f,r*.46f,1.f,.72f);
    }
    group(-38,9.3f,6.f,3.f,1.12f);
    group(22,7.6f,5.6f,3.1f,1.31f);
    group(-14,5.4f,3.6f,0,.94f);
    group(-65,4.4f,4.4f,0,.78f);
    group(7.8f,4.8f,3.f,-3.f,.56f);
    #pragma omp parallel for schedule(dynamic,8) num_threads(12)
    for(int ix=0;ix<W;ix++){
        float x=(ix+.5f)*360.f/W-180.f;
        vector<Puff> band;
        for(auto q:clouds) if(abs(q.x-x)<q.r+2.4f) band.push_back(q);
        for(int iy=0;iy<H;iy++){
            float y=40.f-(iy+.5f)*45.f/H;
            float mask=0.f,lit=0.f,tau=0.f;
            if(y<29.f){
                float ax=x+turb(x,y,0,.31f,5)*.62f;
                float ay=y+turb(y,x,7,.38f,5)*.61f;
                const float er=turb(x,y,19,.93f,6)*.42f;
                float best=-1.f,depth=100.f,surface=0.f;
                for(auto q:band){
                    float dx=ax-q.x,dy=(ay-q.y)/q.aspect;
                    float h=q.r*q.r-dx*dx-dy*dy;
                    float w=h/(q.r*2.f)+er*min(1.f,q.r*.64f);
                    best=max(best,w);
                    if(w>-.16f){
                        float z=q.z-sqrtf(max(0.f,2.f*q.r*w));
                        if(z<depth){depth=z;surface=(dy/q.r)*.4f+.54f;}
                    }
                }
                if(best>-.14f){
                    mask=cubic(norm((best+.14f)*2.25f))*norm((y+.4f)*.56f);
                    float nx=ax+depth*.04f,ny=ay;
                    float g=turb(nx,ny,depth*.29f,.51f,6);
                    float ao=0.f;
                    for(auto q:band){
                        float dx=nx-q.x,dz=depth-q.z;
                        float dy=std::max(0.f,ny-q.y)/q.aspect;
                        float oc=q.r-sqrtf(dx*dx+dy*dy+dz*dz);
                        ao=max(ao,oc);
                    }
                    float sky=.53f*surface+.11f+.42f*norm(y*.078f)+g*.159f-ao*.21f;
                    lit=norm(sky);tau=expf(-1.07f*max(0.f,best+.15f));
                }
            }
            float cir=turb(x+y*1.4f,y*6.3f,22.3f,.061f,6);
            float veil=norm(cir*1.09f-.56f)*norm((y-3)*.13f)*.41f;
            if(veil>mask){mask=veil;lit=.83f;tau=.85f;}
            float fade=norm((180.f-abs(x))/8.f)*norm((40.f-y)/6.f);
            fieldBytes[iy][ix][2]=(unsigned char)(mask*fade*255.f+.5f);
            fieldBytes[iy][ix][1]=(unsigned char)(lit*255.f+.5f);
            fieldBytes[iy][ix][0]=(unsigned char)(tau*255.f+.5f);
        }
    }
    unsigned char header[18]={0,0,2,0,0,0,0,0,0,0,0,0,W&255,W>>8,H&255,H>>8,24,32};
    FILE* file=fopen("AsterCloudField.tga","wb");
    if(!file) return 1;
    fwrite(header,1,18,file);fwrite(fieldBytes,1,sizeof(fieldBytes),file);fclose(file);
    return 0;
}
