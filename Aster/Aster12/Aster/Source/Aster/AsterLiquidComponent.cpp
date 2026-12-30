#include "AsterLiquidComponent.h"
#include "AsterFill.h"

UAsterLiquidComponent::UAsterLiquidComponent()
{
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.bStartWithTickEnabled=true;
    PrimaryComponentTick.TickGroup=TG_PostPhysics;
    SetMobility(EComponentMobility::Movable);
    SetCollisionEnabled(ECollisionEnabled::NoCollision);
}
void UAsterLiquidComponent::BeginPlay()
{
    Super::BeginPlay();
    ResetWater();
}
void UAsterLiquidComponent::TickComponent(float Dt,ELevelTick TickType,FActorComponentTickFunction* TickFunction)
{
    Super::TickComponent(Dt,TickType,TickFunction);
    AdvanceWater(Dt);
}
void UAsterLiquidComponent::ResetWater()
{
    Motion.Reset(GetComponentLocation(),GetComponentQuat());
    Clock=0.;
    LastFill=-1.;
    AdvanceWater(0.);
}
void UAsterLiquidComponent::AdvanceWater(double Dt)
{
    const FVector Scale=GetComponentScale();
    if(Scale.GetMin()<=0. || Scale.GetMax()-Scale.GetMin()>1.e-4*Scale.GetMax())
    {
        if(!bScaleReported) UE_LOG(LogTemp,Warning,TEXT("AsterLiquid requires positive uniform scale on %s"),*GetName());
        bScaleReported=true;
        return;
    }
    if(bScaleReported) { bScaleReported=false; Motion.Reset(GetComponentLocation(),GetComponentQuat()); }
    const double R=FMath::Max(.1,double(BulbRadius));
    const double Neck=FMath::Clamp(double(NeckRadius),.01,.999*R);
    const double Join=FMath::Sqrt(R*R-Neck*Neck);
    const double Base=FMath::Clamp(double(BaseZ),-.9999*R,0.);
    const double Top=FMath::Max(Join+.001,double(StopperZ));
    const FVector4 Shape(R,Neck,Base,Top);
    if(Shape!=Dimensions)
    {
        Dimensions=Shape;
        Profile.Reset(98);
        const double A=FMath::Asin(Base/R), B=FMath::Asin(Join/R);
        for(int32 I=0;I<=96;++I)
        {
            const double T=FMath::Lerp(A,B,double(I)/96.);
            Profile.Emplace(R*FMath::Cos(T),R*FMath::Sin(T));
        }
        Profile.Emplace(Neck,Top);
        LastFill=-1.;
    }
    const FVector O=GetComponentLocation(), Axis=GetUpVector();
    if(!bInertia) Motion.Reset(O,GetComponentQuat());
    WaterNormal=Motion.Step(O,GetComponentQuat(),Dt,FrequencyHz,DampingRatio);
    const double Cosine=FVector::DotProduct(WaterNormal,Axis);
    const double Amount=FMath::Clamp(double(Fill),0.,1.);
    // Rotation symmetry: yaw around the inner profile does not change capacity.
    if(FMath::Abs(Cosine-LastCosine)>1.e-10 || LastFill!=Amount)
    {
        LastCosine=Cosine;
        LastFill=Amount;
        LocalHeight=float(FAsterFill::Height(Profile,GetComponentQuat().UnrotateVector(WaterNormal),Amount));
    }
    if(FMath::IsFinite(Dt) && Dt>0.) Clock+=Dt;
    // One batched update. All lengths except world centre are in authored cm.
    const float Data[]={
        float(WaterNormal.X),float(WaterNormal.Y),float(WaterNormal.Z),LocalHeight,
        float(O.X),float(O.Y),float(O.Z),float(Scale.X),
        float(Axis.X),float(Axis.Y),float(Axis.Z),float(Clock),
        float(R),float(Neck),float(Base),float(Top),
        Dye.R,Dye.G,Dye.B,float(Amount)
    };
    SetCustomPrimitiveDataFloatArray(0,MakeArrayView(Data));
}
