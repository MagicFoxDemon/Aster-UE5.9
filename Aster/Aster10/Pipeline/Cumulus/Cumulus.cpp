// Offline 3D cumulus field for the Terrace sky. No external image inputs.
// In the panorama, +X is camera right, +Y is altitude, +Z is away from the observer.
// The angular density domain wraps across azimuth, with the observer at Z = -infinity.
#include <cstdint>
#include <cmath>
#include <algorithm>
#include <vector>
#include <array>
#include <random>
#include <cstdio>
#include <chrono>
#include <thread>
#include <atomic>

namespace {
constexpr int W=8192, H=1024, Z=128;
constexpr float XY=360.f/W, DZ=.21875f;
constexpr float PI=3.141592653589793f;
using Byte=unsigned char;
struct Channels { Byte r,g,b,a; };
static_assert(sizeof(Channels)==4);
struct Puff {float x,y,z,ix,iy,iz,r,base,amp;};
struct Cell { Byte d[Z]; };
struct Shape { float x,base,h,w,lean,depth; };
std::vector<Puff> all;
std::vector<Cell> volume;
std::vector<Channels> tower, lobes;
std::mt19937 rnd(0x2BA45Au);
float tex[64][64][64];
float randomf(float a,float b) {return a+(b-a)*float(rnd()>>8)*(1.f/16777216.f);}
float sq(float a){return a*a;}
float sat(float a){return std::clamp(a,0.f,1.f);}
float hermite(float t){return t*t*(3.f-2.f*t);}
float smooth(float a,float b,float x){return hermite(sat((x-a)/(b-a)));}
Byte bytef(float x){return Byte(255.f*sat(x)+.5f);}
float blend(float a,float b,float t){return a+(b-a)*t;}
float wrap(float a){return a - 360.f*std::floor((a+180.f)/360.f);}
float value(float x,float y,float z) {
    const int i=int(std::floor(x)),j=int(std::floor(y)),k=int(std::floor(z));
    const float u=hermite(x-i),v=hermite(y-j),w=hermite(z-k);
    auto plane=[&](int n){
        const auto &p=tex[n&63];
        int l=i&63,r=(i+1)&63;
        return blend(blend(p[j&63][l],p[j&63][r],u),blend(p[(j+1)&63][l],p[(j+1)&63][r],u),v);
    };
    return blend(plane(k),plane(k+1),w);
}
float fbm(float x,float y,float z,int layers=4) {
    float sum=0.f, weight=1.f;
    for(int n=0;n<layers;n++){
        sum+=value(x,y,z)*weight;
        x=x*2.f+7.175f;y=y*2.f+9.625f;z=z*2.f-6.378f;
        weight*=.517f;
    }
    return sum;
}
void puff(float x,float y,float z,float a,float b,float c,float floor,float amp=1.f) {
    all.push_back({x,y,z,1.f/a,1.f/b,1.f/c,std::min({a,b,c}),floor,amp});
}
void boil(float x,float y,float z,float a,float b,float c,float base,int n) {
    puff(x,y,z,a,b,c,base);
    // Sweeping arcs of secondary puffs break up broad illuminated caps.
    float begin=randomf(-.25f,.2f);
    for(int k=0;k<n;k++) {
        float angle=begin+3.7f*(k+randomf(.05f,.95f))/n-.26f;
        float t=randomf(-1.f,.58f),s=std::sqrt(std::max(0.f,1.f-t*t));
        float q=randomf(.148f,.453f);
        float r=randomf(.58f,.94f);
        float cx=x+a*r*s*std::cos(angle), cy=y+b*r*s*std::sin(angle), cz=z+c*t*.94f;
        float rw=q*a, rh=q*b*randomf(.72f,1.25f), rd=q*c;
        puff(cx,cy,cz,rw,rh,rd,base);
        if(k%3!=1)for(int m=0;m<4;m++) {
            float theta=randomf(-.28f,3.1f),rr=randomf(.62f,1.f),v=randomf(.19f,.44f);
            puff(cx+rw*rr*std::cos(theta),cy+rh*rr*std::sin(theta),cz+rd*randomf(-.76f,.25f),
                 rw*v,rh*v,rd*v,base,randomf(.74f,1.f));
        }
    }
}
void cumulus(Shape s) {
    const float x=s.x,y=s.base,z=s.depth,h=s.h,w=s.w;
    // Low broad shelf, scalloped underside just above the condensation level.
    puff(x,y+.084f*h,z,w*.94f,h*.137f,.59f*w,y);
    for(int k=-3;k<=3;k++){
        float r=randomf(.185f,.355f),l=randomf(.09f,.22f);
        boil(x+w*k*.274f,y+h*randomf(.07f,.153f),z+randomf(-1.65f,.8f),w*r,h*l,w*r,y,7);
    }
    // One asymmetric central tower, a secondary stack and a foreground cuff.
    float tilt=.5f+.5f*std::sin(x*.382f);
    float crown=.5f+.5f*std::cos(x*.551f);
    float wind=s.lean*(1.f+.81f*tilt);
    float shoulder=wind>0.f?-1.f:1.f;
    boil(x+.21f*wind,y+.32f*h,z,w*.65f,h*.304f,w*.51f,y,19);
    boil(x+.63f*wind,y+.55f*h,z+.72f,w*(.426f+.11f*crown),h*.301f,w*.45f,y,22);
    boil(x+wind,y+(.785f+.041f*tilt)*h,z+.64f,w*(.314f+.261f*crown),h*(.225f-.073f*crown),w*.36f,y+.07f*h,21);
    boil(x+shoulder*w*.436f,y+(.323f+.19f*tilt)*h,z+1.4f,w*.347f,h*randomf(.166f,.306f),w*.3f,y,15);
    boil(x-shoulder*w*.534f,y+.28f*h,z-1.34f,w*.265f,h*.175f,w*.25f,y,12);
    for(int k=0;k<10;k++){
        float band=randomf(.11f,.654f);
        float jitter=randomf(-.53f,.53f)*(1.17f-band);
        float breadth=randomf(.102f,.246f);
        boil(x+jitter*w+band*wind,y+band*h,z-.374f*w+randomf(-1.4f,.1f),w*breadth,h*breadth*.82f,w*breadth,y,8);
    }
    // Detached, lower shreds lean into the wind. They share the same cloud base.
    for(int k=-1;k<=1;k+=2)for(int m=0;m<4;m++) {
        float r=w*randomf(.044f,.173f);
        boil(x+k*w*randomf(.94f,1.42f),y+h*randomf(.027f,.146f),z+randomf(-2.f,2.f),r,r*randomf(.24f,.59f),r*.84f,y,7);
    }
}
void makeClouds() {
    for(auto& slab:tex)for(auto& row:slab)for(float& n:row)n=randomf(-1.f,1.f);
    // Deliberate windows around the portrait axes and the low western sun.
    const Shape mainBanks[]={
        {-173.4f,2.2f,9.1f,7.5f,1.15f,-1.5f},
        {-157.3f,2.5f,19.3f,16.5f,-1.89f,1.f},
        {-137.1f,1.3f,9.5f,10.9f,.54f,-.9f},
        {-106.7f,3.5f,20.1f,18.4f,1.18f,1.7f},
        {-94.4f,2.1f,10.9f,7.62f,-.75f,-1.21f},
        {-75.3f,2.8f,15.4f,8.3f,-1.17f,.4f},
        {-57.1f,1.76f,11.4f,12.f,1.21f,-1.1f},
        {-44.9f,2.18f,22.1f,14.9f,3.26f,.42f},
        {-36.3f,2.28f,10.3f,6.43f,-.88f,-1.9f},
        {-9.7f,2.88f,9.65f,10.5f,-2.15f,.65f},
        {4.15f,1.72f,7.45f,8.4f,1.24f,-1.35f},
        {16.2f,2.015f,14.5f,10.25f,-.66f,1.61f},
        {30.58f,2.54f,24.52f,15.5f,-1.32f,.56f},
        {42.8f,2.31f,12.02f,8.1f,1.24f,-.84f},
        {55.62f,1.9f,7.14f,13.f,1.43f,.35f},
        {82.63f,3.51f,15.86f,13.62f,-3.72f,.7f},
        {92.1f,1.88f,8.56f,5.61f,.91f,-1.3f},
        {110.21f,2.52f,11.5f,14.05f,-1.79f,-.4f},
        {128.4f,1.9f,12.45f,12.54f,-1.218f,1.74f},
        {139.3f,2.34f,18.65f,15.23f,1.2f,-.66f},
        {174.52f,2.72f,9.2f,9.82f,-1.22f,1.48f}
    };
    for(const Shape& s:mainBanks)cumulus(s);
    for(float x=-179.15f;x<180.f;x+=randomf(3.8f,8.25f)) {
        float y=randomf(.58f,2.42f),w=randomf(.98f,3.86f),b=randomf(.45f,1.98f);
        if(std::abs(x+25)<7) b*=.49f;
        boil(x,y,5.f,w,b,w*.875f,.5f,15);
    }
    for(int m=0;m<62;m++) {
        float x=randomf(-180.f,180.f),y=randomf(3.44f,9.7f);
        if(std::abs(x+25.f)<6.5f)continue;
        float w=randomf(.52f,1.93f);
        boil(x,y,7.46f,w,w*randomf(.22f,.61f),w*.78f,y-.36f,6);
    }
    // Secondary rising cells and broad downwind shoulders differentiate the banks.
    boil(-44.72f,14.10f,.76f,3.24f,4.46f,3.23f,4.2f,22);
    boil(-34.20f,17.33f,1.76f,3.33f,4.14f,3.68f,6.4f,29);
    boil(-36.35f,19.34f,2.11f,3.23f,3.64f,2.68f,6.4f,13);
    boil(-9.f,10.38f,2.72f,3.16f,2.54f,3.9f,3.1f,16);
    boil(9.7f,9.23f,4.f,3.29f,2.44f,3.33f,4.f,12);
    boil(34.38f,19.27f,.67f,4.35f,4.72f,4.51f,9.f,18);
    boil(37.41f,15.8f,2.7f,2.65f,3.7f,2.82f,7.f,20);
    boil(78.6f,19.83f,-2.08f,3.54f,3.62f,3.34f,8.2f,14);
    boil(113.f,13.02f,-1.f,3.95f,3.77f,2.86f,5.5f,19);
}
template<class F> void parallel(int count,F fn) {
    std::atomic<int> next(0);
    std::vector<std::thread> workers;
    for(int t=0;t<12;++t)workers.emplace_back([&](){
        for(;;){
            int index=next++;
            if(index>=count)break;
            fn(index);
        }
    });
    for(auto& worker:workers) worker.join();
}
Cell& at(int x,int y){return volume[size_t(y)*W+(x&(W-1))];}
void rasterize() {
    // Candidate lists stay immutable during rasterization. Each occupied cell
    // integrates the union of ellipsoids with three-dimensional turbulent erosion.
    constexpr int step=16,nx=W/step,ny=H/step;
    std::vector<std::vector<Puff>> tables(nx*ny);
    for(auto b:all){
        int x0=int(std::floor((b.x+180.f-1.f/b.ix-1.125f)/(XY*step)));
        int x1=int(std::floor((b.x+180.f+1.f/b.ix+1.125f)/(XY*step)));
        int y0=int(std::floor((40.f-b.y-1.f/b.iy-1.125f)/(XY*step)));
        int y1=int(std::floor((40.f-b.y+1.f/b.iy+1.125f)/(XY*step)));
        for(int j=std::max(0,y0);j<=std::min(ny-1,y1);j++)for(int i=x0;i<=x1;i++)
            tables[j*nx+(i&(nx-1))].push_back(b);
    }
    parallel(ny,[&](int j){
        for(int i=0;i<nx;i++){
            const auto& group=tables[j*nx+i];
            if(group.empty())continue;
            for(int iy=j*step;iy<(j+1)*step;iy++)for(int ix=i*step;ix<(i+1)*step;ix++){
                const float x=(ix+.5f)*XY-180.f, y=40.f-(iy+.5f)*XY;
                const float u=x*(128.f/360.f),v=y*.348f;
                float er=fbm(u*2.f,v*2.f,22.24f,4)*.215f;
                float ax=x+fbm(u,v,4.075f,5)*.372f+er*.291f;
                float ay=y+fbm(u,v,11.35f,5)*.344f+er*.221f;
                float floorY=y+.117f*fbm(u*2.f,v*4.f,13.92f,4);
                float profile[Z]={};
                int z0=Z,z1=-1;
                for(const auto& b:group){
                    float dx=wrap(ax-b.x)*b.ix,dy=(ay-b.y)*b.iy;
                    float h=1.f-sq(dx)-sq(dy);
                    float clip=smooth(b.base-.135f,b.base+.325f,floorY);
                    if(h<=0.f||clip<=0.f)continue;
                    float span=std::sqrt(h)/b.iz;
                    int a=std::max(0,int((b.z-span)/DZ+Z*.5f));
                    int e=std::min(Z-1,int((b.z+span)/DZ+Z*.5f));
                    z0=std::min(z0,a);z1=std::max(z1,e);
                    for(int k=a;k<=e;k++){
                        float delta=((k+.5f-Z*.5f)*DZ-b.z)*b.iz;
                        float d=h-sq(delta);
                        float core=sat(d*std::max(1.48f,b.r*1.224f));
                        profile[k]=std::max(profile[k],core*clip*b.amp);
                    }
                }
                Cell& dest=at(ix,iy);
                float gap=smooth(3.85f,5.25f,std::abs(x+25.f));
                float window=1.f-(1.f-gap)*smooth(2.9f,4.0f,y)*(1.f-smooth(9.6f,11.2f,y));
                for(int k=z0;k<=z1;k++){
                    if(profile[k]<=0.f)continue;
                    float z=(k+.5f-Z*.5f)*DZ;
                    float turb=fbm(u*2.f+.15f*z,v*2.f,z*.47f+5.5f,4);
                    float detail=fbm(u*8.f+z*.255f,v*8.f,31.f+.86f*z,3);
                    float erosion=std::max(0.f,.19f+.205f*turb+.098f*detail+.315f*er);
                    float rho=smooth(.015f,.662f,profile[k]-erosion);
                    dest.d[k]=bytef(rho*window*(.884f-.111f*turb-.041f*detail));
                }
            }
        }
    });
}
// Tri-linear extinction sampling, regular first steps and longer far steps.
// An oblique direction is also sampled for every lobe to soften narrow penumbrae.
float density(float fx,float fy,float fz) {
    if(fy<0.f||fy>=H-1||fz<0.f||fz>=Z-1)return 0.f;
    int x=int(std::floor(fx)),y=int(fy),z=int(fz);
    float t=fz-z;
    auto sample=[&](int i,int j){
        auto &c=at(i,j);
        return blend(c.d[z],c.d[z+1],t);
    };
    return blend(blend(sample(x,y),sample(x+1,y),fx-x),
                 blend(sample(x,y+1),sample(x+1,y+1),fx-x),fy-y)*(1.f/255.f);
}
float lightRay(float x,float y,float z,float dx,float dy,float dz) {
    float optical=0.f;
    float l=.108f;
    for(float s=.063f;s<14.75f && optical<6.5f;s+=l) {
        optical+=l*density(x+dx*s/XY,y-dy*s/XY,z+dz*s/DZ);
        l=std::min(l*1.22f,.91f);
    }
    return std::exp(-optical*.85f);
}
void shading() {
    parallel(H,[&](int row){
        for(int ix=0;ix<W;ix++){
            const auto& d=at(ix,row);
            float tau=0.f;
            for(Byte raw:d.d) tau+=raw;
            const int index=row*W+ix;
            if(tau==0.f){tower[index]={0,0,255,128};lobes[index]={255,255,255,255};continue;}
            const float total=tau*DZ/255.f;
            // Optical quantiles inside the first visible cloud. We recover the
            // Z coordinate within a slice rather than snapping to a voxel centre.
            float l=0.f,r=0.f,u=0.f,f=0.f,openness=0.f;
            float frontZ=0.f;
            const float weights[]={.46f,.36f,.18f};
            const float quantiles[]={.132f,.487f,1.105f};
            for(int sample=0;sample<3;sample++){
                float mass=0.f;
                float goal=quantiles[sample]*total/(total+1.27f);
                float z=0.f;
                for(int k=0;k<Z;k++){
                    float next=mass+d.d[k]*DZ/255.f;
                    if(next>goal){z=k-.5f+(goal-mass)/(next-mass);break;}
                    mass=next;
                }
                float w=weights[sample];
                float a=lightRay(float(ix),float(row),z,-.997f,.074f,0.f);
                float b=lightRay(float(ix),float(row),z,.997f,.074f,0.f);
                float c=lightRay(float(ix),float(row),z,0.f,1.f,0.f);
                float g=lightRay(float(ix),float(row),z,-.686f,.514f,-.515f);
                float h=lightRay(float(ix),float(row),z,.686f,.514f,-.515f);
                float k=lightRay(float(ix),float(row),z,0.f,.282f,-.959f);
                float e=lightRay(float(ix),float(row),z,0.f,.705f,-.709f);
                l+=w*(a*.68f+g*.32f);
                r+=w*(b*.68f+h*.32f);
                u+=w*(c*.74f+e*.26f);
                f+=w*(k*.59f+(g+h)*.205f);
                openness+=w*(c*.385f+e*.302f+(g+h)*.1565f);
                frontZ+=w*z;
            }
            const float x=(ix+.5f)*XY-180.f,y=40.f-(row+.5f)*XY,z=(frontZ+.5f-Z*.5f)*DZ;
            float altitude=smooth(1.62f,16.5f,y);
            float local=fbm(x*(128.f/360.f)*5.f+z*.05f,y*2.03f,z*.376f,4);
            float high=fbm(x*(128.f/360.f)*13.f,y*4.81f,27.2f+.186f*z,3);
            float folds=.136f*local+.103f*high+.104f*(l-r)*local;
            float sky=.044f+.682f*openness+.205f*altitude+.107f*f+.029f*local;
            float coverage=1.f-std::exp(-1.544f*total);
            float transmission=std::exp(-.634f*total);
            tower[index]={bytef(coverage),bytef(sky),bytef(transmission),bytef(.5f+folds)};
            lobes[index]={bytef(l),bytef(r),bytef(u),bytef(f)};
        }
    });
}
bool save(const char* name,const std::vector<Channels>& data){
    Byte head[18]={0,0,2,0,0,0,0,0,0,0,0,0,W&255,W>>8,H&255,H>>8,32,40};
    FILE* file=std::fopen(name,"wb");
    if(!file)return false;
    bool ok=std::fwrite(head,sizeof(head),1,file)==1;
    std::vector<Channels> row(W);
    for(int y=0;y<H;y++){
        for(int x=0;x<W;x++){
            auto v=data[y*W+x];std::swap(v.r,v.b);row[x]=v;
        }
        if(std::fwrite(row.data(),sizeof(Channels),W,file)!=W)ok=false;
    }
    if(std::fclose(file))ok=false;
    return ok;
}
}
int main(){
    auto begin=std::chrono::steady_clock::now();
    auto mark=[&](const char* step){
        double time=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
        std::printf("%s: %.1f s\n",step,time);std::fflush(stdout);
    };
    makeClouds();
    std::printf("%zu billows\n",all.size());
    volume.resize(size_t(W)*H);
    tower.resize(size_t(W)*H); lobes.resize(size_t(W)*H);
    mark("allocated");
    rasterize();
    mark("voxel field");
    shading();
    mark("optical fields");
    if(!save("Tower.tga",tower)||!save("SunLobes.tga",lobes))return 1;
    mark("done");
    return 0;
}
