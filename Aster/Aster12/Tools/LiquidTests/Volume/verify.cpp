// Run in this directory in an x64 Native Tools shell:
// cl /std:c++17 /EHsc /O2 /W4 /I. verify.cpp && verify.exe
#include "../../../Aster/Source/Aster/AsterFill.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>

using Profile = TArray<FVector2D>;
constexpr double Pi = 3.14159265358979323846;
static double ReferenceFraction(const Profile& RZ, double Tilt, double Height)
{
    // Independent high-resolution midpoint integration with fixed Z steps.
    const double Side = std::sin(Tilt), Axial = std::cos(Tilt);
    double Whole = 0.0, Full = 0.0;
    constexpr int N = 16384;
    for (int I = 1; I < RZ.Num(); ++I)
    {
        const FVector2D A = RZ[I - 1], B = RZ[I];
        const double Step = (B.Y - A.Y) / N;
        for (int J = 0; J < N; ++J)
        {
            const double Z = A.Y + (J + 0.5) * Step;
            const double R = A.X + (B.X - A.X) * ((J + 0.5) / N);
            const double D = Height - Z * Axial;
            const double Area = Pi * R * R;
            Whole += Step * Area;
            if (D >= Side * R) Full += Step * Area;
            else if (D > -Side * R)
            {
                const double A0 = std::asin(D / (Side * R));
                Full += Step * R * R * (Pi * 0.5 + A0 + std::sin(2.0 * A0) * 0.5);
            }
        }
    }
    return Full / Whole;
}

static void Require(bool Condition)
{
    if (!Condition) std::abort();
}

int main()
{
    const Profile Bottle = {{3.0,0.0},{3.7,0.4},{4.0,1.2},{4.0,9.0},{3.5,10.2},{1.6,11.8},
                             {1.2,12.4},{1.2,15.0},{1.5,15.4},{1.5,16.0}};
    const Profile Shapes[] = {Bottle, {{0.,0.},{5.,9.},{0.,18.}}, {{3.,-12.},{3.,13.}},
        {{5.,-3.},{2.,-2.},{0.5,-0.2},{0.5,0.2},{2.,1.5},{5.,2.1},{6.,2.3},{4.,3.}}};
    double MaxError = 0.0, MaxSymmetry = 0.0;
    int Cases = 0;
    for (const Profile& Shape : Shapes)
    {
        for (double Degrees : {0., 0.01, 0.1, 1., 5., 10., 22., 35., 45., 55., 60., 75., 85., 89., 90., 91., 105., 120., 155., 177., 179., 180.})
        {
            const double T = Degrees * Pi / 180.0;
            const FVector Up = {std::sin(T) * 0.8, std::sin(T) * 0.6, std::cos(T)};
            const FVector Down = {-Up.X, -Up.Y, -Up.Z};
            double Last = -100.;
            for (double Fraction : {0., .001, .01, .05, .1, .235, .5, .56, .75, .9, .975, .99, .999, 1.})
            {
                const double H = FAsterFill::Height(Shape, Up, Fraction);
                Require(H >= Last && std::isfinite(H));
                Last = H;
                const double Reverse = FAsterFill::Height(Shape, Down, 1. - Fraction);
                MaxSymmetry = std::max(MaxSymmetry, std::abs(H + Reverse));
                if (Shape.size() == 2 && (Degrees == 0. || Degrees == 180.))
                    Require(std::abs(H - ((Degrees == 0. ? -12. : -13.) + 25. * Fraction)) < 1.e-12);
                if (Degrees >= 1. && Degrees <= 179.)
                {
                    const double Ref = ReferenceFraction(Shape, T, H);
                    const double Error = std::abs(Ref - Fraction);
                    if (Error > MaxError) MaxError = Error;
                    ++Cases;
                }
            }
        }
    }
    constexpr int Trials = 100000;
    double Checksum = 0.;
    const auto Start = std::chrono::steady_clock::now();
    for (int I = 0; I < Trials; ++I)
    {
        const double Angle = I * (Pi / Trials);
        Checksum += FAsterFill::Height(Bottle, {std::sin(Angle),0.,std::cos(Angle)}, .56);
    }
    const double Us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now()-Start).count() / Trials;
    std::printf("1232 monotonic & inversion tests, max complementary height error %.9g\n",MaxSymmetry);
    std::printf("%d independent integrals, maximum absolute volume fraction error %.9g\n",Cases,MaxError);
    std::printf("mean %.3f us / 10-ring solution, checksum %.5f\n",Us,Checksum);
    return MaxError <= 1.e-5 && MaxSymmetry <= 1.e-6 ? 0 : 1;
}
