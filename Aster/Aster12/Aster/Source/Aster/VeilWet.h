#pragma once

#include "CoreMinimal.h"
#include "Engine/SkeletalMesh.h"
#include "Components/SkeletalMeshComponent.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "Rendering/SkinWeightVertexBuffer.h"

// Per-dressed-character state. Tick after skeletal pose refresh on the game thread.
// Texture coordinates are UE UV0. Distances, gravity and local hits use centimetres.
struct FVeilWet
{
    static constexpr int32 Size=384;
    TArray<FColor> Pixels;
    float ImmersionDecay=.12f, SplashDecay=.14f, TrailDecay=.2f, FilmDecay=.55f;
    float WickHeight=1.65f;

private:
    struct FSample
    {
        int32 Pixel, A, B, C;
        float U, V;
        FVector3f P=FVector3f::ZeroVector;
        float Water=0.f, Splash=0.f, Trail=0.f, Film=0.f, Wick=0.f;
    };
    struct FDrop
    {
        int32 Index;
        float Remaining, Speed, Power, Bias, Budget, Travel;
        float Coast=0.f;
        int32 NextIndex=INDEX_NONE;
        float Between=0.f;
    };
    struct FHit
    {
        FVector Point;
        float Radius, Amount, Length, Speed;
        bool ByUV;
    };
    TArray<FSample> Points;
    TArray<int32> Lookup, MeshIndices;
    TArray<FVector3f> Vertices;
    TArray<FMatrix44f> Bones;
    TArray<FIntPoint> Pad;
    TArray<FHit> Events;
    TArray<FDrop> Drops;
    TWeakObjectPtr<USkeletalMesh> Source;
    bool Active=false, ResetPending=false;

    static float Smooth(float T)
    {
        T=FMath::Clamp(T,0.f,1.f);
        return T*T*(3.f-2.f*T);
    }
    static uint8 ToByte(float X)
    {
        return uint8(FMath::Clamp(FMath::RoundToInt(X*255.f),0,255));
    }
    bool Pose(USkeletalMeshComponent* Mesh)
    {
        if(!Mesh || !Source.IsValid() || Source.Get()!=Mesh->GetSkeletalMeshAsset())return false;
        auto* Render=Mesh->GetSkeletalMeshRenderData();
        if(!Render || !Render->LODRenderData.IsValidIndex(0))return false;
        const auto& Lod=Render->LODRenderData[0];
        auto* Skin=Mesh->GetSkinWeightBuffer(0);
        if(!Skin || !Skin->GetDataVertexBuffer()->GetWeightData() ||
           (Skin->GetVariableBonesPerVertex() && !Skin->GetLookupVertexBuffer()->GetLookupData()) ||
           !Lod.StaticVertexBuffers.PositionVertexBuffer.GetVertexData() ||
           Skin->GetNumVertices()<Lod.GetNumVertices())return false;
        Bones.Reset();
        Mesh->GetCurrentRefToLocalMatrices(Bones,0);
        if(Bones.IsEmpty())return false;
        const FTransform& Root=Mesh->GetComponentTransform();
        for(int32 J=0;J<MeshIndices.Num();++J)
        {
            if(uint32(MeshIndices[J])>=Lod.GetNumVertices())return false;
            const FVector3f Local=USkinnedMeshComponent::GetSkinnedVertexPosition(Mesh,MeshIndices[J],Lod,*Skin,Bones);
            // Keep translation out of the float calculations, including far from the world origin.
            Vertices[J]=FVector3f(Root.TransformVector(FVector(Local)));
        }
        for(auto& T:Points)
            T.P=Vertices[T.A]*T.U+Vertices[T.B]*T.V+Vertices[T.C]*(1.f-T.U-T.V);
        return true;
    }

    void Spawn(const FHit& Event,const FVector& Origin)
    {
        const FVector3f Location=FVector3f(Event.Point-Origin);
        int32 Center=INDEX_NONE;
        if(Event.ByUV)
        {
            const int32 X=FMath::Clamp(int32(FMath::FloorToInt(Event.Point.X*Size)),0,Size-1);
            const int32 Y=FMath::Clamp(int32(FMath::FloorToInt(Event.Point.Y*Size)),0,Size-1);
            Center=Lookup[Y*Size+X];
        }
        else
        {
            float Best=FMath::Square(Event.Radius+1.f);
            for(int32 J=0;J<Points.Num();++J)
            {
                const float D=(Points[J].P-Location).SizeSquared();
                if(D<Best){Best=D;Center=J;}
            }
        }
        if(!Points.IsValidIndex(Center))return;
        const FSample& Anchor=Points[Center];
        const FVector3f P=Anchor.P;
        const FVector3f Normal=FVector3f::CrossProduct(Vertices[Anchor.B]-Vertices[Anchor.A],Vertices[Anchor.C]-Vertices[Anchor.A]).GetSafeNormal();
        const FVector3f Side=FVector3f::CrossProduct(Normal,FVector3f(0,0,1)).GetSafeNormal();
        const FVector3f Second=P+Side*(Event.Radius*.42f);
        int32 Alternate=Center;
        float Nearest=FLT_MAX;
        for(int32 J=0;J<Points.Num();++J)
        {
            FSample& T=Points[J];
            const FVector3f D=T.P-P;
            const float R2=D.SizeSquared();
            if(R2>1.45f*Event.Radius*Event.Radius)continue;
            // A shallow depth gate prevents hitting the far side of a sleeve.
            const float Height=FMath::Abs(FVector3f::DotProduct(D,Normal));
            if(Height>FMath::Min(3.2f,.42f*Event.Radius+.28f))continue;
            const float Other=(T.P-Second).SizeSquared();
            if(Other<Nearest){Alternate=J;Nearest=Other;}
            const float Shape=1.f+.077f*FMath::Sin(.72f*D.X+.53f*D.Y+.82f*D.Z)
                                  +.064f*FMath::Cos(.84f*D.Y-.48f*D.Z);
            const float Reach=FMath::Sqrt(R2)/Event.Radius;
            const float Hit=Event.Amount*Smooth((Shape-Reach)/.53f);
            T.Splash=FMath::Max(T.Splash,Hit);
            T.Film=FMath::Max(T.Film,Hit*Smooth((1.f-Reach)/.71f));
        }
        if(Event.Length>.01f && Event.Speed>.01f)
        {
            if(Drops.Num()>14)Drops.RemoveAt(0,Drops.Num()-14);
            Drops.Add(FDrop{Center,Event.Length,Event.Speed,Event.Amount,-.13f,0.f,0.f});
            if(Alternate!=Center && Event.Radius>1.6f)
                Drops.Add(FDrop{Alternate,Event.Length*.61f,Event.Speed*.78f,Event.Amount*.81f,.18f,0.f,0.f});
        }
        Active=true;
    }

    void Run(FDrop& Drop,float Dt)
    {
        Drop.NextIndex=INDEX_NONE;
        if(Drop.Remaining<=.01f){Drop.Coast+=Dt;return;}
        Drop.Budget+=Dt*Drop.Speed;
        for(int32 Iter=0;Iter<40 && Drop.Remaining>.01f;++Iter)
        {
            FSample& At=Points[Drop.Index];
            const int32 X=At.Pixel%Size, Y=At.Pixel/Size;
            const FVector3f N=FVector3f::CrossProduct(Vertices[At.B]-Vertices[At.A],Vertices[At.C]-Vertices[At.A]).GetSafeNormal();
            const float Drift=Drop.Bias+.31f*FMath::Sin(Drop.Travel*.84f+Drop.Bias*11.f);
            const FVector3f Goal=FVector3f(0,0,-1)+FVector3f::CrossProduct(N,FVector3f(0,0,1))*Drift;
            float Best=.015f, Distance=0.f;
            int32 Next=INDEX_NONE;
            for(int32 J=-2;J<=2;++J)for(int32 I=-2;I<=2;++I)
            {
                if(uint32(X+I)>=Size || uint32(Y+J)>=Size)continue;
                const int32 Id=Lookup[At.Pixel+I+J*Size];
                if(Id==INDEX_NONE || Id==Drop.Index)continue;
                const FVector3f Delta=Points[Id].P-At.P;
                const float D=Delta.Size();
                if(D<.005f || D>1.8f || Delta.Z>=-.001f)continue;
                const float Score=FVector3f::DotProduct(Delta,Goal)/D-.023f*D;
                if(Score>Best){Best=Score;Distance=D;Next=Id;}
            }
            if(Next==INDEX_NONE || Distance>Drop.Remaining){Drop.Remaining=0.f;break;}
            if(Distance>Drop.Budget){
                Drop.NextIndex=Next;Drop.Between=Drop.Budget/Distance;
                break;
            }
            const float Radius=.32f+.16f*Drop.Power+.055f*FMath::Sin(Drop.Travel*.63f);
            const FVector3f Segment=Points[Next].P-At.P;
            // Scatter a narrow continuous segment in the local UV neighbourhood.
            for(int32 J=-5;J<=5;++J)for(int32 I=-5;I<=5;++I)
            {
                if(uint32(X+I)>=Size || uint32(Y+J)>=Size)continue;
                const int32 Id=Lookup[At.Pixel+I+J*Size];
                if(Id==INDEX_NONE)continue;
                FSample& T=Points[Id];
                const FVector3f Delta=T.P-At.P;
                const float L=FMath::Clamp(FVector3f::DotProduct(Delta,Segment)/(Distance*Distance),0.f,1.f);
                const float Brush=Drop.Power*Smooth(1.2f-(Delta-Segment*L).Size()/Radius);
                T.Trail=FMath::Max(T.Trail,Brush);
                T.Film=FMath::Max(T.Film,Brush);
            }
            Drop.Budget-=Distance;
            Drop.Remaining-=Distance;
            Drop.Travel+=Distance;
            Drop.Index=Next;
        }
    }

public:
    // Only a few bright tips per hero. All traces continue to use the full field.
    FLinearColor HeadUV(int32 K) const
    {
        const int32 Index=Drops.Num()-1-K;
        if(!Drops.IsValidIndex(Index))return FLinearColor(0,0,0,1);
        const FDrop& D=Drops[Index];
        auto UV=[&](int32 Id){
            int32 P=Points[Id].Pixel;
            return FVector2f(float(P%Size)+.5f,float(P/Size)+.5f)/float(Size);
        };
        FVector2f A=UV(D.Index);
        if(D.NextIndex>=0)A=FMath::Lerp(A,UV(D.NextIndex),D.Between);
        return FLinearColor(A.X,A.Y,D.Power*Smooth(.22f+D.Travel*.64f)*Smooth(1.f-D.Coast/.64f),1);
    }
    bool Init(USkeletalMeshComponent* Mesh,int32 MaterialSlot)
    {
        Points.Reset(); MeshIndices.Reset(); Vertices.Reset(); Pad.Reset(); Source.Reset();
        Drops.Reset(); Events.Reset(); Bones.Reset(); Active=false; ResetPending=true;
        Pixels.Init(FColor(0,0,0,0),Size*Size);
        Lookup.Init(INDEX_NONE,Size*Size);
        if(!Mesh || MaterialSlot<0 || !Mesh->GetSkeletalMeshAsset())return false;
        auto* Render=Mesh->GetSkeletalMeshRenderData();
        if(!Render || !Render->LODRenderData.IsValidIndex(0))return false;
        const auto& Lod=Render->LODRenderData[0];
        const auto& UVs=Lod.StaticVertexBuffers.StaticMeshVertexBuffer;
        auto* Skin=Mesh->GetSkinWeightBuffer(0);
        if(!Skin || !Skin->GetDataVertexBuffer()->GetWeightData() ||
           (Skin->GetVariableBonesPerVertex() && !Skin->GetLookupVertexBuffer()->GetLookupData()) ||
           !UVs.GetTexCoordData() || !UVs.GetNumTexCoords() ||
           !Lod.StaticVertexBuffers.PositionVertexBuffer.GetVertexData() ||
           !Lod.MultiSizeIndexContainer.IsIndexBufferValid())return false;
        TArray<uint32> Indices;
        Lod.MultiSizeIndexContainer.GetIndexBuffer(Indices);
        TArray<int32> Remap;
        Remap.Init(INDEX_NONE,int32(Lod.GetNumVertices()));
        for(const auto& Section:Lod.RenderSections)
        {
            if(Section.MaterialIndex!=MaterialSlot)continue;
            const int32 Stop=int32(Section.BaseIndex+Section.NumTriangles*3);
            if(Stop>Indices.Num())return false;
            for(int32 I=int32(Section.BaseIndex);I<Stop;I+=3)
            {
                FVector2f UV[3];
                int32 Id[3];
                for(int32 J=0;J<3;++J)
                {
                    const int32 K=int32(Indices[I+J]);
                    if(!Remap.IsValidIndex(K))return false;
                    if(Remap[K]==INDEX_NONE)Remap[K]=MeshIndices.Add(K);
                    Id[J]=Remap[K];
                    UV[J]=UVs.GetVertexUV(K,0)*float(Size)-FVector2f(.5f,.5f);
                }
                const FVector2f A=UV[0]-UV[2],B=UV[1]-UV[2];
                const float Den=A.X*B.Y-A.Y*B.X;
                if(FMath::Abs(Den)<1.e-7f)continue;
                const int32 X0=FMath::Max(0,FMath::CeilToInt(FMath::Min3(UV[0].X,UV[1].X,UV[2].X)));
                const int32 X1=FMath::Min(Size-1,FMath::FloorToInt(FMath::Max3(UV[0].X,UV[1].X,UV[2].X)));
                const int32 Y0=FMath::Max(0,FMath::CeilToInt(FMath::Min3(UV[0].Y,UV[1].Y,UV[2].Y)));
                const int32 Y1=FMath::Min(Size-1,FMath::FloorToInt(FMath::Max3(UV[0].Y,UV[1].Y,UV[2].Y)));
                for(int32 Y=Y0;Y<=Y1;++Y)for(int32 X=X0;X<=X1;++X)
                {
                    const FVector2f D=FVector2f(float(X),float(Y))-UV[2];
                    const float U=(D.X*B.Y-D.Y*B.X)/Den,V=(A.X*D.Y-A.Y*D.X)/Den;
                    const int32 Pix=Y*Size+X;
                    if(U<-.00001f || V<-.00001f || U+V>1.00001f || Lookup[Pix]!=INDEX_NONE)continue;
                    Lookup[Pix]=Points.Add(FSample{Pix,Id[0],Id[1],Id[2],U,V});
                    // The weave stays attached to the rest-space cloth, also at UV seams.
                    const auto& PB=Lod.StaticVertexBuffers.PositionVertexBuffer;
                    const FVector3f Q=PB.VertexPosition(MeshIndices[Id[0]])*U
                        +PB.VertexPosition(MeshIndices[Id[1]])*V
                        +PB.VertexPosition(MeshIndices[Id[2]])*(1.f-U-V);
                    Points.Last().Wick=.50f+.244f*FMath::Sin(Q.X*.82f+Q.Y*.56f+Q.Z*.12f)
                        +.167f*FMath::Sin(Q.Y*2.57f-Q.X*2.72f+Q.Z*.31f)
                        +.086f*FMath::Sin(Q.X*4.71f+Q.Y*6.05f-Q.Z*.41f);
                }
            }
        }
        if(Points.IsEmpty())return false;
        // Discrete two-pixel UV dilation. Padded texels borrow their source's value.
        for(int32 Pass=0;Pass<2;++Pass)
        {
            const int32 First=Pad.Num();
            for(int32 Y=0;Y<Size;++Y)for(int32 X=0;X<Size;++X)
            {
                const int32 Pix=Y*Size+X;
                if(Lookup[Pix]!=INDEX_NONE)continue;
                int32 Found=INDEX_NONE;
                for(int32 J=-1;J<=1;++J)for(int32 I=-1;I<=1;++I)
                {
                    if(uint32(X+I)>=Size || uint32(Y+J)>=Size)continue;
                    const int32 K=Lookup[Pix+I+J*Size];
                    if(K!=INDEX_NONE && (Found==INDEX_NONE || !I || !J))Found=K;
                }
                if(Found!=INDEX_NONE)Pad.Add(FIntPoint(Pix,Found));
            }
            for(int32 I=First;I<Pad.Num();++I)Lookup[Pad[I].X]=Pad[I].Y;
        }
        Vertices.SetNumUninitialized(MeshIndices.Num());
        Source=Mesh->GetSkeletalMeshAsset();
        return true;
    }
    void Clear()
    {
        for(auto& T:Points)T.Water=T.Splash=T.Trail=T.Film=0.f;
        Drops.Reset();Events.Reset();Active=false;ResetPending=true;
        Pixels.Init(FColor(0,0,0,0),Size*Size);
    }
    void HitUV(FVector2D UV,float RadiusCm,float Strength,float FlowCm,float SpeedCmPerSec)
    {
        if(!UV.ContainsNaN() && UV.X>=0. && UV.Y>=0. && UV.X<1. && UV.Y<1. && RadiusCm>0.f && Strength>0.f)
            Events.Add(FHit{FVector(UV.X,UV.Y,0.),RadiusCm,FMath::Min(Strength,1.f),FlowCm,SpeedCmPerSec,true});
    }
    // Preview picker. Gameplay with a collision result calls SplashAt directly.
    bool TraceShirt(USkeletalMeshComponent* Mesh,FVector Origin,FVector Direction,FVector& Out)
    {
        if(!Pose(Mesh))return false;
        const FVector3f Eye(Origin-Mesh->GetComponentLocation());
        const FVector3f Ray(Direction.GetSafeNormal());
        float Min=FLT_MAX;bool Found=false;
        for(const auto& T:Points){
            const FVector3f Offset=T.P-Eye;
            const float Z=FVector3f::DotProduct(Offset,Ray);
            if(Z<=0.f || Z>=Min || (Offset-Ray*Z).SizeSquared()>.42f)continue;
            Min=Z;Out=Mesh->GetComponentLocation()+FVector(T.P);Found=true;
        }
        return Found;
    }
    void HitWorld(FVector World,float RadiusCm,float Strength,float FlowCm,float SpeedCmPerSec)
    {
        if(!World.ContainsNaN() && RadiusCm>0.f && Strength>0.f)
            Events.Add(FHit{World,RadiusCm,FMath::Min(Strength,1.f),FlowCm,SpeedCmPerSec,false});
    }
    bool Step(USkeletalMeshComponent* Mesh,float Dt,bool Submerged,float SurfaceWorldZ)
    {
        if(Points.IsEmpty())return false;
        const bool Reset=ResetPending;
        ResetPending=false;
        const bool Move=Submerged || !Events.IsEmpty() || !Drops.IsEmpty();
        if(!Move && !Active)return Reset;
        if(Move && !Pose(Mesh))return Reset;
        Dt=FMath::Max(0.f,Dt);
        const float WR=FMath::Exp(-FMath::Max(0.f,ImmersionDecay)*Dt);
        const float WG=FMath::Exp(-FMath::Max(0.f,SplashDecay)*Dt);
        const float WB=FMath::Exp(-FMath::Max(0.f,TrailDecay)*Dt);
        const float WA=FMath::Exp(-FMath::Max(0.f,FilmDecay)*Dt);
        const float Level=Submerged?float(double(SurfaceWorldZ)-Mesh->GetComponentLocation().Z):0.f;
        const float Soak=1.f-FMath::Exp(-Dt*9.f);
        for(auto& T:Points)
        {
            T.Water*=WR;T.Splash*=WG;T.Trail*=WB;T.Film*=WA;
            if(Submerged && T.P.Z<Level+.45f+WickHeight)
            {
                const float Fraction=Smooth(.5f+(Level-T.P.Z)/.9f);
                const float Wick=Smooth(.5f+(Level-T.P.Z+WickHeight*T.Wick)/.9f);
                T.Water+=FMath::Max(0.f,Wick-T.Water)*Soak*FMath::Lerp(.32f,1.f,Fraction);
                T.Film=FMath::Max(T.Film,Fraction);
            }
        }
        if(!Events.IsEmpty())
        {
            const FVector Origin=Mesh->GetComponentLocation();
            for(const auto& Event:Events)Spawn(Event,Origin);
            Events.Reset();
        }
        for(int32 I=Drops.Num()-1;I>=0;--I)
        {
            Run(Drops[I],Dt);
            if(Drops[I].Coast>=.64f)Drops.RemoveAt(I);
        }
        bool Upload=Reset;
        Active=false;
        for(const auto& T:Points)
        {
            const FColor Value(ToByte(T.Water),ToByte(T.Splash),ToByte(T.Trail),ToByte(T.Film));
            if(Value!=Pixels[T.Pixel]){Pixels[T.Pixel]=Value;Upload=true;}
            Active|=Value.R!=0 || Value.G!=0 || Value.B!=0 || Value.A!=0;
        }
        if(Upload)for(const auto& Mapping:Pad)Pixels[Mapping.X]=Pixels[Points[Mapping.Y].Pixel];
        return Upload;
    }
};
