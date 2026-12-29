// Aster Eye. The two tracks use identical clocks, transforms, lighting and lens.
// Motion is sampled from a real skeletal pose after evaluation, never a screen warp.
void AAsterMode::UseEye(bool Legacy)
{
    if(!ModernEye || !OriginalEye || !Hero.IsValid())return;
    bEyeOff=Legacy;
    Hero->SetMaterial(InkIndex,Legacy?OriginalEye.Get():ModernEye.Get());
    Veil(false);
    UE_LOG(LogTemp,Display,TEXT("EYE_MATERIAL %s"),*GetNameSafe(Hero->GetMaterial(InkIndex)));
}

void AAsterMode::EyePose(float Yaw,float Pitch)
{
    TestYaw=Yaw;
    TestPitch=Pitch;
    const FQuat GoalRotation=FRotator(Pitch,Yaw,0.).Quaternion();
    const float Split=Posing->TurnIds[0]==INDEX_NONE?0.f:.29f;
    for(int i=0;i<2;++i)
    {
        const FQuat Parent=Posing->TurnBasis[i];
        const auto Desired=FQuat::Slerp(FQuat::Identity,GoalRotation,i?1.f-Split:Split);
        Posing->Turn[i]=(Parent.Inverse()*Desired*Parent).GetNormalized();
    }
}

void AAsterMode::EyeLog(int32 Index)
{
    auto* Camera=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
    const double HFov=Camera->GetCameraComponent()->FieldOfView;
    const FVector Origin=Hero->GetSocketLocation(Head);
    const FQuat R=(Hero->GetSocketQuaternion(Head)*StartHead.Inverse()).GetNormalized();
    const FRotator Measured=R.Rotator();
    const FVector Local=Origin-Stage;
    const float Blink=Hero->GetMorphTarget(TEXT("Blink"));
    const float Smile=Hero->GetMorphTarget(TEXT("SmileEye"));
    const double W=bEyeMovie?1920.:2560., H=W*9./16.;
    if(Index==0) Samples=TEXT("frame,blink,smile,yaw,pitch,radius,hfov,headX,headY,headZ,eye0x,eye0y,eye1x,eye1y,scale0,scale1\n");
    FVector2D Pos[2];
    double Scale[2];
    for(int i=0;i<2;++i)
    {
        const FVector Target=Origin+R.RotateVector(FVector(9.666,i?-4.182:4.182,9.930));
        const FVector V=Camera->GetActorQuat().UnrotateVector(Target-Camera->GetActorLocation());
        Scale[i]=.5*W/(V.X*FMath::Tan(FMath::DegreesToRadians(HFov*.5)));
        Pos[i]=FVector2D(.5*W+V.Y*Scale[i],.5*H-V.Z*Scale[i]);
    }
    if(FMath::Abs(Measured.Yaw-TestYaw)>.45 || FMath::Abs(Measured.Pitch-TestPitch)>.45)
        UE_LOG(LogTemp,Warning,TEXT("EYE_POSE_DIFF frame=%d expected=%.2f actual=%.2f"),Index,TestYaw,Measured.Yaw);
    Samples+=FString::Printf(TEXT("%d,%.5f,%.5f,%.4f,%.4f,%.3f,%.2f,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.3f,%.4f,%.4f\n"),
        Index,Blink,Smile,Measured.Yaw,Measured.Pitch,TestDistance,HFov,Local.X,Local.Y,Local.Z,
        Pos[0].X,Pos[0].Y,Pos[1].X,Pos[1].Y,Scale[0],Scale[1]);
}
void AAsterMode::EyeSequence()
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
    static const TCHAR* Names[]={TEXT("Dawn"),TEXT("Sunset"),TEXT("Noon"),TEXT("Window"),TEXT("Neon"),TEXT("Far"),TEXT("Closed"),TEXT("Smile"),TEXT("Left"),TEXT("Right"),TEXT("Black"),TEXT("Torch")};
    static constexpr int Routes[]={0,4,2,7,8,2,0,0,4,4,9,10};
    constexpr int Count=UE_ARRAY_COUNT(Names);
    const int One=bEyeMovie?288:(bEyePilot?2:Count);
    if(ReelFrame>=2*One){UE_LOG(LogTemp,Display,TEXT("EYE_COMPLETE count=%d"),ReelFrame);EndTest();return;}
    const bool Old=ReelFrame<One;
    const int Index=ReelFrame%One;
    const int Segment=Index/96, J=Index%96;
    const bool Cut=!bEyeMovie || J==0;
    const FString Root=FPaths::ProjectSavedDir()/TEXT("Eye");
    const FString Track=bEyeMovie?(Old?TEXT("Off"):TEXT("On")):(Old?TEXT("Before"):TEXT("After"));
    const int Still=bEyePilot&&!bEyeMovie?Index*6:Index;
    if(Repeats==0)
    {
        if(Index==0)UseEye(Old);
        if(Cut)
        {
            Lens=1;
            const int Time=bEyeMovie?(Segment==0?0:(Segment==1?4:2)):Routes[Still];
            SetView(Time);
        }
        auto PulseEye=[J](float A,float B)
        {
            return FMath::SmoothStep(A-3.f,A,float(J))*(1.f-FMath::SmoothStep(B,B+4.f,float(J)));
        };
        float Lid=0.f, Smile=0.f, Turn=0.f, Tilt=0.f, Step=0.f;
        if(bEyeMovie)
        {
            if(Segment==0)
            {
                Lid=PulseEye(15,16)+PulseEye(30,31)+PulseEye(58,59)+PulseEye(80,83);
                Smile=.75f*FMath::SmoothStep(68.f,78.f,float(J))*(1.f-FMath::SmoothStep(84.f,94.f,float(J)));
            }
            if(Segment==1)
            {
                const float T=2.f*PI*float(J)/95.f;
                Turn=49.f*FMath::Sin(T);
                Tilt=4.f*FMath::Sin(2.f*T);
                Lid=PulseEye(46,47);
            }
            if(Segment==2)
                Step=FMath::SmoothStep(4.f,41.f,float(J))*(1.f-FMath::SmoothStep(54.f,91.f,float(J)));
        }
        else
        {
            if(Still==5)Step=1.f;
            if(Still==6||Still==7)Lid=1.f;
            if(Still==7)Smile=.82f;
            if(Still==8||Still==9)Turn=Still==8?-49.f:49.f;
        }
        Expression(Lid,Smile);
        EyePose(Turn,Tilt);
        TestDistance=76.f*FMath::Pow(528.f/76.f,Step);
        const double Blend=(TestDistance-76.)/(528.-76.);
        Aim(FVector(2.f,0,139.8-52.*Blend),0.f,0.f,TestDistance,38.f,true);
    }
    ++Repeats;
    const int Wait=Cut?(Preset>=9?328:(ReelFrame==0?238:141)):4;
    if(Repeats<Wait)return;
    EyeLog(Index);
    const FString Label=bEyeMovie?FString::Printf(TEXT("%04d"),Index):FString(Names[Still]);
    if(Index==One-1)
    {
        const bool Saved=FFileHelper::SaveStringToFile(Samples,*(Root/(Track+TEXT(".csv"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        if(!Saved)UE_LOG(LogTemp,Error,TEXT("Eye log save failed"));
    }
    const FString Dest=FPaths::ConvertRelativePathToFull(Root/Track/(Label+TEXT(".png")));
    FScreenshotRequest::RequestScreenshot(Dest,false,false);
    if(!bEyeMovie || J%24==0)UE_LOG(LogTemp,Display,TEXT("EYE_PLATE %s %s radius=%.2f"),*Track,*Label,TestDistance);
    ++ReelFrame;
    Repeats=0;
}
