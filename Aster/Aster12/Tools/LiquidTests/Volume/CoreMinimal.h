// Minimal header for stand-alone C++ tests. Never put this directory on UE's include path.
#pragma once
#include <algorithm>
#include <cstdint>
#include <vector>
using int32 = std::int32_t;
struct FVector2D { double X, Y; };
struct FVector { double X, Y, Z; };
template <class T>
struct TArray : std::vector<T>
{
    using std::vector<T>::vector;
    int32 Num() const { return static_cast<int32>(this->size()); }
    const T& Last() const { return this->back(); }
};
struct FMath
{
    static double Min(double A, double B) { return std::min(A, B); }
    static double Max(double A, double B) { return std::max(A, B); }
    static double Clamp(double X, double A, double B) { return std::clamp(X, A, B); }
};
