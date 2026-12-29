#pragma once
#include "CoreMinimal.h"

class UWorld;

// Game-thread API. Values are unitless, pre-tonemap luminance divided by
// linear base-colour luminance. A missing subject is reported as -1.
ASTERSHADERMOUNT_API void StartDayMeter(UWorld* World);
ASTERSHADERMOUNT_API void SetDayMeterOrigins(const FVector& A, const FVector& B);
ASTERSHADERMOUNT_API void StopDayMeter();
ASTERSHADERMOUNT_API bool ReadDayMeter(float& A, float& B);
