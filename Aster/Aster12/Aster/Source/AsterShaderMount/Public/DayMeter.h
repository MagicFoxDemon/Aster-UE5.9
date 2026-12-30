#pragma once
#include "CoreMinimal.h"

class UWorld;

// Game thread, primary game view. The base pass writes IDs 1..Count.
// Change Epoch whenever an ID changes hands, or on a camera cut.
ASTERSHADERMOUNT_API void StartDayMeter(UWorld* World);
ASTERSHADERMOUNT_API void SetDayMeterRoster(int32 Count, uint32 Epoch);
// True only once per fresh batch. Out[ID-1] is -1 when coverage is insufficient.
// False clears Out. Keep the previous value only while its age is acceptable.
ASTERSHADERMOUNT_API bool ReadDayMeterRoster(TArray<float>& Out, uint32 Epoch);
ASTERSHADERMOUNT_API void StopDayMeter();
