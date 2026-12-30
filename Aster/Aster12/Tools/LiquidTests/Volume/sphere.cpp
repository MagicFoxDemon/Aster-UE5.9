// cl /std:c++17 /EHsc /O2 /W4 /I. sphere.cpp && sphere.exe
// Checks the 96-segment CPU approximation against the smooth liquid cavity,
// not against the same tessellation. Lengths are centimetres at unit scale.
#include "../../../Aster/Source/Aster/AsterFill.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>

constexpr double Pi = 3.14159265358979323846;
constexpr double R = 7.f, Neck = 2.05f, Base = -5.9f, Top = 10.4f;
const double Join = std::sqrt(R * R - Neck * Neck);

static double BulbVolume(double A, double B)
{
    return (B-A)*Pi*(R*R-(A*A+A*B+B*B)/3.);
}
const double Capacity = BulbVolume(Base, Join) + Pi * Neck * Neck * (Top - Join);

// Circle fraction in units of radius squared. X is offset divided by radius.
static double Segment(double X)
{
    if (X <= -1.) return 0.;
    if (X >=  1.) return Pi;
    const double A = std::asin(X);
    return Pi*.5 + A + std::sin(2.*A)*.5;
}

// Antiderivative of Segment(X) for the smooth cylindrical neck.
static double Primitive(double X)
{
    const double S = std::sqrt(std::max(0., 1.-X*X));
    return X * Segment(X) + (2./3.) * S*S*S;
}

template<int N>
struct SimpsonRule
{
    double Node[N+1]{}, Weight[N+1]{};
    SimpsonRule()
    {
        static_assert(N%2 == 0);
        // Cosine substitution clusters samples near the sphere-plane tangencies.
        for (int I = 1; I < N; ++I)
        {
            const double A = I*(Pi/N);
            Node[I] = .5*(1.-std::cos(A));
            Weight[I] = (I%2 == 1 ? 4. : 2.) * (Pi/(6.*N)) * std::sin(A);
        }
    }
};

template<int N>
static double SmoothFraction(double Side, double Axial, double H)
{
    if (Side < 1.e-12)
    {
        const double Level = H/Axial;
        const double V = BulbVolume(Base, std::clamp(Level,Base,Join)) +
            Pi * Neck * Neck * (std::clamp(Level,Join,Top)-Join);
        return Axial > 0. ? V/Capacity : 1. - V/Capacity;
    }
    double V = 0.;
    // The free plane cuts a full sphere in a circle. Its Z extrema delimit
    // all partially filled disks, even at oblique angles and upside down.
    const double Span = Side * std::sqrt(std::max(0.,R*R-H*H));
    const double A = std::clamp(H*Axial-Span,Base,Join);
    const double B = std::clamp(H*Axial+Span,Base,Join);
    if (H > .5*(Base+A)*Axial) V += BulbVolume(Base,A);
    if (H > .5*(B+Join)*Axial) V += BulbVolume(B,Join);
    if (B > A)
    {
        static const SimpsonRule<N> Rule;
        double Sum = 0.;
        for (int I = 1; I < N; ++I)
        {
            const double Z = A + (B-A)*Rule.Node[I];
            const double R2 = R*R - Z*Z;
            Sum += Rule.Weight[I] * R2 * Segment((H-Z*Axial)/(Side*std::sqrt(R2)));
        }
        V += (B-A)*Sum;
    }
    const double X0 = (H-Join*Axial)/(Side*Neck);
    const double X1 = (H-Top*Axial)/(Side*Neck);
    const double MeanArea = std::abs(Axial) < 1.e-10 ? Segment(X0) :
        (Primitive(X1)-Primitive(X0))/(X1-X0);
    V += Neck*Neck*(Top-Join)*MeanArea;
    return V/Capacity;
}

int main()
{
    TArray<FVector2D> Profile;
    double Inscribed = 0.;
    const double A = std::asin(Base/R), B = std::asin(Join/R);
    for (int I=0; I<=96; ++I)
    {
        const double T = A + (B-A)*(I/96.);
        Profile.push_back({R*std::cos(T),R*std::sin(T)});
    }
    Profile.push_back({Neck,Top});
    for (int I=1; I<Profile.Num(); ++I)
    {
        const auto C = Profile[I-1], D = Profile[I];
        Inscribed += Pi/3.*(D.Y-C.Y)*(C.X*C.X+C.X*D.X+D.X*D.X);
    }
    std::printf("smooth capacity %.8f cm3, profile %.8f cm3, deficit %.8f%%\n",
        Capacity,Inscribed,100.*(Capacity-Inscribed)/Capacity);
    double MaxError=0., WorstAngle=0., WorstFill=0., MaxDiff=0., MaxSweep=0., WorstSweepFill=0.;
    int Cases=0;
    std::vector<float> Fills={.0001f,.001f,.999f,.9999f};
    for (int F=0; F<=200; ++F) Fills.push_back(float(F/200.));
    for (const float Fill : Fills)
    {
        double Lo=1., Hi=0.;
        for (int I=0; I<=360; ++I)
        {
            const double Tilt=I*(Pi/360.);
            const double Side=std::sin(Tilt), Axial=std::cos(Tilt);
            const float H=float(FAsterFill::Height(Profile,{Side,0.,Axial},Fill));
            const double Ref=SmoothFraction<512>(Side,Axial,H);
            const double Diff=std::abs(Ref-SmoothFraction<256>(Side,Axial,H));
            if (!std::isfinite(Ref) || !std::isfinite(Diff) || !std::isfinite(H)) return 1;
            MaxDiff=std::max(MaxDiff, Diff);
            Lo=std::min(Lo,Ref);
            Hi=std::max(Hi,Ref);
            const double Error=std::abs(Ref-Fill);
            if (Error>MaxError) { MaxError=Error; WorstAngle=I*.5; WorstFill=Fill; }
            ++Cases;
        }
        if (Hi-Lo>MaxSweep) { MaxSweep=Hi-Lo; WorstSweepFill=Fill; }
        if (std::abs(Fill-.55)<1.e-6)
            std::printf("55%% sweep range %.8f%% .. %.8f%%, peak-peak %.8f%%\n",Lo*100.,Hi*100.,(Hi-Lo)*100.);
    }
    std::printf("%d cases, max absolute error %.9f%% of capacity (%.8f cm3) at %.2f deg, fill %.6f\n",
        Cases,100.*MaxError,Capacity*MaxError,WorstAngle,WorstFill);
    std::printf("max peak-peak %.9f%% of capacity at fill %.6f; integration refinement delta %.9g\n",
        100.*MaxSweep,WorstSweepFill,MaxDiff);
    constexpr int Trials=100000;
    double Checksum=0.;
    const auto Start=std::chrono::steady_clock::now();
    for (int I=0; I<Trials; ++I)
    {
        const double T=I*(Pi/Trials);
        Checksum+=FAsterFill::Height(Profile,{std::sin(T),0.,std::cos(T)},.55f);
    }
    const double Us=std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-Start).count()/Trials;
    std::printf("mean %.3f us / 98-ring solution, checksum %.5f\n",Us,Checksum);
    return MaxError < .000016 && MaxDiff < 1.e-8 ? 0 : 1;
}
