#pragma once
#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "AsterSlosh.h"
#include "AsterLiquidComponent.generated.h"

/** Rigid vessel. Local origin at the bulb centre, +Z up, positive uniform scale.
 *  The optical model is a truncated spherical bulb with a cylindrical neck. */
UCLASS(ClassGroup=(Rendering), meta=(BlueprintSpawnableComponent))
class ASTER_API UAsterLiquidComponent : public UStaticMeshComponent
{
    GENERATED_BODY()
public:
    UAsterLiquidComponent();

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Liquid", meta=(ClampMin="0",ClampMax="1"))
    float Fill=0.55f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Liquid", meta=(ClampMin="0.25",ClampMax="8"))
    float FrequencyHz=1.78f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Liquid", meta=(ClampMin="0",ClampMax="3"))
    float DampingRatio=.155f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Liquid")
    FLinearColor Dye=FLinearColor(.004f,.48f,.74f);
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Liquid")
    bool bInertia=true;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Liquid|Interior", meta=(ClampMin="0.1"))
    float BulbRadius=7.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Liquid|Interior", meta=(ClampMin="0.01"))
    float NeckRadius=2.05f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Liquid|Interior")
    float BaseZ=-5.9f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Liquid|Interior")
    float StopperZ=10.4f;
    UPROPERTY(VisibleInstanceOnly,BlueprintReadOnly,Category="Liquid")
    FVector WaterNormal=FVector::UpVector;
    UPROPERTY(VisibleInstanceOnly,BlueprintReadOnly,Category="Liquid")
    float LocalHeight=0.f;

    UFUNCTION(BlueprintCallable,Category="Liquid")
    void ResetWater();
    // Only use manual stepping with automatic component tick disabled.
    void AdvanceWater(double DeltaSeconds);
    virtual void TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* TickFunction) override;
protected:
    virtual void BeginPlay() override;
private:
    FAsterSlosh Motion;
    TArray<FVector2D> Profile;
    FVector4 Dimensions=FVector4(0.,0.,0.,0.);
    double Clock=0., LastCosine=2., LastFill=-1.;
    bool bScaleReported=false;
};
