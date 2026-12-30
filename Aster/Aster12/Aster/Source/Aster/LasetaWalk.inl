// Preview-only native skeletal motion for Laseta. The original mesh, pose,
// materials and animation assets are never modified.
namespace LasetaWalk
{
    struct FJoint
    {
        int32 Index=INDEX_NONE;
        FTransform Rest=FTransform::Identity;
        FQuat Parent=FQuat::Identity;
        FVector Point=FVector::ZeroVector;
        FVector ParentScale=FVector::OneVector;
    };
    struct FLegAndArm
    {
        FJoint Thigh,Shin,Foot,Arm,Elbow,Wrist,Wing,Tip;
        FQuat Drop=FQuat::Identity;
        double Side=1.;
    };
    struct FRig
    {
        TWeakObjectPtr<USkeletalMesh> Source;
        FJoint Hips,Spine,Chest,Neck,Skull,Tail[12];
        FLegAndArm Pair[2];
        void Bind(USkeletalMeshComponent* Mesh)
        {
            Source=Mesh->GetSkeletalMeshAsset();
            const auto& Ref=Mesh->GetSkeletalMeshAsset()->GetRefSkeleton();
            const auto& Rest=Ref.GetRefBonePose();
            // The Terrace mesh faces +X with a -90 degree actor yaw. Express
            // all offsets in that fixed frame, independent of the current route.
            const FQuat Base=FRotator(0.,-90.,0.).Quaternion();
            auto Bone=[&](const TCHAR* Name)
            {
                FJoint J;
                J.Index=Mesh->GetBoneIndex(FName(Name));
                if(J.Index==INDEX_NONE)
                {
                    UE_LOG(LogTemp,Warning,TEXT("CROWD missing preview joint %s"),Name);
                    return J;
                }
                J.Rest=Rest[J.Index];
                FTransform Parent=FTransform::Identity;
                for(int32 P=Ref.GetParentIndex(J.Index);P!=INDEX_NONE;P=Ref.GetParentIndex(P))
                    Parent=Parent*Rest[P];
                J.Parent=(Base*Parent.GetRotation()).GetNormalized();
                J.ParentScale=Parent.GetScale3D();
                J.Point=Base.RotateVector(Parent.TransformPosition(J.Rest.GetTranslation()));
                return J;
            };
            Hips=Bone(TEXT("J_Bip_C_Hips"));Spine=Bone(TEXT("J_Bip_C_Spine"));
            Chest=Bone(TEXT("J_Bip_C_Chest"));Neck=Bone(TEXT("J_Bip_C_Neck"));Skull=Bone(TEXT("J_Bip_C_Head"));
            for(int32 I=0;I<12;++I)Tail[I]=Bone(*FString::Printf(TEXT("LD_Tail%02d"),I+1));
            for(int32 I=0;I<2;++I)
            {
                auto& P=Pair[I];
                const TCHAR* Side=I?TEXT("R"):TEXT("L");
                auto Limb=[&](const TCHAR* Name){return Bone(*FString::Printf(TEXT("J_Bip_%s_%s"),Side,Name));};
                P.Thigh=Limb(TEXT("UpperLeg"));P.Shin=Limb(TEXT("LowerLeg"));P.Foot=Limb(TEXT("Foot"));
                P.Arm=Limb(TEXT("UpperArm"));P.Elbow=Limb(TEXT("LowerArm"));P.Wrist=Limb(TEXT("Hand"));
                P.Wing=Bone(*FString::Printf(TEXT("LD_Wing01_%s"),Side));
                P.Tip=Bone(*FString::Printf(TEXT("LD_Wing02_%s"),Side));
                const FVector Axis=(P.Elbow.Point-P.Arm.Point).GetSafeNormal();
                P.Side=P.Arm.Point.Y>=Hips.Point.Y?1.:-1.;
                if(!Axis.IsNearlyZero())
                    P.Drop=FQuat::FindBetweenNormals(Axis,FVector(-.042,.174*P.Side,-1.).GetSafeNormal());
            }
        }
    };

    static USkeletalMeshComponent* Spawn(UWorld* World,USkeletalMeshComponent* Template)
    {
        if(!World || !Template || !Template->GetSkeletalMeshAsset())return nullptr;
        auto* Actor=World->SpawnActor<ASkeletalMeshActor>();
        if(!Actor)return nullptr;
        auto* M=Actor->GetSkeletalMeshComponent();
        M->SetMobility(EComponentMobility::Movable);
        M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        M->SetCanEverAffectNavigation(false);
        Actor->SetActorTransform(Template->GetComponentTransform());
        M->SetSkeletalMesh(Template->GetSkeletalMeshAsset());
        M->SetCastShadow(true);
        M->SetOverlayMaterial(Template->GetOverlayMaterial());
        for(int32 I=0;I<Template->GetNumMaterials();++I)
        {
            M->SetMaterial(I,Template->GetMaterial(I));
            if(auto* Overlay=Template->GetOverlayMaterial(true,I))M->SetOverlayMaterial(Overlay,true,I);
        }
        M->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        M->SetAnimInstanceClass(UTailPreviewAnim::StaticClass());
        if(!Cast<UTailPreviewAnim>(M->GetAnimInstance()))
        {
            UE_LOG(LogTemp,Error,TEXT("CROWD unable to create skeletal preview instance"));
            Actor->Destroy();return nullptr;
        }
        M->SetCustomPrimitiveDataFloat(28,1.f);
        return M;
    }

    // Call on the game thread. The proxy snapshots complete local bone
    // transforms in PreUpdate, so Evaluate never touches actors or UObjects.
    static void Step(USkeletalMeshComponent* M,float Seconds,float PhaseRadians,float SpeedCmPerSec)
    {
        if(!M)return;
        auto* Anim=Cast<UTailPreviewAnim>(M->GetAnimInstance());
        if(!Anim)return;
        static FRig PoseRig;
        if(PoseRig.Source.Get()!=M->GetSkeletalMeshAsset())PoseRig.Bind(M);
        auto& Pose=Anim->WalkBones;
        Pose.Reset(33);
        auto Apply=[&](const FJoint& J,const FQuat& Delta,FVector Shift=FVector::ZeroVector)
        {
            if(J.Index==INDEX_NONE)return;
            auto Local=J.Rest;
            Local.SetRotation((J.Parent.Inverse()*Delta*J.Parent*J.Rest.GetRotation()).GetNormalized());
            Local.AddToTranslation(J.Parent.UnrotateVector(Shift)*FTransform::GetSafeScaleReciprocal(J.ParentScale*M->GetComponentScale()));
            Pose.Emplace(J.Index,Local);
        };
        auto Q=[](double Pitch,double Yaw,double Roll=0.){return FRotator(Pitch,Yaw,Roll).Quaternion();};
        const double Speed=FMath::Abs(double(SpeedCmPerSec));
        const double Strength=FMath::Clamp(Speed/46.,0.,1.);
        const double Hz=FMath::Clamp(.615+Speed*.0037,.68,1.22);
        const double U=2.*PI*Hz*Seconds+PhaseRadians;
        const double Stride=Strength*FMath::Clamp(Speed/(4.*Hz),0.,32.);
        const double Wave=FMath::Sin(U),Beat=FMath::Cos(U);
        const double Sway=Strength*Beat;
        const double Lift=Strength*Wave*Wave;
        Apply(PoseRig.Hips,Q(0.,3.1*Wave*Strength,1.4*Sway),FVector(0.,1.32*Sway,-.3-1.7*Lift));
        Apply(PoseRig.Spine,Q(-1.8*Strength,-3.7*Wave*Strength,-1.3*Sway));
        Apply(PoseRig.Chest,Q(.55*FMath::Sin(2.*U),-3.2*Wave*Strength,-.9*Sway));
        const double Look=10.5*FMath::Sin(1.68*Seconds+.81*PhaseRadians)+3.4*Wave*Strength;
        Apply(PoseRig.Neck,Q(.35*Beat,.32*Look));
        Apply(PoseRig.Skull,Q(1.1+.89*FMath::Cos(2.*U+.42),.68*Look,1.7*FMath::Sin(.46*U)));
        for(int32 I=0;I<2;++I)
        {
            const auto& P=PoseRig.Pair[I];
            const double Sign=I?-1.:1.;
            const double Swing=Wave*Sign;
            const double Air=FMath::Max(0.,Beat*Sign);
            const double Flex=Strength*(5.5+30.*Air*Air);
            const double Leg=FMath::Max(35.,(FVector::Distance(P.Thigh.Point,P.Shin.Point)+FVector::Distance(P.Shin.Point,P.Foot.Point))*M->GetComponentScale().Z);
            const double Hip=FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Swing*Stride/Leg,-.5,.5)))+.5*Flex;
            Apply(P.Thigh,Q(Hip,0.));Apply(P.Shin,Q(-Flex,0.));
            Apply(P.Foot,Q(Flex-Hip-7.2*Air*Strength,0.));
            Apply(P.Arm,Q(-Swing*16.*Strength-3.,0.)*P.Drop);
            Apply(P.Elbow,Q((12.-5.*Swing)*Strength,0.));
            Apply(P.Wing,Q(.9*FMath::Cos(2.*U),P.Side*3.3*FMath::Sin(U-.64),P.Side*1.2*Beat));
            Apply(P.Tip,Q(0.,P.Side*2.6*FMath::Sin(U-1.1)));
        }
        FQuat Prev=FQuat::Identity;
        for(int32 I=0;I<12;++I)
        {
            const FQuat Desired=Q(2.2*FMath::Sin(U-.17*I),5.*FMath::Sin(U-.26*I))*TailWorldDelta[I];
            Apply(PoseRig.Tail[I],Prev.Inverse()*Desired);
            Prev=Desired;
        }
        const float BlinkTime=FMath::Fmod(Seconds+.38f*PhaseRadians+1.97f,2.86f);
        const float Close=FMath::SmoothStep(.0f,.081f,BlinkTime)*(1.f-FMath::SmoothStep(.107f,.217f,BlinkTime));
        M->SetMorphTarget(TEXT("Blink"),Close);
        M->SetCustomPrimitiveDataFloat(30,Close);
        M->SetCustomPrimitiveDataFloat(31,Close);
    }
}
