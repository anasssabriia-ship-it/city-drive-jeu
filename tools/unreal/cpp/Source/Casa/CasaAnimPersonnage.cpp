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
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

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
	// (2026-12-01) posture : Donnees/personnage.ini ; -CasaPersoAvant (rendu d'avant l'étape personnage), -CasaSansPosture,
	// -CasaSansMainsMur
	ReglagesPosture.Charger();
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaPersoAvant")) || FParse::Param(FCommandLine::Get(), TEXT("CasaSansPosture"))) ReglagesPosture.bPosture = false;
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaPersoAvant")) || FParse::Param(FCommandLine::Get(), TEXT("CasaSansMainsMur"))) ReglagesPosture.bMainsMur = false;
	P.Reg = ReglagesPosture;
}

void FCasaReglagesPosture::Charger()
{
	TArray<FString> Lignes;
	if (!FFileHelper::LoadFileToStringArray(Lignes, *(FPaths::ProjectDir() / TEXT("Donnees/personnage.ini")))) return;
	TMap<FString, float> R;
	for (const FString& L : Lignes)
	{
		FString C, V;
		if (!L.StartsWith(TEXT("#")) && L.Split(TEXT("="), &C, &V)) R.Add(C.TrimStartAndEnd(), FCString::Atof(*V.TrimStartAndEnd()));
	}
	auto Lire = [&](const TCHAR* N, float& X) { if (const float* V = R.Find(N)) X = *V; };
	float Po = bPosture ? 1.f : 0.f, Mm = bMainsMur ? 1.f : 0.f;
	Lire(TEXT("Posture"), Po); Lire(TEXT("MainsMur"), Mm); bPosture = Po > .5f; bMainsMur = Mm > .5f;
	Lire(TEXT("Repos"), Repos); Lire(TEXT("PeriodeAppui"), PeriodeAppui); Lire(TEXT("DecalHanche"), DecalHanche);
	Lire(TEXT("BaisseHanche"), BaisseHanche); Lire(TEXT("BascBassin"), BascBassin); Lire(TEXT("ContreBuste"), ContreBuste);
	Lire(TEXT("DemiLargeurPieds"), DemiLargeurPieds); Lire(TEXT("ResserrerPieds"), ResserrerPieds); Lire(TEXT("AvancePiedLibre"), AvancePiedLibre);
	Lire(TEXT("PiedLibreDehors"), PiedLibreDehors); Lire(TEXT("BrasRepos"), BrasRepos); Lire(TEXT("BrasMarche"), BrasMarche);
	Lire(TEXT("BrasEcart"), BrasEcart); Lire(TEXT("BrasAvant"), BrasAvant); Lire(TEXT("Coude"), Coude); Lire(TEXT("Detendre"), Detendre);
	Lire(TEXT("LacetBuste"), LacetBuste); Lire(TEXT("Respiration"), Respiration); Lire(TEXT("TeteLacet"), TeteLacet);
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
		Mur = A->MainsMur;
		Reg = A->ReglagesPosture;
		bMesurePosture = FCString::Strifind(FCommandLine::Get(), TEXT("CasaTestPerso")) != nullptr || FParse::Param(FCommandLine::Get(), TEXT("CasaMesurePosture"));
		Action.Sequence = A->ActionSequence;
		Action.Temps = A->ActionTemps;
		Action.Poids = A->ActionPoids;
		Action.bGarderHipsZ = A->bActionGarderHipsZ;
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
			bRegardAutorise = PC->IsLocalController() && PC->AutoriseRegardLocomotion() && !Entree.bActif && !Entree.Sequence && Action.Poids < 0.05f;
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
	if (bRetarget)
	{
		TempsIdle += Dt;
		// (2026-12-01) poids de la posture de repos (à l'arrêt, au sol, sans action) et du correctif des bras en marche
		const float Dc = FMath::Clamp(Dt, 0.f, .1f);
		const bool bLibre = !bEnAir && !Entree.bActif && !Entree.Sequence && Action.Poids < .05f;
		const float CibleRepos = bLibre ? 1.f - FMath::SmoothStep(.12f, .7f, Vitesse) : 0.f;
		const float CibleMarche = bLibre ? FMath::SmoothStep(.12f, .7f, Vitesse) : 0.f;
		PoidsRepos += (CibleRepos - PoidsRepos) * (1.f - FMath::Exp(-(CibleRepos > PoidsRepos ? 2.5f : 9.f) * Dc));
		PoidsMarche += (CibleMarche - PoidsMarche) * (1.f - FMath::Exp(-8.f * Dc));
		TempsPosture += Dc;
		Retarget.Update_AnyThread(FAnimationUpdateContext(this, Dt));
		return;
	}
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
		else { AppliquerPosture(Output); AppliquerMainsMur(Output); AppliquerRegard(Output); AppliquerAction(Output); }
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
	else { AppliquerRegard(Output); AppliquerAction(Output); }
	return true;
}

void FCasaAnimProxy::AppliquerAction(FPoseContext& Output)
{
	if (!Action.Sequence || Action.Poids < 0.005f || Entree.Sequence || Entree.bActif) return;
	const float D = (float)Action.Sequence->GetPlayLength();
	if (D <= 0.01f) return;
	const float T = FMath::Clamp(Action.Temps, 0.f, D - 0.001f);

	FCompactPose PoseAct; PoseAct.SetBoneContainer(&Output.Pose.GetBoneContainer());
	FBlendedCurve CourbeAct; CourbeAct.InitFrom(Output.Curve);
	UE::Anim::FStackAttributeContainer AttrAct;
	FAnimationPoseData DataAct(PoseAct, CourbeAct, AttrAct);
	Action.Sequence->GetAnimationPose(DataAct, FAnimExtractContext((double)T, false));

	// Ancrage propre des hanches (os 0) dans la capsule : jamais de derive XY ni d'enfoncement dans le sol
	if (PoseAct.GetNumBones() > 0 && Output.Pose.GetNumBones() > 0)
	{
		const FCompactPoseBoneIndex RootIdx(0);
		const FVector BaseT = Output.Pose[RootIdx].GetTranslation();
		const FVector ActT = PoseAct[RootIdx].GetTranslation();
		const float Z = Action.bGarderHipsZ ? FMath::Clamp(float(ActT.Z), 24.f, 155.f) : float(BaseT.Z);
		PoseAct[RootIdx].SetTranslation(FVector(BaseT.X, BaseT.Y, Z));
	}

	const float W = FMath::Clamp(Action.Poids, 0.f, 1.f);
	// (2026-11-30, « il vole ») les coups de Manny retargetés sur morocco soulevaient tout le corps (pieds à 1-1,4 m du sol :
	// hanches / jambes de l'animation dans un autre repère). Pour les coups : seul le haut du corps (colonne, bras, tête)
	// vient de l'animation ; hanches et jambes restent celles de la locomotion GASP (pieds au sol). La roulade et le
	// franchissement (bGarderHipsZ) gardent tout le corps.
	if (!Action.bGarderHipsZ)
	{
		const FBoneContainer& BC = Output.Pose.GetBoneContainer();
		const FReferenceSkeleton& Ref = BC.GetReferenceSkeleton();
		for (FCompactPoseBoneIndex I : PoseAct.ForEachBoneIndex())
		{
			const int32 IR = BC.MakeMeshPoseIndex(I).GetInt();
			const FString Nom = Ref.GetBoneName(IR).ToString();
			if (I.GetInt() == 0 || Nom == TEXT("Hips") || Nom.Contains(TEXT("Leg")) || Nom.Contains(TEXT("Foot")) || Nom.Contains(TEXT("Toe")))
				PoseAct[I] = Output.Pose[I];
			else
			{
				// rotations seules : les translations des os de Manny étiraient la colonne de morocco (buste allongé, t-shirt déformé)
				PoseAct[I].SetTranslation(Output.Pose[I].GetTranslation());
				PoseAct[I].SetScale3D(Output.Pose[I].GetScale3D());
			}
		}
	}
	if (W >= 0.995f)
	{
		Output.Pose.CopyBonesFrom(PoseAct);
		Output.Curve.CopyFrom(CourbeAct);
	}
	else
	{
		FCompactPose BasePose; BasePose.CopyBonesFrom(Output.Pose);
		FBlendedCurve BaseCurve; BaseCurve.CopyFrom(Output.Curve);
		UE::Anim::FStackAttributeContainer AttrBase, AttrOut;
		FAnimationPoseData DataBase(BasePose, BaseCurve, AttrBase);
		FAnimationPoseData DataOut(Output.Pose, Output.Curve, AttrOut);
		FAnimationRuntime::BlendTwoPosesTogether(DataAct, DataBase, W, DataOut);
	}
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

// (2026-12-01, étape personnage du plan Sleeping Dogs, point 12) Le repos GASP retargeté sur morocco gardait une pose en A
// (bras écartés, coudes pliés) et des pieds très écartés, symétriques. Superposition procédurale, en repère composant :
//  - appui sur une jambe qui change lentement (période PeriodeAppui) : hanches décalées vers la jambe d'appui, bassin
//    basculé (la hanche libre descend), buste en contre-bascule ; pieds replantés par IK, écart ramené à DemiLargeurPieds,
//    pied libre un peu en avant et en dehors ;
//  - bras relâchés le long du corps (écart BrasEcart, coude ~Coude degrés), variations lentes et différentes par bras ;
//  - respiration, lacet du buste et de la tête très légers.
// En marche, seul l'écart des bras est réduit (BrasMarche) : le balancement reste celui de GASP.
void FCasaAnimProxy::AppliquerPosture(FPoseContext& Output)
{
	if (!Reg.bPosture) return;
	const float W = FMath::Clamp(PoidsRepos * Reg.Repos, 0.f, 1.f);
	const float WM = FMath::Clamp(PoidsMarche * Reg.BrasMarche, 0.f, 1.f);
	if (W < .005f && WM < .005f) return;
	const FBoneContainer& BC = Output.Pose.GetBoneContainer();
	static const TCHAR* Noms[17] = { TEXT("Hips"), TEXT("Spine"), TEXT("Chest"), TEXT("Neck"), TEXT("Head"),
		TEXT("LeftUpLeg"), TEXT("LeftLeg"), TEXT("LeftFoot"), TEXT("RightUpLeg"), TEXT("RightLeg"), TEXT("RightFoot"),
		TEXT("LeftArm"), TEXT("LeftForeArm"), TEXT("LeftHand"), TEXT("RightArm"), TEXT("RightForeArm"), TEXT("RightHand") };
	if (!bOsPosture) { for (int32 i = 0; i < 17; ++i) { OsP[i].BoneName = Noms[i]; OsP[i].Initialize(BC); } bOsPosture = true; }
	TArray<FCompactPoseBoneIndex, TInlineAllocator<17>> I;
	for (int32 i = 0; i < 17; ++i) { I.Add(OsP[i].GetCompactPoseIndex(BC)); if (I[i] == INDEX_NONE) return; }
	enum { Hanches, Dos, Torse, Cou, Tete, CuisseG, JambeG, PiedG, CuisseD, JambeD, PiedD, BrasG, AvBrasG, MainG, BrasD, AvBrasD, MainD };

	FCSPose<FCompactPose> CS; CS.InitPose(Output.Pose);
	const FTransform Vers = Composant.Inverse();
	const FVector F = Vers.TransformVectorNoScale(AvantPerso).GetSafeNormal();
	const FVector D = Vers.TransformVectorNoScale(DroitePerso).GetSafeNormal();
	const FVector H = Vers.TransformVectorNoScale(FVector::UpVector).GetSafeNormal();
	auto Pos = [&](int32 k) { return CS.GetComponentSpaceTransform(I[k]).GetLocation(); };
	auto Poser = [&](int32 k, const FTransform& Tr) { const FBoneTransform B(I[k], Tr); CS.SafeSetCSBoneTransforms(MakeArrayView(&B, 1)); };
	auto Tourner = [&](int32 k, const FQuat& Q) { FTransform Tr = CS.GetComponentSpaceTransform(I[k]); Tr.SetRotation((Q * Tr.GetRotation()).GetNormalized()); Poser(k, Tr); };
	auto Incline = [&](const FVector& De, const FVector& Vers2, float Deg) { const float R = FMath::DegreesToRadians(Deg); return FQuat::FindBetweenNormals(De, (De * FMath::Cos(R) + Vers2 * FMath::Sin(R)).GetSafeNormal()); };
	auto Abduction = [&](int32 Epaule, int32 Coude, float Cote)   // angle (degrés) du bras par rapport à la verticale, côté extérieur > 0
	{
		const FVector U = (Pos(Coude) - Pos(Epaule)).GetSafeNormal();
		return FMath::RadiansToDegrees(FMath::Atan2(float(FVector::DotProduct(U, D * Cote)), float(FVector::DotProduct(U, -H))));
	};
	const float T = TempsPosture;
	const float Mesure0[4] = { Abduction(BrasG, AvBrasG, -1.f), Abduction(BrasD, AvBrasD, 1.f),
		float(FVector::DotProduct(Pos(PiedG) - Pos(Hanches), -D)), float(FVector::DotProduct(Pos(PiedD) - Pos(Hanches), D)) };

	if (W > .005f)
	{
		// --- appui : +1 = jambe droite porteuse
		const float Appui = FMath::Clamp(1.7f * FMath::Sin(2.f * PI * T / FMath::Max(2.f, Reg.PeriodeAppui) + .6f), -1.f, 1.f);
		const FVector Hanche0 = Pos(Hanches);
		const FTransform PiedAvant[2] = { CS.GetComponentSpaceTransform(I[PiedG]), CS.GetComponentSpaceTransform(I[PiedD]) };
		{
			FTransform TH = CS.GetComponentSpaceTransform(I[Hanches]);
			TH.AddToTranslation((D * (Appui * Reg.DecalHanche) - H * (Reg.BaisseHanche * FMath::Abs(Appui))) * W);
			TH.SetRotation((Incline(D, H, Appui * Reg.BascBassin * W) * TH.GetRotation()).GetNormalized());
			Poser(Hanches, TH);
		}
		// buste : contre-bascule, lacet lent, respiration ; tête : petit lacet
		Tourner(Dos, Incline(D, H, -Appui * Reg.BascBassin * Reg.ContreBuste * .6f * W));
		Tourner(Torse, Incline(D, H, -Appui * Reg.BascBassin * Reg.ContreBuste * .4f * W)
			* FQuat(H, FMath::DegreesToRadians(Reg.LacetBuste * W * FMath::Sin(2.f * PI * T / 9.3f)))
			* Incline(F, H, Reg.Respiration * W * FMath::Sin(2.f * PI * T / 4.4f)));
		Tourner(Tete, FQuat(H, FMath::DegreesToRadians(Reg.TeteLacet * W * FMath::Sin(2.f * PI * T / 11.7f + 1.f))));
		// --- jambes : pieds replantés, écart réduit, pied libre en avant / en dehors
		for (int32 c = 0; c < 2; ++c)
		{
			const float Cote = c == 0 ? -1.f : 1.f;   // gauche : -D
			const int32 A = c == 0 ? CuisseG : CuisseD, B = c == 0 ? JambeG : JambeD, E = c == 0 ? PiedG : PiedD;
			FVector Cible = PiedAvant[c].GetLocation();
			const float Lat = FVector::DotProduct(Cible - Hanche0, D * Cote);
			if (Lat > Reg.DemiLargeurPieds) Cible -= D * Cote * ((Lat - Reg.DemiLargeurPieds) * Reg.ResserrerPieds * W);
			const float Libre = FMath::Max(0.f, c == 0 ? Appui : -Appui);   // appui à droite -> pied gauche libre
			Cible += (F * Reg.AvancePiedLibre + D * Cote * 1.5f) * Libre * W;
			FTransform TA = CS.GetComponentSpaceTransform(I[A]), TB = CS.GetComponentSpaceTransform(I[B]), TE = CS.GetComponentSpaceTransform(I[E]);
			const FVector Pole = TB.GetLocation() + (F + D * Cote * .15f).GetSafeNormal() * 100.f;
			AnimationCore::SolveTwoBoneIK(TA, TB, TE, Pole, Cible, false, 1.0, 1.0);
			TE.SetRotation((FQuat(H, FMath::DegreesToRadians(Reg.PiedLibreDehors * Libre * W * -Cote)) * PiedAvant[c].GetRotation()).GetNormalized());
			FBoneTransform L[3] = { FBoneTransform(I[A], TA), FBoneTransform(I[B], TB), FBoneTransform(I[E], TE) };
			CS.SafeSetCSBoneTransforms(TConstArrayView<FBoneTransform>(L, 3));
		}
	}
	// --- bras : écart ramené vers BrasEcart (repos : BrasRepos, marche : BrasMarche), puis au repos direction et coude
	const float K = FMath::Max(W * Reg.BrasRepos, WM);
	for (int32 c = 0; c < 2; ++c)
	{
		const float Cote = c == 0 ? -1.f : 1.f;
		const int32 A = c == 0 ? BrasG : BrasD, B = c == 0 ? AvBrasG : AvBrasD, E = c == 0 ? MainG : MainD;
		const FVector S = D * Cote;
		FVector U = (Pos(B) - Pos(A)).GetSafeNormal();
		const float Ul = FVector::DotProduct(U, S), Uh = FVector::DotProduct(U, -H);
		const float R = FMath::Sqrt(Ul * Ul + Uh * Uh);
		if (R > .05f && K > .001f)
		{
			const float Ang = FMath::Atan2(Ul, Uh), Cible = FMath::Atan2(Reg.BrasEcart, 1.f);
			const float Nouv = Ang - (Ang - Cible) * K;
			const FVector U2 = (U - S * Ul + H * Uh + (S * FMath::Sin(Nouv) - H * FMath::Cos(Nouv)) * R).GetSafeNormal();
			Tourner(A, FQuat::FindBetweenNormals(U, U2));
			U = U2;
		}
		if (W > .005f)
		{
			// direction de repos : le long du corps, un peu en avant, variation lente propre à chaque bras
			const float Var = FMath::Sin(2.f * PI * T / (c == 0 ? 8.1f : 10.6f) + c * 2.1f);
			const FVector Repos = (-H + F * (Reg.BrasAvant + .05f * Var) + S * Reg.BrasEcart).GetSafeNormal();
			Tourner(A, FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(U, Repos), W * Reg.BrasRepos * .6f));
			// coude : on déplie jusqu'à ~Coude degrés
			const FVector Ub = (Pos(B) - Pos(A)).GetSafeNormal(), V = (Pos(E) - Pos(B)).GetSafeNormal();
			const float Pli = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(FVector::DotProduct(Ub, V)), -1.f, 1.f)));
			const float But = Reg.Coude + 4.f * Var;
			const FVector Axe = FVector::CrossProduct(Ub, V).GetSafeNormal();
			if (Pli > But && !Axe.IsNearlyZero())
				Tourner(B, FQuat(Axe, -FMath::DegreesToRadians((Pli - But) * Reg.Detendre * W)));
		}
	}
	if (bMesurePosture && W > .9f && T > ProchaineMesure)
	{
		ProchaineMesure = T + 1.5f;
		UE_LOG(LogTemp, Display, TEXT("[posture] t=%.1f bras G/D %.1f/%.1f deg -> %.1f/%.1f ; demi-ecart pieds G/D %.1f/%.1f cm -> %.1f/%.1f"),
			T, Mesure0[0], Mesure0[1], Abduction(BrasG, AvBrasG, -1.f), Abduction(BrasD, AvBrasD, 1.f), Mesure0[2], Mesure0[3],
			float(FVector::DotProduct(Pos(PiedG) - Pos(Hanches), -D)), float(FVector::DotProduct(Pos(PiedD) - Pos(Hanches), D)));
	}
	FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS), Output.Pose);
}

// (2026-12-01, point 14) mains posées sur un mur : IK à deux os vers les cibles du contrôleur (paume au mur),
// coude vers le bas et l'extérieur, orientation du poignet gardée par rapport à l'avant-bras.
void FCasaAnimProxy::AppliquerMainsMur(FPoseContext& Output)
{
	if (!Reg.bMainsMur || (Mur.Poids[0] < .005f && Mur.Poids[1] < .005f)) return;
	const FBoneContainer& BC = Output.Pose.GetBoneContainer();
	auto Os = [&](const TCHAR* Nom) { FBoneReference R(Nom); R.Initialize(BC); return R.GetCompactPoseIndex(BC); };
	FCSPose<FCompactPose> CS; CS.InitPose(Output.Pose);
	const FTransform Vers = Composant.Inverse();
	const FVector H = Vers.TransformVectorNoScale(FVector::UpVector).GetSafeNormal();
	const FVector D = Vers.TransformVectorNoScale(DroitePerso).GetSafeNormal();
	for (int32 c = 0; c < 2; ++c)
	{
		const float Pd = FMath::Clamp(Mur.Poids[c], 0.f, 1.f);
		if (Pd < .005f || Mur.Cibles[c].ContainsNaN()) continue;
		const FCompactPoseBoneIndex Bras = Os(c == 0 ? TEXT("LeftArm") : TEXT("RightArm")), Coude = Os(c == 0 ? TEXT("LeftForeArm") : TEXT("RightForeArm")), Main = Os(c == 0 ? TEXT("LeftHand") : TEXT("RightHand"));
		if (Bras == INDEX_NONE || Coude == INDEX_NONE || Main == INDEX_NONE) continue;
		FTransform A = CS.GetComponentSpaceTransform(Bras), B = CS.GetComponentSpaceTransform(Coude), E = CS.GetComponentSpaceTransform(Main);
		const FTransform Avant[3] = { A, B, E };
		const FVector Pole = B.GetLocation() + (D * (c == 0 ? -1.f : 1.f) * .7f - H * .7f).GetSafeNormal() * 100.f;
		AnimationCore::SolveTwoBoneIK(A, B, E, Pole, Vers.TransformPosition(Mur.Cibles[c]), false, 1.0, 1.0);
		E.SetRotation(B.GetRotation() * Avant[1].GetRotation().Inverse() * Avant[2].GetRotation());
		FTransform Res[3]; const FTransform Apres[3] = { A, B, E };
		for (int32 i = 0; i < 3; ++i) Res[i].Blend(Avant[i], Apres[i], Pd);
		FBoneTransform L[3] = { FBoneTransform(Bras, Res[0]), FBoneTransform(Coude, Res[1]), FBoneTransform(Main, Res[2]) };
		CS.SafeSetCSBoneTransforms(TConstArrayView<FBoneTransform>(L, 3));
	}
	FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS), Output.Pose);
}
