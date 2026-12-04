#include "CasaAnimPersonnage.h"
#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PawnMovementComponent.h"
#include "Animation/AttributesRuntime.h"
#include "BoneContainer.h"
#include "BonePose.h"
#include "TwoBoneIK.h"
#include "Components/SkeletalMeshComponent.h"
#include "Misc/CommandLine.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "CasaControleur.h"

namespace
{
	// morocco.glb, scene extras naturalLocomotion : distance couverte par cycle (m)
	constexpr float PasMarche = 1.6f, PasCourse = 3.6f, CadenceMax = 1.3f;
	const TCHAR* Chemins[4] = {
		TEXT("/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/moroccoIdle.moroccoIdle"),
		TEXT("/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/moroccoWalk.moroccoWalk"),
		TEXT("/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/moroccoRun.moroccoRun"),
		TEXT("/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/moroccoJump.moroccoJump") };
}

void UCasaAnimPersonnage::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	TObjectPtr<UAnimSequence>* Champs[4] = { &Idle, &Walk, &Run, &Jump };
	FCasaAnimProxy& P = GetProxyOnGameThread<FCasaAnimProxy>();
	for (int32 i = 0; i < 4; ++i)
	{
		if (!*Champs[i]) *Champs[i] = LoadObject<UAnimSequence>(nullptr, Chemins[i]);
		P.Seq[i] = *Champs[i];
	}
}

void FCasaAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
    bMesurerIK = FParse::Param(FCommandLine::Get(), TEXT("CasaTestIK"));
	if (const APawn* Pion = InAnimInstance->TryGetPawnOwner())
	{
		FVector V = Pion->GetVelocity(); V.Z = 0.f;
		Vitesse = V.Size() / 100.f;
		const UPawnMovementComponent* M = Pion->GetMovementComponent();
		bEnAir = M && M->IsFalling();
		AvantPerso = Pion->GetActorForwardVector(); DroitePerso = Pion->GetActorRightVector();
	}
	if (const UCasaAnimPersonnage* A = Cast<UCasaAnimPersonnage>(InAnimInstance))
	{
		Entree = A->PoseEntree;
        if (FParse::Param(FCommandLine::Get(), TEXT("CasaSansIKMains"))) Entree.bIKMains = false;
		if (A->Retargeteur && !bRetarget)
		{
			Retarget.RetargetFrom = ERetargetSourceMode::ParentSkeletalMeshComponent;
			Retarget.IKRetargeterAsset = A->Retargeteur;
			Retarget.bSuppressWarnings = true;
			Retarget.Initialize_AnyThread(FAnimationInitializeContext(this));
			Retarget.CacheBones_AnyThread(FAnimationCacheBonesContext(this));
			bRetarget = true;
		}
	}
	if (bRetarget) Retarget.PreUpdate(InAnimInstance);
	if (const USkeletalMeshComponent* Sk = InAnimInstance->GetSkelMeshComponent()) Composant = Sk->GetComponentTransform();
	RegardCibleYaw = RegardCiblePitch = 0.f;
	bRegardAutorise = false;
	if (const ACharacter* Ch = Cast<ACharacter>(InAnimInstance->TryGetPawnOwner()))
		if (const ACasaControleur* PC = Cast<ACasaControleur>(Ch->GetController()))
		{
			bRegardAutorise = PC->IsLocalController() && PC->AutoriseRegardLocomotion() && !Entree.bActif && !Entree.Sequence;
			const UCharacterMovementComponent* M = Ch->GetCharacterMovement();
			if (bRegardAutorise && M && M->IsMovingOnGround() && !FParse::Param(FCommandLine::Get(), TEXT("CasaSansAffinageRegard")))
			{
				const float Yaw = FMath::FindDeltaAngleDegrees(Ch->GetActorRotation().Yaw, PC->GetControlRotation().Yaw);
				const float Gain = (1.f - FMath::SmoothStep(100.f, 150.f, FMath::Abs(Yaw))) * FMath::Lerp(1.f, .35f, FMath::SmoothStep(4.5f, 7.f, Vitesse));
				RegardCibleYaw = FMath::Clamp(Yaw, -55.f, 55.f) * Gain;
				RegardCiblePitch = FMath::Clamp(FRotator::NormalizeAxis(PC->GetControlRotation().Pitch), -30.f, 30.f) * Gain;
			}
		}
}

void FCasaAnimProxy::CacheBones_WithRoot(FAnimNode_Base* InRootNode)
{
	FAnimInstanceProxy::CacheBones_WithRoot(InRootNode);
	if (bRetarget) Retarget.CacheBones_AnyThread(FAnimationCacheBonesContext(this));
	bOsRegardInitialises = false;
}

void FCasaAnimProxy::Update(float Dt)
{
	FAnimInstanceProxy::Update(Dt);
	const float RegardAlpha = 1.f - FMath::Exp(-8.f * FMath::Clamp(Dt, 0.f, .1f));
	RegardYaw = FMath::Lerp(RegardYaw, RegardCibleYaw, RegardAlpha);
	RegardPitch = FMath::Lerp(RegardPitch, RegardCiblePitch, RegardAlpha);
	if (bRetarget) { TempsIdle += Dt; Retarget.Update_AnyThread(FAnimationUpdateContext(this, Dt)); return; }
	Dt = FMath::Clamp(Dt, 0.f, 0.1f);
	if (bEnAir && !bEtaitEnAir) TempsSaut = 0.f;
	bEtaitEnAir = bEnAir;
	// comme embeddedCharacter.js : marche -> course entre 3 et 7,5 m/s, cadence calée sur la foulée (au plus 1,3x)
	const float Bouge = FMath::SmoothStep(0.02f, 0.4f, Vitesse);
	const float Course = FMath::Clamp((Vitesse - 3.f) / 4.5f, 0.f, 1.f);
	const float Cible[4] = {
		bEnAir ? 0.f : 1.f - Bouge,
		bEnAir ? 0.f : Bouge * (1.f - Course),
		bEnAir ? 0.f : Bouge * Course,
		bEnAir ? 1.f : 0.f };
	const float Lisse = 1.f - FMath::Exp(-18.f * Dt);
	for (int32 i = 0; i < 4; ++i) Poids[i] += (Cible[i] - Poids[i]) * Lisse;
	TempsIdle += Dt;
	if (bEnAir) TempsSaut += Dt;
	if (!bEnAir && Vitesse > 0.03f && Seq[1] && Seq[2])
	{
		const float Duree = FMath::Lerp((float)Seq[1]->GetPlayLength(), (float)Seq[2]->GetPlayLength(), Course);
		const float Pas = FMath::Lerp(PasMarche, PasCourse, Course);
		Phase = FMath::Fmod(Phase + Dt * FMath::Min(Vitesse / Pas, CadenceMax / Duree), 1.f);
	}
}

bool FCasaAnimProxy::Evaluate(FPoseContext& Output)
{
	if (Entree.Sequence)
	{
		const float D = (float)Entree.Sequence->GetPlayLength();
		const float T = Entree.bBoucle ? FMath::Fmod(TempsIdle, D) : FMath::Clamp(Entree.TempsSequence, 0.f, D - 0.001f);
		UE::Anim::FStackAttributeContainer Attr;
		FAnimationPoseData Donnees(Output.Pose, Output.Curve, Attr);
		Entree.Sequence->GetAnimationPose(Donnees, FAnimExtractContext((double)T, false));
		if (Entree.bIKMains) AjusterMains(Output);
		return true;
	}
	if (bRetarget)
	{
		Retarget.Evaluate_AnyThread(Output);
		if (Entree.bActif) PoseEntree(Output);
		else AppliquerRegard(Output);
		return true;
	}
	float Temps[4] = { 0.f, 0.f, 0.f, 0.f };
	if (Seq[0]) Temps[0] = FMath::Fmod(TempsIdle, (float)Seq[0]->GetPlayLength());
	if (Seq[1]) Temps[1] = Phase * Seq[1]->GetPlayLength();
	if (Seq[2]) Temps[2] = Phase * Seq[2]->GetPlayLength();
	if (Seq[3]) Temps[3] = FMath::Min(TempsSaut, (float)Seq[3]->GetPlayLength() - 0.001f);

	Output.ResetToRefPose();
	float Cumul = 0.f;
	for (int32 i = 0; i < 4; ++i)
	{
		if (!Seq[i] || Poids[i] < 0.001f) continue;
		FCompactPose Pose; Pose.SetBoneContainer(&Output.Pose.GetBoneContainer());
		FBlendedCurve Courbe; Courbe.InitFrom(Output.Curve);
		UE::Anim::FStackAttributeContainer Attr;
		FAnimationPoseData Donnees(Pose, Courbe, Attr);
		Seq[i]->GetAnimationPose(Donnees, FAnimExtractContext((double)Temps[i], false));
		if (Cumul <= 0.f)
		{
			Output.Pose.CopyBonesFrom(Pose);
			Output.Curve.CopyFrom(Courbe);
			Cumul = Poids[i];
			continue;
		}
		// mélange cumulatif : pose = ancienne * Cumul/(Cumul+w) + nouvelle * w/(Cumul+w)
		const float W = Poids[i] / (Cumul + Poids[i]);
		FCompactPose Avant; Avant.CopyBonesFrom(Output.Pose);
		FBlendedCurve CourbeAvant; CourbeAvant.CopyFrom(Output.Curve);
		UE::Anim::FStackAttributeContainer AttrAvant, AttrSortie;
		FAnimationPoseData A(Avant, CourbeAvant, AttrAvant), B(Pose, Courbe, Attr);
		FAnimationPoseData Sortie(Output.Pose, Output.Curve, AttrSortie);
		FAnimationRuntime::BlendTwoPosesTogether(B, A, W, Sortie);
		Cumul += Poids[i];
	}
	if (Entree.bActif) PoseEntree(Output);
	else AppliquerRegard(Output);
	return true;
}

void FCasaAnimProxy::AppliquerRegard(FPoseContext& Output)
{
	if (!bRegardAutorise || Entree.Sequence || Entree.bActif || (FMath::Abs(RegardYaw) < .01f && FMath::Abs(RegardPitch) < .01f)) return;
	const FBoneContainer& BC = Output.Pose.GetBoneContainer();
	if (!bOsRegardInitialises)
	{
		const FName Names[3] = { TEXT("Chest"), TEXT("Neck"), TEXT("Head") };
		for (int32 I = 0; I < 3; ++I) { OsRegard[I].BoneName = Names[I]; OsRegard[I].Initialize(BC); }
		bOsRegardInitialises = true;
	}
	FCSPose<FCompactPose> CS; CS.InitPose(Output.Pose);
	const FVector Up = Composant.InverseTransformVectorNoScale(FVector::UpVector).GetSafeNormal();
	const FVector Right = Composant.InverseTransformVectorNoScale(DroitePerso).GetSafeNormal();
	const float Weights[3] = { .15f, .35f, .5f };
	for (int32 I = 0; I < 3; ++I)
	{
		const FCompactPoseBoneIndex Bone = OsRegard[I].GetCompactPoseIndex(BC);
		if (Bone == INDEX_NONE) continue;
		FTransform T = CS.GetComponentSpaceTransform(Bone);
		const FQuat Delta = FQuat(Up, FMath::DegreesToRadians(RegardYaw * Weights[I])) * FQuat(Right, FMath::DegreesToRadians(-RegardPitch * Weights[I]));
		T.SetRotation((Delta * T.GetRotation()).GetNormalized());
		const FBoneTransform Change(Bone, T); CS.SafeSetCSBoneTransforms(MakeArrayView(&Change, 1));
	}
	FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS), Output.Pose);
}

namespace
{
	float LissePose(float X, float A, float B) { const float T = FMath::Clamp((X - A) / (B - A), 0.f, 1.f); return T * T * (3.f - 2.f * T); }
}

// src/vehicleEntryPose.js : pose de repos, hanches à leur place, buste penché, tête baissée sous le bord du toit,
// jambes et bras par IK à deux os (genoux vers l'avant, coudes en arrière), pieds tournés, mains dans leur pose de
// repos ; fondu depuis la marche sur les 0,16 premières secondes.
void FCasaAnimProxy::PoseEntree(FPoseContext& Output)
{
	const FBoneContainer& BC = Output.Pose.GetBoneContainer();
	auto Os = [&](const FString& Nom) { FBoneReference R(*Nom); R.Initialize(BC); return R.GetCompactPoseIndex(BC); };
	const FCompactPoseBoneIndex Hanches = Os(TEXT("Hips")), Dos = Os(TEXT("Spine")), Torse = Os(TEXT("Chest")), Cou = Os(TEXT("Neck")), Tete = Os(TEXT("Head"));
	const TCHAR* Cote[2] = { TEXT("Left"), TEXT("Right") };
	const FCompactPoseBoneIndex Aucun(INDEX_NONE);
	FCompactPoseBoneIndex Cuisse[2] = { Aucun, Aucun }, Jambe[2] = { Aucun, Aucun }, Pied[2] = { Aucun, Aucun }, Bras[2] = { Aucun, Aucun }, AvantBras[2] = { Aucun, Aucun }, Main[2] = { Aucun, Aucun };
	for (int32 c = 0; c < 2; ++c)
	{
		Cuisse[c] = Os(FString(Cote[c]) + TEXT("UpLeg")); Jambe[c] = Os(FString(Cote[c]) + TEXT("Leg")); Pied[c] = Os(FString(Cote[c]) + TEXT("Foot"));
		Bras[c] = Os(FString(Cote[c]) + TEXT("Arm")); AvantBras[c] = Os(FString(Cote[c]) + TEXT("ForeArm")); Main[c] = Os(FString(Cote[c]) + TEXT("Hand"));
		if (Cuisse[c] == INDEX_NONE || Jambe[c] == INDEX_NONE || Pied[c] == INDEX_NONE || Bras[c] == INDEX_NONE || AvantBras[c] == INDEX_NONE || Main[c] == INDEX_NONE) return;
	}
	if (Hanches == INDEX_NONE || Dos == INDEX_NONE || Torse == INDEX_NONE || Cou == INDEX_NONE || Tete == INDEX_NONE) return;

	FCompactPose Marche; Marche.CopyBonesFrom(Output.Pose);
	Output.Pose.ResetToRefPose();
	const FTransform MainRepos[2] = { Output.Pose[Main[0]], Output.Pose[Main[1]] };
	FCSPose<FCompactPose> CS; CS.InitPose(Output.Pose);
	const FTransform VersComposant = Composant.Inverse();
	const FVector F = VersComposant.TransformVectorNoScale(AvantPerso).GetSafeNormal();
	const FVector D = VersComposant.TransformVectorNoScale(DroitePerso).GetSafeNormal();
	const FVector H = VersComposant.TransformVectorNoScale(FVector::UpVector).GetSafeNormal();
	const FVector G = -D;   // gauche
	const FQuat PiedRepos[2] = { CS.GetComponentSpaceTransform(Pied[0]).GetRotation(), CS.GetComponentSpaceTransform(Pied[1]).GetRotation() };
	auto Poser = [&](FCompactPoseBoneIndex i, const FTransform& T) { FBoneTransform B(i, T); CS.SafeSetCSBoneTransforms(TConstArrayView<FBoneTransform>(&B, 1)); };
	// hanches
	FTransform TH = CS.GetComponentSpaceTransform(Hanches); TH.SetLocation(VersComposant.TransformPosition(Entree.Hanches)); Poser(Hanches, TH);
	// buste : le haut de chaque os penché vers « Vers » de « Angle » (rad)
	auto Pencher = [&](FCompactPoseBoneIndex i, float Angle, const FVector& Vers)
	{
		if (FMath::Abs(Angle) < 1e-5f) return;
		FTransform T = CS.GetComponentSpaceTransform(i);
		T.SetRotation(FQuat(FVector::CrossProduct(H, Vers).GetSafeNormal(), Angle) * T.GetRotation()); Poser(i, T);
	};
	Pencher(Hanches, Entree.Penche * 0.22f, F); Pencher(Hanches, Entree.PencheCote * 0.3f, D);
	Pencher(Dos, Entree.Penche * 0.38f, F); Pencher(Dos, Entree.PencheCote * 0.7f, D);
	Pencher(Torse, Entree.Penche * 0.40f, F);
	Pencher(Cou, -Entree.Penche * 0.35f, F); Pencher(Tete, -Entree.Penche * 0.15f, F);
	// tête sous le bord du toit : on baisse les hanches
	if (Entree.bToit)
	{
		const FVector T = Composant.TransformPosition(CS.GetComponentSpaceTransform(Tete).GetLocation());
		const float Dedans = LissePose(FVector::DotProduct(Entree.ToitBord - T, Entree.ToitCote), 0.f, 15.f);
		const float Bas = FMath::Max(0.f, float(T.Z) + 23.f + 2.5f - Entree.ToitZ) * Dedans;
		if (Bas > 0.f) { FTransform T2 = CS.GetComponentSpaceTransform(Hanches); T2.AddToTranslation(-H * Bas); Poser(Hanches, T2); }
	}
	for (int32 c = 0; c < 2; ++c)
	{
		const float S = c == 0 ? 1.f : -1.f;
		// jambe : genou vers l'avant, un peu dehors et en haut
		{
			FTransform A = CS.GetComponentSpaceTransform(Cuisse[c]), B = CS.GetComponentSpaceTransform(Jambe[c]), E = CS.GetComponentSpaceTransform(Pied[c]);
			const FVector Pole = (G * 0.18f * S + H * 0.35f + F).GetSafeNormal();
			AnimationCore::SolveTwoBoneIK(A, B, E, B.GetLocation() + Pole * 100.f, VersComposant.TransformPosition(Entree.Pieds[c]), false, 1.0, 1.0);
			E.SetRotation(FQuat(H, FMath::DegreesToRadians(Entree.LacetPieds[c])) * PiedRepos[c]);
			FBoneTransform L[3] = { FBoneTransform(Cuisse[c], A), FBoneTransform(Jambe[c], B), FBoneTransform(Pied[c], E) };
			CS.SafeSetCSBoneTransforms(TConstArrayView<FBoneTransform>(L, 3));
		}
		// bras : coude en arrière et en bas, main dans sa pose de repos
		{
			FTransform A = CS.GetComponentSpaceTransform(Bras[c]), B = CS.GetComponentSpaceTransform(AvantBras[c]), E = CS.GetComponentSpaceTransform(Main[c]);
			const FVector Pole = (G * 0.10f * S - H * 0.4f - F).GetSafeNormal();
			AnimationCore::SolveTwoBoneIK(A, B, E, B.GetLocation() + Pole * 100.f, VersComposant.TransformPosition(Entree.Mains[c]), false, 1.0, 1.0);
			E.SetRotation(B.GetRotation() * MainRepos[c].GetRotation());
			FBoneTransform L[3] = { FBoneTransform(Bras[c], A), FBoneTransform(AvantBras[c], B), FBoneTransform(Main[c], E) };
			CS.SafeSetCSBoneTransforms(TConstArrayView<FBoneTransform>(L, 3));
		}
	}
	FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS), Output.Pose);
	// fondu depuis la marche
	const float W = LissePose(Entree.Ecoule, 0.f, 0.16f);
	if (W < 1.f)
	{
		FCompactPose Pose; Pose.CopyBonesFrom(Output.Pose);
		FBlendedCurve C1, C2; C1.CopyFrom(Output.Curve); C2.CopyFrom(Output.Curve);
		UE::Anim::FStackAttributeContainer A1, A2, A3;
		FAnimationPoseData P1(Pose, C1, A1), P2(Marche, C2, A2), Sortie(Output.Pose, Output.Curve, A3);
		FAnimationRuntime::BlendTwoPosesTogether(P1, P2, W, Sortie);
	}
}

// Location-only two-bone IK: keep the animated wrist/fingers, and never reset the full pose.
void FCasaAnimProxy::AjusterMains(FPoseContext& Output)
{
    const float Porte = FMath::Clamp(Output.Curve.Get(FName(TEXT("CarDriverDoorLeftHand"))), 0.f, 1.f);
    const float VolantG = Entree.bConduiteIK ? 1.f : FMath::Clamp(Output.Curve.Get(FName(TEXT("SteeringWheelLeftHandIKAlpha"))), 0.f, 1.f);
    const float VolantD = Entree.bConduiteIK ? 1.f : FMath::Clamp(Output.Curve.Get(FName(TEXT("SteeringWheelRightHandIKAlpha"))), 0.f, 1.f);
    const FVector Poignee = Entree.bPoigneeExterieure ? Entree.PoigneeExterieure : Entree.PoigneeInterieure;
    const float PoidsIK[2] = { FMath::Max(Porte, VolantG), VolantD };
    const FVector Cibles[2] = { Porte > VolantG ? Poignee : Entree.VolantMains[0], Entree.VolantMains[1] };
    const FBoneContainer& BC = Output.Pose.GetBoneContainer();
    auto Os = [&](const FString& Nom) { FBoneReference R(*Nom); R.Initialize(BC); return R.GetCompactPoseIndex(BC); };
    FCSPose<FCompactPose> CS; CS.InitPose(Output.Pose);
    const FTransform Inverse = Composant.Inverse();
    // A low sports-car handle needs the torso to bend, rather than stretching the arm.
    // Rotate only the spine subtree: the pelvis, feet and root-motion trajectory stay intact.
    if (Porte > 0.001f)
    {
        const FCompactPoseBoneIndex Spine = Os(TEXT("Spine")), Bras = Os(TEXT("LeftArm")), Coude = Os(TEXT("LeftForeArm")), Main = Os(TEXT("LeftHand"));
        if (Spine != INDEX_NONE && Bras != INDEX_NONE && Coude != INDEX_NONE && Main != INDEX_NONE)
        {
            const FVector Epaule = CS.GetComponentSpaceTransform(Bras).GetLocation();
            const FVector CoudePos = CS.GetComponentSpaceTransform(Coude).GetLocation();
            const FVector MainPos = CS.GetComponentSpaceTransform(Main).GetLocation();
            const FVector But = Inverse.TransformPosition(Poignee);
            const float LongueurBras = FVector::Distance(Epaule, CoudePos) + FVector::Distance(CoudePos, MainPos);
            const float Manque = FMath::Max(0.f, float(FVector::Distance(Epaule, But)) - LongueurBras * .97f);
            const FVector Haut = Inverse.TransformVectorNoScale(FVector::UpVector).GetSafeNormal();
            const FVector Vers = FVector::VectorPlaneProject(But - Epaule, Haut).GetSafeNormal();
            FTransform Dos = CS.GetComponentSpaceTransform(Spine);
            const float Levier = FMath::Max(20.f, float(FVector::Distance(Dos.GetLocation(), Epaule)));
            const float Angle = FMath::Clamp(Manque / Levier, 0.f, 1.1f) * Porte;
            const FVector Axe = FVector::CrossProduct(Haut, Vers).GetSafeNormal();
            if (!Axe.IsNearlyZero() && Angle > .0001f)
            {
                Dos.SetRotation(FQuat(Axe, Angle) * Dos.GetRotation());
                const FBoneTransform B(Spine, Dos);
                CS.SafeSetCSBoneTransforms(TConstArrayView<FBoneTransform>(&B, 1));
            }
        }
    }
    for (int32 c = 0; c < 2; ++c)
    {
        if (PoidsIK[c] < 0.001f || Cibles[c].ContainsNaN()) continue;
        const FString Prefixe = c == 0 ? TEXT("Left") : TEXT("Right");
        const FCompactPoseBoneIndex Bras = Os(Prefixe + TEXT("Arm")), Coude = Os(Prefixe + TEXT("ForeArm")), Main = Os(Prefixe + TEXT("Hand"));
        if (Bras == INDEX_NONE || Coude == INDEX_NONE || Main == INDEX_NONE) continue;
        FTransform A = CS.GetComponentSpaceTransform(Bras), B = CS.GetComponentSpaceTransform(Coude), E = CS.GetComponentSpaceTransform(Main);
        const FTransform Avant[3] = { A, B, E };
        const FVector Axe = (E.GetLocation() - A.GetLocation()).GetSafeNormal();
        FVector Pole = B.GetLocation() - A.GetLocation(); Pole -= Axe * FVector::DotProduct(Pole, Axe);
        if (!Pole.Normalize()) Pole = Inverse.TransformVectorNoScale(FVector(0.f, c == 0 ? -1.f : 1.f, -0.5f)).GetSafeNormal();
        AnimationCore::SolveTwoBoneIK(A, B, E, A.GetLocation() + Pole * 100.f, Inverse.TransformPosition(Cibles[c]), false, 1.0, 1.0);
        if (bMesurerIK)
        {
            const float AvantCm = FVector::Distance(Composant.TransformPosition(Avant[2].GetLocation()), Cibles[c]);
            const float ApresCm = FVector::Distance(Composant.TransformPosition(E.GetLocation()), Cibles[c]);
            UE_LOG(LogTemp, Display, TEXT("[ik] t=%.3f conduite=%d main=%d contact=%s alpha=%.3f avant_cm=%.3f apres_cm=%.3f epaule=%s cible=%s main_avant=%s"), Entree.TempsSequence, Entree.bConduiteIK, c, c == 0 && Porte > VolantG ? (Entree.bPoigneeExterieure ? TEXT("exterieur") : TEXT("interieur")) : TEXT("volant"), PoidsIK[c], AvantCm, ApresCm, *Composant.TransformPosition(Avant[0].GetLocation()).ToString(), *Cibles[c].ToString(), *Composant.TransformPosition(Avant[2].GetLocation()).ToString());
        }
        // Preserve animated local wrist orientation while the forearm follows the target.
        E.SetRotation(B.GetRotation() * Avant[1].GetRotation().Inverse() * Avant[2].GetRotation());
        FTransform Resultat[3]; const FTransform Apres[3] = { A, B, E };
        for (int32 i = 0; i < 3; ++i) Resultat[i].Blend(Avant[i], Apres[i], PoidsIK[c]);
        FBoneTransform OsTransformes[3] = { FBoneTransform(Bras, Resultat[0]), FBoneTransform(Coude, Resultat[1]), FBoneTransform(Main, Resultat[2]) };
        CS.SafeSetCSBoneTransforms(TConstArrayView<FBoneTransform>(OsTransformes, 3));
    }
    FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS), Output.Pose);
}
