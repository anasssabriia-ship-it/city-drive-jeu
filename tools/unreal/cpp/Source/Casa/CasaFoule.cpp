#include "CasaFoule.h"
#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"
#include "Animation/AttributesRuntime.h"
#include "BoneContainer.h"
#include "BonePose.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "Components/SkeletalMeshComponent.h"
#include "GroomComponent.h"
#include "GroomAsset.h"
#include "GroomBindingAsset.h"
#include "Misc/FileHelper.h"
#include "AssetCompilingManager.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

// ------------------------------------------------------------------ animation
void UCasaAnimPieton::Choisir(UAnimSequence* A, UAnimSequence* M, float Decalage)
{
	Attente = A; Marche = M;
	FCasaAnimPietonProxy& P = GetProxyOnGameThread<FCasaAnimPietonProxy>();
	P.Attente = A; P.Marche = M; P.TAttente = Decalage * 10.f; P.Phase = Decalage;
	if (M)
	{
		// vitesse de la marche d'après le déplacement de la racine sur un cycle
		const FTransform R = M->ExtractRootMotionFromRange(0.0, M->GetPlayLength(), FAnimExtractContext());
		const float D = R.GetTranslation().Size2D() / 100.f;
		P.VitesseMarche = D > 0.3f ? D / (float)M->GetPlayLength() : 1.3f;
	}
}

void FCasaAnimPietonProxy::PreUpdate(UAnimInstance* InAnimInstance, float Dt)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, Dt);
	if (const APawn* P = InAnimInstance->TryGetPawnOwner()) { FVector V = P->GetVelocity(); V.Z = 0; Vitesse = V.Size() / 100.f; }
	if (const UCasaAnimPieton* A = Cast<UCasaAnimPieton>(InAnimInstance))
	{
		Arme = A->ArmeCombat;
		Frappe = A->FrappeCombat;
		Recul = A->ReculCombat;
		RegardCible = A->RegardActif;
		if (const USkeletalMeshComponent* C = A->GetSkelMeshComponent()) RegardCS = C->GetComponentTransform().InverseTransformPosition(A->Regard);
	}
}

void FCasaAnimPietonProxy::Update(float Dt)
{
	FAnimInstanceProxy::Update(Dt);
	Dt = FMath::Clamp(Dt, 0.f, 0.1f);
	const float Cible = FMath::SmoothStep(0.05f, 0.5f, Vitesse);
	Poids += (Cible - Poids) * (1.f - FMath::Exp(-8.f * Dt));
	TAttente += Dt;
	RegardPoids += (RegardCible - RegardPoids) * (1.f - FMath::Exp(-(RegardCible > RegardPoids ? 3.f : 2.f) * Dt));
	if (Marche && Vitesse > 0.02f) Phase = FMath::Fmod(Phase + Dt * Vitesse / FMath::Max(0.3f, VitesseMarche) / (float)Marche->GetPlayLength(), 1.f);
}

bool FCasaAnimPietonProxy::Evaluate(FPoseContext& Output)
{
	auto Pose = [&](UAnimSequence* S, float T, FCompactPose& Out, FBlendedCurve& C)
	{
		UE::Anim::FStackAttributeContainer A;
		FAnimationPoseData D(Out, C, A);
		S->GetAnimationPose(D, FAnimExtractContext((double)T, false));
		// sur place : la racine reste à l'origine (le personnage avance par son déplacement)
		if (Out.GetNumBones() > 0) { FTransform& R = Out[FCompactPoseBoneIndex(0)]; R.SetTranslation(FVector(0, 0, R.GetTranslation().Z)); R.SetRotation(FQuat::Identity); }
	};
	if (!Attente && !Marche) { Output.ResetToRefPose(); return true; }
	FCompactPose A, B; A.SetBoneContainer(&Output.Pose.GetBoneContainer()); B.SetBoneContainer(&Output.Pose.GetBoneContainer());
	FBlendedCurve CA, CB; CA.InitFrom(Output.Curve); CB.InitFrom(Output.Curve);
	if (Attente) Pose(Attente, FMath::Fmod(TAttente, (float)Attente->GetPlayLength()), A, CA); else A.ResetToRefPose();
	if (Marche) Pose(Marche, Phase * (float)Marche->GetPlayLength(), B, CB); else B.ResetToRefPose();
	UE::Anim::FStackAttributeContainer AA, AB, AS;
	FAnimationPoseData PA(A, CA, AA), PB(B, CB, AB), Sortie(Output.Pose, Output.Curve, AS);
	FAnimationRuntime::BlendTwoPosesTogether(PB, PA, Poids, Sortie);
	// (2026-11-30, V10.1) Gestuelle combat lisible sur les MetaHumans (arme -> frappe -> recul)
	if (Arme > 0.01f || Frappe > 0.01f || Recul > 0.01f)
	{
		const FBoneContainer& BC = Output.Pose.GetBoneContainer();
		FCSPose<FCompactPose> CS; CS.InitPose(Output.Pose);
		auto Tourner = [&](const TCHAR* Nom, const FVector& Axe, float Deg)
		{
			if (FMath::Abs(Deg) < 0.2f) return;
			FBoneReference R(Nom); R.Initialize(BC);
			const FCompactPoseBoneIndex Idx = R.GetCompactPoseIndex(BC);
			if (Idx == INDEX_NONE) return;
			FTransform T = CS.GetComponentSpaceTransform(Idx);
			T.SetRotation((FQuat(Axe, FMath::DegreesToRadians(Deg)) * T.GetRotation()).GetNormalized());
			const FBoneTransform B(Idx, T);
			CS.SafeSetCSBoneTransforms(MakeArrayView(&B, 1));
		};
		// Dans SK_Base : +Y = avant, +X = gauche, +Z = haut
		const float Torsion = (-38.f * Arme) + (52.f * Frappe);
		Tourner(TEXT("spine_02"), FVector::UpVector, Torsion * 0.45f);
		Tourner(TEXT("spine_03"), FVector::UpVector, Torsion * 0.55f);
		Tourner(TEXT("spine_03"), FVector::RightVector, -24.f * Recul + 10.f * Frappe);
		Tourner(TEXT("head"), FVector::RightVector, -22.f * Recul);
		Tourner(TEXT("upperarm_r"), FVector::UpVector, -48.f * Arme + 76.f * Frappe);
		Tourner(TEXT("upperarm_r"), FVector::RightVector, 34.f * Arme + 58.f * Frappe - 20.f * Recul);
		Tourner(TEXT("lowerarm_r"), FVector::UpVector, 58.f * Arme + 16.f * Frappe);
		Tourner(TEXT("upperarm_l"), FVector::RightVector, 38.f * FMath::Max(Arme, Frappe));
		Tourner(TEXT("lowerarm_l"), FVector::UpVector, -55.f * FMath::Max(Arme, Frappe));
		FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS), Output.Pose);
	}
	// (2026-12-01, rues et façades) le piéton tourne la tête vers le joueur proche (cou 40 %, tête 60 %, ±70°, lacet seulement)
	if (RegardPoids > 0.01f && Arme < 0.01f && Frappe < 0.01f && Recul < 0.01f)
	{
		const FBoneContainer& BC = Output.Pose.GetBoneContainer();
		FBoneReference Tete(TEXT("head")), Cou(TEXT("neck_01"));
		Tete.Initialize(BC); Cou.Initialize(BC);
		const FCompactPoseBoneIndex IT = Tete.GetCompactPoseIndex(BC), IC = Cou.GetCompactPoseIndex(BC);
		if (IT != INDEX_NONE && IC != INDEX_NONE)
		{
			FCSPose<FCompactPose> CS; CS.InitPose(Output.Pose);
			const FVector Dir = RegardCS - CS.GetComponentSpaceTransform(IT).GetLocation();
			// SK_Base : +Y = avant, +X = gauche ; un angle positif autour de Z tourne +Y vers -X (droite)
			float Lacet = -FMath::RadiansToDegrees(FMath::Atan2(Dir.X, Dir.Y));
			if (FMath::Abs(Lacet) < 110.f)
			{
				Lacet = FMath::Clamp(Lacet, -70.f, 70.f) * RegardPoids;
				for (const TPair<FCompactPoseBoneIndex, float>& Os : { TPair<FCompactPoseBoneIndex, float>(IC, 0.4f), TPair<FCompactPoseBoneIndex, float>(IT, 0.6f) })
				{
					FTransform T = CS.GetComponentSpaceTransform(Os.Key);
					T.SetRotation((FQuat(FVector::UpVector, FMath::DegreesToRadians(Lacet * Os.Value)) * T.GetRotation()).GetNormalized());
					const FBoneTransform BT(Os.Key, T);
					CS.SafeSetCSBoneTransforms(MakeArrayView(&BT, 1));
				}
				FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS), Output.Pose);
			}
		}
	}
	return true;
}

// ------------------------------------------------------------------ habillage
bool FCasaFoule::Charger()
{
	if (bCharge) return Pietons.Num() > 0;
	bCharge = true;
	FString Texte;
	if (!FFileHelper::LoadFileToString(Texte, *(FPaths::ProjectDir() / TEXT("Donnees/pietons.json")))) return false;
	TArray<TSharedPtr<FJsonValue>> L;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Texte), L)) return false;
	for (const TSharedPtr<FJsonValue>& V : L)
	{
		const TSharedPtr<FJsonObject> O = V->AsObject();
		FPersonne P;
		for (const TSharedPtr<FJsonValue>& E : O->GetArrayField(TEXT("pieces")))
		{
			const TSharedPtr<FJsonObject> Q = E->AsObject();
			FPiece Pi; Pi.Emplacement = Q->GetStringField(TEXT("emplacement")); Pi.Maillage = Q->GetStringField(TEXT("maillage"));
			for (const TSharedPtr<FJsonValue>& M : Q->GetArrayField(TEXT("materiaux"))) Pi.Materiaux.Add(M->IsNull() ? FString() : M->AsString());
			P.Pieces.Add(Pi);
			// jeu d'animations selon le corps (Male/Female, NormalWeight/OverWeight/UnderWeight)
			if (Pi.Emplacement == TEXT("Additional_Body"))
				P.Jeu = FString(Pi.Maillage.Contains(TEXT("/Female/")) ? TEXT("F") : TEXT("M")) + TEXT("T") +
					(Pi.Maillage.Contains(TEXT("OverWeight")) ? TEXT("O") : Pi.Maillage.Contains(TEXT("UnderWeight")) ? TEXT("U") : TEXT("N"));
		}
		for (const TSharedPtr<FJsonValue>& E : O->GetArrayField(TEXT("cheveux")))
		{
			const TSharedPtr<FJsonObject> Q = E->AsObject();
			FCheveux C; C.Groom = Q->GetStringField(TEXT("groom")); Q->TryGetStringField(TEXT("liaison"), C.Liaison);
			P.Cheveux.Add(C);
		}
		Pietons.Add(P);
	}
	// femmes et hommes en alternance (le fichier les range par séries) : les N premiers préchargés sont mélangés
	TArray<FPersonne> F, H;
	for (FPersonne& P : Pietons) (P.Jeu.StartsWith(TEXT("F")) ? F : H).Add(MoveTemp(P));
	Pietons.Reset();
	for (int32 i = 0; i < FMath::Max(F.Num(), H.Num()); ++i) { if (i < F.Num()) Pietons.Add(MoveTemp(F[i])); if (i < H.Num()) Pietons.Add(MoveTemp(H[i])); }
	return Pietons.Num() > 0;
}

void FCasaFoule::Habiller(ACharacter* Ch, int32 Index, float Decalage)
{
	if (!Ch || !Charger()) return;
	const FPersonne& P = Pietons[Index % Pietons.Num()];
	USkeletalMeshComponent* Base = Ch->GetMesh();
	USkeletalMeshComponent* Tete = nullptr;
	for (const FPiece& Pi : P.Pieces)
	{
		USkeletalMesh* M = FindObject<USkeletalMesh>(nullptr, *Pi.Maillage);
		if (!M && Prets == 0) M = LoadObject<USkeletalMesh>(nullptr, *Pi.Maillage);
		if (!M) continue;
		USkeletalMeshComponent* C = Base;
		if (Pi.Emplacement != TEXT("CharacterMesh0"))
		{
			C = NewObject<USkeletalMeshComponent>(Ch);
			C->SetupAttachment(Base);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->bUseBoundsFromLeaderPoseComponent = true;
			C->RegisterComponent();
			Ch->AddInstanceComponent(C);
		}
		C->SetSkeletalMeshAsset(M);
		C->SetCachedMaxDrawDistance(8500.f);   // rien au-delà de 85 m
		C->bEnableUpdateRateOptimizations = true;
		C->SetForcedLOD(2);                    // (2026-11-28) LOD1 (1-based=2) sur la foule : divise par 3 les tris/VRAM
		for (int32 k = 0; k < Pi.Materiaux.Num(); ++k)
			if (!Pi.Materiaux[k].IsEmpty())
			{
				UMaterialInterface* Mat = FindObject<UMaterialInterface>(nullptr, *Pi.Materiaux[k]);
				if (!Mat && Prets == 0) Mat = LoadObject<UMaterialInterface>(nullptr, *Pi.Materiaux[k]);
				if (Mat) C->SetMaterial(k, Mat);
			}
		if (C != Base) C->SetLeaderPoseComponent(Base);
		if (Pi.Emplacement == TEXT("Additional_Head")) Tete = C;
	}
	// (2026-11-28) HairStrands GPU desactives par defaut sur la foule (enorme gain VRAM/FPS RTX 3070 ; -CasaFouleGrooms pour reactiver)
	const bool bGrooms = FParse::Param(FCommandLine::Get(), TEXT("CasaFouleGrooms"));
	if (Tete && bGrooms)
		for (const FCheveux& H : P.Cheveux)
		{
			if (H.Groom.Contains(TEXT("Eyelashes"))) continue;
			UGroomAsset* G = LoadObject<UGroomAsset>(nullptr, *H.Groom);
			if (!G) continue;
			UGroomComponent* GC = NewObject<UGroomComponent>(Ch);
			GC->SetupAttachment(Tete);
			GC->SetGroomAsset(G, H.Liaison.IsEmpty() ? nullptr : LoadObject<UGroomBindingAsset>(nullptr, *H.Liaison));
			GC->SetCachedMaxDrawDistance(1500.f);
			GC->PrecachePSOs();
			GC->RegisterComponent();
			Ch->AddInstanceComponent(GC);
		}
	// animation : attente et marche du jeu de ce corps
	Base->SetAnimInstanceClass(UCasaAnimPieton::StaticClass());
	if (UCasaAnimPieton* A = Cast<UCasaAnimPieton>(Base->GetAnimInstance()))
	{
		const FString D = TEXT("/Game/Crowd/Character/Anims/Loco/");
		const FString J = P.Jeu;
		const bool bHomme = J.StartsWith(TEXT("M"));
		const int32 V = int32(Decalage * 100.f) % 3;
		// Utilise FindObject en priorite sur les variantes prechargees : zero FlushAsyncLoading pendant le jeu !
		auto Charge = [&](const FString& Nom) -> UAnimSequence*
		{
			const FString Chemin = D + J + TEXT("_Set/") + Nom + TEXT(".") + Nom;
			if (UAnimSequence* Ex = FindObject<UAnimSequence>(nullptr, *Chemin)) return Ex;
			return Prets > 0 ? nullptr : Cast<UAnimSequence>(StaticLoadObject(UAnimSequence::StaticClass(), nullptr, *Chemin, nullptr, LOAD_NoWarn | LOAD_Quiet));
		};
		UAnimSequence* Att = Charge(J + (bHomme ? TEXT("_N_Idle") : TEXT("_N_Idle_Base")));
		static const TCHAR* MarchesH[3] = { TEXT("_N_Walk_F_VarB"), TEXT("_N_Walk_F_VarE"), TEXT("_N_Walk_F_VarF") };
		static const TCHAR* MarchesF[3] = { TEXT("_N_Walk_F"), TEXT("_N_Walk_F_VarA"), TEXT("_N_Walk_F_VarB") };
		UAnimSequence* Mar = Charge(J + (bHomme ? MarchesH[V] : MarchesF[V]));
		if (!Mar) Mar = Charge(J + TEXT("_N_Walk_F"));
		if (!Mar) Mar = FindObject<UAnimSequence>(nullptr, *(D + TEXT("MTN_Set/MTN_N_Walk_F.MTN_N_Walk_F")));
		if (!Att) Att = FindObject<UAnimSequence>(nullptr, *(D + TEXT("MTN_Set/MTN_N_Idle.MTN_N_Idle")));
		A->Choisir(Att, Mar, Decalage);
	}
}

void FCasaFoule::Precharger(int32 N, TArray<TObjectPtr<UObject>>& Gardes)
{
	if (!Charger()) return;
	N = FMath::Min(N, Pietons.Num());
	const double T0 = FPlatformTime::Seconds();
	const bool bGrooms = FParse::Param(FCommandLine::Get(), TEXT("CasaFouleGrooms"));
	for (int32 i = 0; i < N; ++i)
	{
		const FPersonne& P = Pietons[i];
		for (const FPiece& Pi : P.Pieces)
		{
			if (UObject* O = LoadObject<USkeletalMesh>(nullptr, *Pi.Maillage)) Gardes.Add(O);
			for (const FString& M : Pi.Materiaux) if (!M.IsEmpty()) if (UObject* O = LoadObject<UMaterialInterface>(nullptr, *M)) Gardes.Add(O);
		}
		if (bGrooms)
			for (const FCheveux& H : P.Cheveux)
			{
				if (H.Groom.Contains(TEXT("Eyelashes"))) continue;
				if (UObject* O = LoadObject<UGroomAsset>(nullptr, *H.Groom)) Gardes.Add(O);
				if (!H.Liaison.IsEmpty()) if (UObject* O = LoadObject<UGroomBindingAsset>(nullptr, *H.Liaison)) Gardes.Add(O);
			}
		// animations du jeu de ce corps
		const FString D = TEXT("/Game/Crowd/Character/Anims/Loco/") + P.Jeu + TEXT("_Set/");
		for (const TCHAR* Nom : { TEXT("_N_Idle"), TEXT("_N_Idle_Base"), TEXT("_N_Walk_F"), TEXT("_N_Walk_F_VarA"), TEXT("_N_Walk_F_VarB"), TEXT("_N_Walk_F_VarE"), TEXT("_N_Walk_F_VarF") })
		{
			const FString C = D + P.Jeu + Nom + TEXT(".") + P.Jeu + Nom;
			if (UObject* O = StaticLoadObject(UAnimSequence::StaticClass(), nullptr, *C, nullptr, LOAD_NoWarn | LOAD_Quiet)) Gardes.Add(O);
		}
	}
	if (UObject* O = StaticLoadObject(UAnimSequence::StaticClass(), nullptr, TEXT("/Game/Crowd/Character/Anims/Loco/MTN_Set/MTN_N_Walk_F.MTN_N_Walk_F"), nullptr, LOAD_NoWarn | LOAD_Quiet)) Gardes.Add(O);
	if (UObject* O = StaticLoadObject(UAnimSequence::StaticClass(), nullptr, TEXT("/Game/Crowd/Character/Anims/Loco/MTN_Set/MTN_N_Idle.MTN_N_Idle"), nullptr, LOAD_NoWarn | LOAD_Quiet)) Gardes.Add(O);
	FAssetCompilingManager::Get().FinishAllCompilation();
	Prets = N;
	UE_LOG(LogTemp, Display, TEXT("[casa] piétons préchargés : %d en %.1f s (%d objets)"), N, FPlatformTime::Seconds() - T0, Gardes.Num());
}
