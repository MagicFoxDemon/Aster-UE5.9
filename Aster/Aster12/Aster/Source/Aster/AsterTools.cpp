#include "AsterTools.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpression.h"
#include "GameFramework/Actor.h"
#include "Components/InstancedStaticMeshComponent.h"

bool UAsterTools::WireZero(UMaterial* Material,UMaterialExpression* Zero)
{
#if WITH_EDITOR
    if(Material && Zero && Zero->GetOuter()==Material)
    {
        if(FExpressionInput* Input=Material->GetExpressionInputForProperty(MP_CustomData0))
        {
            Input->Connect(0,Zero);
            return true;
        }
    }
#endif
    return false;
}
bool UAsterTools::AddBatch(AActor* Owner,UStaticMesh* Shape,UMaterialInterface* Surface,const TArray<FTransform>& Instances,bool CastShadows)
{
    if(!Owner || !Shape || !Surface || Instances.Num()==0) return false;
    auto* C=NewObject<UInstancedStaticMeshComponent>(Owner,NAME_None,RF_Transactional);
    Owner->AddInstanceComponent(C);
    if(Owner->GetRootComponent()) { Owner->GetRootComponent()->SetMobility(EComponentMobility::Static); C->SetupAttachment(Owner->GetRootComponent()); }
    else Owner->SetRootComponent(C);
    C->SetMobility(EComponentMobility::Static);
    C->SetStaticMesh(Shape);
    C->SetMaterial(0,Surface);
    C->SetCastShadow(CastShadows);
    C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    C->AddInstances(Instances,false,true,false);
    C->RegisterComponent();
    Owner->MarkPackageDirty();
    return true;
}
