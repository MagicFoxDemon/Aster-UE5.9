#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AsterTools.generated.h"
class UMaterial;
class UMaterialExpression;
class UStaticMesh;
class UMaterialInterface;
UCLASS()
class UAsterTools : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable,Category="Aster")
    static bool WireZero(UMaterial* Material,UMaterialExpression* Zero);
    UFUNCTION(BlueprintCallable,Category="Aster")
    static bool AddBatch(AActor* Owner,UStaticMesh* Shape,UMaterialInterface* Surface,const TArray<FTransform>& Instances,bool CastShadows);
};
