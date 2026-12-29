// Aster Dayroom. All dimensions are centimetres relative to the doorway.
// Single geometry shared by both takes. No room bounds are sent to the meter.
#include "Components/InstancedStaticMeshComponent.h"

void AAsterMode::BuildDayroom(const FVector& Base)
{
    // Batch by material, primitive and collision profile. Only architectural
    // solids obstruct visibility probes. Small fittings have no query bodies.
    struct FRoomBatch
    {
        FString Shape, Finish;
        bool bSolid=false;
        TArray<FTransform> Poses;
    };
    TMap<FString,FRoomBatch> Groups;
    auto Place=[&](const char* Colour, double X,double Y,double Z,double DX,double DY,double DZ,
                   const char* Geo="Cube",double Yaw=0.,double Pitch=0.,double Roll=0.,bool Solid=false)
    {
        const FString Finish=ANSI_TO_TCHAR(Colour);
        const FString Shape=ANSI_TO_TCHAR(Geo);
        auto& Group=Groups.FindOrAdd(Shape+TEXT("_")+Finish+(Solid?TEXT("_solid"):TEXT("_detail")));
        Group.Finish=Finish;
        Group.Shape=Shape;
        Group.bSolid=Solid;
        Group.Poses.Emplace(FRotator(Pitch,Yaw,Roll).Quaternion(),FVector(X,Y,Z),FVector(DX,DY,DZ)*.01);
    };
    auto Block=[&](const char* Colour,double X,double Y,double Z,double DX,double DY,double DZ)
    {
        Place(Colour,X,Y,Z,DX,DY,DZ,"Cube",0.,0.,0.,true);
    };
    auto Round=[&](const char* Colour,double X,double Y,double Z,double D,double H)
    {
        Place(Colour,X,Y,Z,D,D,H,"Cylinder");
    };
    auto Pot=[&](double X,double Y,double Z,double S)
    {
        Round("Snow",X,Y,Z+9*S,S*21.,18*S);
        Round("Sea",X,Y,Z+16*S,S*22.,3*S);
        Round("Walnut",X,Y,Z+18*S,S*19.,1.4*S);
        for(int j=0;j<9;++j)
        {
            const double A=2.4*j;
            Place(j%3?"Leaf":"Mint",X+S*7*FMath::Cos(A),Y+S*7*FMath::Sin(A),
                  Z+S*(26.+j*.8),S*27,S*9,S*3,"Sphere",A*57.29578,33.+j*4.);
        }
    };

    // The roof and four walls are solids, including the returns around the
    // entrance. The clear opening spans -87 to +273 along X.
    Block("Walnut",64,-363,-22.,562,735,43);
    Block("Night",64,-363,317,562,738,48);
    Block("Slate",-198,-361,147,42,728,298);
    Block("Night",323,-361,147,44,728,298);
    Block("Rain",64,-711,147,562,42,298);
    Block("Slate",-153,-13,147,132,34,298);
    Block("Slate",309,-13,147,72,34,298);
    Block("Slate",93,-13,270,360,34,54);
    for(int i=0;i<18;++i)
        Place(i%4?"Oak":"Walnut",-167+i*27,-350,-.25,26.8,695,.5);
    for(double X:{-88.,275.})
    {
        Block("Walnut",X,-9.,128.,12.,32.,256.);
        Place("Honey",X+5.,7.4,133.,2.,1.,227.);
        Place("Oak",X,-9.,21.,14.,34.,42.);
    }
    Place("Oak",92.,-7.,246.,375.,38.,14.);
    Place("Honey",92.,-.5,.4,363.,3.,.8);
    for(int i=0;i<6;++i)
        Place("Oak",56.,-80.-112.*i,286.,480.,12.,20.);

    // Six dark oak bays. Stagger trim colours and book heights to keep fine
    // detail away from the faces and avoid a grid of identical bright spines.
    FRandomStream Rand(3919);
    const char* Spines[]={"Sea","Linen","Slate","Clay","Oak","Night","Paper","Walnut","Rain","Sea","Slab","Steel"};
    for(int bay=0;bay<6;++bay)
    {
        const double Y=-96.-105.*bay;
        Place("Walnut",-174.,Y,132.,5.,105.,264.);
        Place("Night",-170.,Y,148.,3.,98.,210.);
        for(double D:{-50.,50.})
        {
            Place("Walnut",-154.,Y+D,132.,36.,4.,264.);
            Place("Oak",-135.,Y+D,133.,2.,3.,259.);
            Place("Honey",-133.7,Y+D,138.,.7,.7,228.);
        }
        Place("Slate",-153.,Y,33.,32.,96.,66.);
        Place("Oak",-152.,Y,260.,42.,105.,10.);
        for(int row=0;row<6;++row)
        {
            const double Z=66.+38.*row;
            Place("Walnut",-153.,Y,Z,39.,98.,4.);
            Place("Oak",-133.,Y,Z,1.4,97.,2.7);
            if(row==5)continue;
            if((row==1 && (bay==1||bay==4)) || (bay==3 && row==3))
            {
                Pot(-151.,Y-28.,Z+2.,.72);
                for(int b=0;b<4;++b)
                {
                    Place(b%2?"Clay":"Sea",-151.,Y+16.,Z+4.5+5.*b,21.,38.,4.9,"Cube",b*4.-5.);
                    Place("Paper",-139.,Y+16.,Z+4.5+5.*b,1.,35.,3.6,"Cube",b*4.-5.);
                }
                continue;
            }
            double D=-46.;
            while(D<40.)
            {
                const double W=Rand.FRandRange(4.f,9.f);
                const double H=Rand.FRandRange(19.f,33.f);
                const double X=-151.+Rand.FRandRange(-3.f,2.f);
                const double V=Y+D+W*.5;
                const int spine=Rand.RandRange(0,11);
                Place(Spines[spine],X,V,Z+2.+H*.5,21.,W-.47,H);
                if(spine%3!=0)
                {
                    Place(spine%2?"Honey":"Paper",X+10.6,V,Z+H-4.,.32,W-.95,.9);
                    if(spine%4==1)Place("Linen",X+10.6,V,Z+10.,.32,W*.66,5.);
                }
                D+=W;
            }
        }
    }
    // Brass and opal-glass hanging lamps. The real light sources sit 20 cm
    // forward of the glass, with clear lines of sight to the aisle.
    for(double Y:{-150.,-353.,-567.})
    {
        Round("Honey",-98.,Y,240.,1.8,108.);
        Round("Walnut",-98.,Y,188.,7.,8.);
        Round("Honey",-98.,Y,184.,18.,3.);
        Place("Lamp",-98.,Y,181.,19.,19.,19.,"Sphere");
        Round("Honey",-98.,Y,171.,14.,2.);
        Round("Honey",-98.,Y,168.,4.,5.);
        for(int i=0;i<6;++i)
        {
            double D=i*PI/3.;
            Round("Honey",-98.+12.*FMath::Cos(D),Y+12.*FMath::Sin(D),174.,.64,21.);
        }
    }
    // Narrow reading counter under the lamps.
    Place("Walnut",-119.,-356.,45.,44.,620.,90.);
    Place("Oak",-119.,-356.,92.,51.,620.,5.);
    Place("Honey",-93.,-356.,92.,1.2,620.,1.4);
    for(double Y:{-69.,-277.,-475.,-631.})Pot(-116.,Y,94.5,.84);

    // Bright promenade and enamel rail. Keep the far-water horizon visible.
    Block("Chalk",64.,421.,-23.,562.,834.,45.);
    Block("Slab",-217.,424.,-75.,66.,840.,150.);
    for(int i=0;i<10;++i)
    {
        const double Y=39.+88.*i;
        Round("Sea",-171.,Y,56.,5.,112.);
        Round("Steel",-171.,Y,107.,6.,7.);
    }
    for(double Z:{28.,74.,112.})Place("Sea",-171.,420.,Z,5.,840.,Z>100.?6.:2.);
    for(double Y:{48.,191.,529.})Pot(-138.,Y,0.,2.04);
    Place("Sea",-7350.,0.,-226.,14120.,22900.,29.);
    for(int i=0;i<100;++i)
        Place(i%7?"Slab":"Snow",-Rand.FRandRange(1140.f,3980.f),Rand.FRandRange(-1880.f,2260.f),
            -210.75,3.,Rand.FRandRange(17.f,185.f),.65);
    AActor* SetActor=GetWorld()->SpawnActor<AActor>();
    if(!SetActor)return;
    USceneComponent* Anchor=NewObject<USceneComponent>(SetActor);
    SetActor->SetRootComponent(Anchor);
    Anchor->SetMobility(EComponentMobility::Static);
    Anchor->SetWorldLocation(Base);
    Anchor->RegisterComponent();
    int32 TotalInstances=0;
    for(auto& Element:Groups)
    {
        const FRoomBatch& Group=Element.Value;
        const FString MeshPath=FString::Printf(TEXT("/Engine/BasicShapes/%s.%s"),*Group.Shape,*Group.Shape);
        const FString MatPath=FString::Printf(TEXT("/Game/Light111/MI_Study_%s.MI_Study_%s"),*Group.Finish,*Group.Finish);
        UStaticMesh* Primitive=LoadObject<UStaticMesh>(nullptr,*MeshPath);
        UMaterialInterface* Surface=LoadObject<UMaterialInterface>(nullptr,*MatPath);
        if(!Primitive||!Surface){UE_LOG(LogTemp,Error,TEXT("DAYROOM missing %s"),*Element.Key);continue;}
        auto* Parts=NewObject<UInstancedStaticMeshComponent>(SetActor);
        Parts->SetMobility(EComponentMobility::Static);
        Parts->SetupAttachment(Anchor);
        Parts->SetStaticMesh(Primitive);
        Parts->SetMaterial(0,Surface);
        Parts->SetCanEverAffectNavigation(false);
        Parts->SetCollisionEnabled(Group.bSolid?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
        Parts->SetCollisionResponseToAllChannels(ECR_Ignore);
        if(Group.bSolid)Parts->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
        Parts->SetCastShadow(Group.Finish!=TEXT("Lamp"));
        Parts->AddInstances(Group.Poses,false,false,false);
        Parts->RegisterComponent();
        TotalInstances+=Group.Poses.Num();
    }
    UE_LOG(LogTemp,Display,TEXT("DAYROOM groups=%d instances=%d"),Groups.Num(),TotalInstances);
}
