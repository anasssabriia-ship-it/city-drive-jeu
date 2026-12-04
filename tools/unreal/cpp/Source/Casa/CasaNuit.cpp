#include "CasaNuit.h"
#include "CasaInstances.h"
#include "CasaLumiere.h"
#include "Components/SpotLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/PostProcessVolume.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Character.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"

namespace
{
	TMap<FString, float>* IniNuit = nullptr;
	constexpr float CASE_TETES = 5000.f;   // 50 m
}

float ACasaNuit::Reglage(const TCHAR* Cle, float Defaut)
{
	if (!IniNuit)
	{
		IniNuit = new TMap<FString, float>();
		TArray<FString> L;
		if (FFileHelper::LoadFileToStringArray(L, *(FPaths::ProjectDir() / TEXT("Donnees/nuit.ini"))))
			for (FString S : L)
			{
				S.TrimStartAndEndInline();
				FString A, B;
				if (S.IsEmpty() || S.StartsWith(TEXT("#")) || S.StartsWith(TEXT(";")) || !S.Split(TEXT("="), &A, &B)) continue;
				IniNuit->Add(A.TrimStartAndEnd(), FCString::Atof(*B.TrimStartAndEnd()));
			}
	}
	const float* V = IniNuit->Find(Cle);
	return V ? *V : Defaut;
}

bool ACasaNuit::NuitAvant() { return FParse::Param(FCommandLine::Get(), TEXT("CasaNuitAvant")); }

ACasaNuit::ACasaNuit()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Racine"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void ACasaNuit::BeginPlay()
{
	Super::BeginPlay();
	const TCHAR* Cmd = FCommandLine::Get();
	MpcNuit = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Casa/Lumiere/MPC_Casa_Nuit.MPC_Casa_Nuit"));
	const bool bAvant = NuitAvant();
	if (MpcNuit)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, MpcNuit, TEXT("Actif"), bAvant ? 0.f : 1.f);
		UKismetMaterialLibrary::SetScalarParameterValue(this, MpcNuit, TEXT("Humide"), Reglage(TEXT("CaniveauHumide"), 0.6f));
	}
	if (bAvant) { SetActorTickEnabled(false); UE_LOG(LogTemp, Display, TEXT("[nuit] -CasaNuitAvant : nuit d'avant")); return; }
	bLumieres = !FParse::Param(Cmd, TEXT("CasaNuitSansLumieres")) && Reglage(TEXT("Lumieres"), 1.f) > 0.f;
	bHalos = !FParse::Param(Cmd, TEXT("CasaNuitSansHalos")) && Reglage(TEXT("Halos"), 1.f) > 0.f;
	bFenetres = !FParse::Param(Cmd, TEXT("CasaNuitSansFenetres")) && Reglage(TEXT("Fenetres"), 1.f) > 0.f;
	bJoueur = !FParse::Param(Cmd, TEXT("CasaNuitSansJoueur")) && Reglage(TEXT("Joueur"), 1.f) > 0.f;

	const FLinearColor Sodium(Reglage(TEXT("LumR"), 1.f), Reglage(TEXT("LumG"), 0.6f), Reglage(TEXT("LumB"), 0.28f));
	if (bLumieres)
	{
		const int32 N = FMath::Clamp(int32(Reglage(TEXT("NbLumieres"), 24.f)), 0, 64);
		for (int32 i = 0; i < N; ++i)
		{
			USpotLightComponent* L = NewObject<USpotLightComponent>(this);
			L->SetupAttachment(RootComponent);
			L->SetMobility(EComponentMobility::Movable);
			L->SetCastShadows(false);
			L->SetIntensityUnits(ELightUnits::Candelas);
			L->SetIntensity(0.f);
			L->SetAttenuationRadius(Reglage(TEXT("LumPortee"), 1800.f));
			L->SetInnerConeAngle(Reglage(TEXT("LumConeInterieur"), 40.f));
			L->SetOuterConeAngle(Reglage(TEXT("LumCone"), 75.f));
			L->SetLightColor(Sodium, false);
			L->SetIndirectLightingIntensity(Reglage(TEXT("LumIndirect"), 0.f));
			L->SetVolumetricScatteringIntensity(0.f);
			L->SetSourceRadius(Reglage(TEXT("LumSource"), 25.f));
			L->bUseInverseSquaredFalloff = true;
			L->SetVisibility(false);
			L->RegisterComponent();
			L->SetWorldRotation(FRotator(-90.f, 0.f, 0.f));
			Projecteurs.Add(L);
		}
	}
	if (bHalos)
	{
		UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Casa/Lumiere/SM_Casa_HaloSphere.SM_Casa_HaloSphere"));
		UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Lumiere/M_Casa_HaloLampe.M_Casa_HaloLampe"));
		if (Sphere && M)
		{
			HaloMat = UMaterialInstanceDynamic::Create(M, this);
			HaloMat->SetVectorParameterValue(TEXT("Couleur"), FLinearColor(Reglage(TEXT("HaloR"), 1.f), Reglage(TEXT("HaloG"), 0.66f), Reglage(TEXT("HaloB"), 0.36f)));
			HaloMat->SetScalarParameterValue(TEXT("Exposant"), Reglage(TEXT("HaloExposant"), 2.5f));
			HaloMat->SetScalarParameterValue(TEXT("Croissance"), Reglage(TEXT("HaloCroissance"), 250.f) * 100.f);
		}
		else { bHalos = false; UE_LOG(LogTemp, Warning, TEXT("[nuit] halo : SM_Casa_HaloSphere / M_Casa_HaloLampe absents")); }
	}
	if (bFenetres)
	{
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Lumiere/M_Casa_FenetresNuit.M_Casa_FenetresNuit")))
			FenetresMat = UMaterialInstanceDynamic::Create(M, this);
		if (!FenetresMat) { bFenetres = false; UE_LOG(LogTemp, Warning, TEXT("[nuit] M_Casa_FenetresNuit absent")); }
		// volume à part (seulement ce matériau, aucun autre réglage) : ajouté au volume de la lumière, un cadre de texture
		// parasite apparaissait au bord de l'image
		PPV = GetWorld()->SpawnActor<APostProcessVolume>();
		if (PPV) { PPV->bUnbound = true; PPV->Priority = 50.f; PPV->BlendWeight = 1.f; PPV->bEnabled = false; }
		else bFenetres = false;
	}
	if (bJoueur)
	{
		auto Creer = [&](const TCHAR* Pre, FLinearColor Defaut) -> UPointLightComponent*
		{
			UPointLightComponent* L = NewObject<UPointLightComponent>(this);
			L->SetupAttachment(RootComponent);
			L->SetMobility(EComponentMobility::Movable);
			L->SetCastShadows(false);
			L->SetIntensityUnits(ELightUnits::Candelas);
			L->SetIntensity(0.f);
			L->SetAttenuationRadius(Reglage(*FString::Printf(TEXT("%sPortee"), Pre), 400.f));
			L->SetLightColor(FLinearColor(Reglage(*FString::Printf(TEXT("%sR"), Pre), Defaut.R), Reglage(*FString::Printf(TEXT("%sG"), Pre), Defaut.G), Reglage(*FString::Printf(TEXT("%sB"), Pre), Defaut.B)), false);
			L->SetLightingChannels(false, true, false);   // seulement le joueur (canal 1)
			L->SetIndirectLightingIntensity(0.f);
			L->SetVolumetricScatteringIntensity(0.f);
			L->SetSourceRadius(30.f);
			L->SetVisibility(false);
			L->RegisterComponent();
			return L;
		};
		Contour = Creer(TEXT("Contour"), FLinearColor(0.75f, 0.85f, 1.f));
		Appoint = Creer(TEXT("Appoint"), FLinearColor(1.f, 0.8f, 0.6f));
	}
	UE_LOG(LogTemp, Display, TEXT("[nuit] prêt : %d projecteurs, halos=%d, fenêtres=%d, joueur=%d"), Projecteurs.Num(), bHalos ? 1 : 0, bFenetres ? 1 : 0, bJoueur ? 1 : 0);
}

void ACasaNuit::LireTetes()
{
	for (TActorIterator<ACasaInstances> It(GetWorld()); It; ++It) { It->TetesLampadaires(Tetes); break; }
	if (Tetes.IsEmpty()) return;
	for (int32 i = 0; i < Tetes.Num(); ++i)
		CasesTetes.FindOrAdd(Cle(FMath::FloorToInt(Tetes[i].X / CASE_TETES), FMath::FloorToInt(Tetes[i].Y / CASE_TETES))).Add(i);
	bTetesLues = true;
	UE_LOG(LogTemp, Display, TEXT("[nuit] %d têtes de lampadaires"), Tetes.Num());
}

void ACasaNuit::Eteindre()
{
	for (USpotLightComponent* L : Projecteurs) if (L) { L->SetIntensity(0.f); L->SetVisibility(false); }
	for (auto& P : CasesHalos) if (P.Value) P.Value->DestroyComponent();
	CasesHalos.Reset();
	TeteProjecteur.Reset(); IntProjecteur.Reset(); VolProjecteur.Reset();
	DerniereIntContour = DerniereIntAppoint = -1.f; DernierA = FLinearColor(-1, -1, -1, -1); bForceHaloPleine = false;
	if (PPV) PPV->bEnabled = false;
	if (Contour) Contour->SetVisibility(false);
	if (Appoint) Appoint->SetVisibility(false);
	bNuitAppliquee = false;
}

void ACasaNuit::MajProjecteurs(const FVector& Vue)
{
	if (Projecteurs.IsEmpty()) return;
	const int32 NbL = Projecteurs.Num();
	if (TeteProjecteur.Num() != NbL) { TeteProjecteur.Init(-1, NbL); IntProjecteur.Init(-1.f, NbL); VolProjecteur.Init(-1.f, NbL); }
	const float Rayon = Reglage(TEXT("RayonLumieres"), 120.f) * 100.f;
	struct FCand { int32 I; float D; };
	TArray<FCand> C;
	const int32 N = FMath::CeilToInt(Rayon / CASE_TETES);
	const int32 X0 = FMath::FloorToInt(Vue.X / CASE_TETES), Y0 = FMath::FloorToInt(Vue.Y / CASE_TETES);
	for (int32 dx = -N; dx <= N; ++dx)
		for (int32 dy = -N; dy <= N; ++dy)
			if (const TArray<int32>* L = CasesTetes.Find(Cle(X0 + dx, Y0 + dy)))
				for (int32 i : *L)
				{
					const float D = FVector::Dist2D(Tetes[i], Vue);
					if (D < Rayon) C.Add({ i, D });
				}
	C.Sort([](const FCand& A, const FCand& B) { return A.D < B.D; });
	if (C.Num() > NbL) C.SetNum(NbL);
	const float Limite = C.Num() == NbL ? C.Last().D : Rayon;
	// (2026-12-02, lag de nuit) affectation stable : un projecteur garde sa tête tant qu'elle reste retenue ; seules les
	// têtes nouvelles vont aux projecteurs libérés. Avant : les 24 étaient déplacés / réglés à chaque passage (0,2 s).
	TMap<int32, float> Retenues; for (const FCand& Ca : C) Retenues.Add(Ca.I, Ca.D);
	TSet<int32> Prises;
	for (int32 k = 0; k < NbL; ++k)
		if (TeteProjecteur[k] >= 0 && Retenues.Contains(TeteProjecteur[k])) Prises.Add(TeteProjecteur[k]);
		else TeteProjecteur[k] = -1;
	int32 Libre = 0;
	for (const FCand& Ca : C)
	{
		if (Prises.Contains(Ca.I)) continue;
		while (Libre < NbL && TeteProjecteur[Libre] >= 0) ++Libre;
		if (Libre >= NbL) break;
		TeteProjecteur[Libre] = Ca.I;
		IntProjecteur[Libre] = -1.f;
		Projecteurs[Libre]->SetWorldLocation(Tetes[Ca.I] - FVector(0.f, 0.f, 15.f));
	}
	const float Int = Reglage(TEXT("LumIntensite"), 1800.f) * Nuit;
	const int32 NbVol = int32(Reglage(TEXT("NbVolumetriques"), 6.f));
	const float Vol = Reglage(TEXT("LumVolumetrique"), 1.5f);
	const float DVol = (NbVol > 0 && C.Num() > 0) ? C[FMath::Min(NbVol, C.Num()) - 1].D : -1.f;
	const float Pas = FMath::Max(1.f, Int * 0.05f);
	for (int32 k = 0; k < NbL; ++k)
	{
		USpotLightComponent* L = Projecteurs[k];
		const int32 T = TeteProjecteur[k];
		float Cible = 0.f, VolCible = 0.f;
		if (T >= 0)
		{
			const float D = Retenues[T];
			Cible = Int * (1.f - FMath::SmoothStep(0.7f * Limite, Limite, D));
			VolCible = D <= DVol ? Vol : 0.f;   // les NbVol plus proches diffusent dans le brouillard
		}
		// paliers de 5 % : pas de mise à jour du rendu pour un écart invisible
		Cible = FMath::RoundToFloat(Cible / Pas) * Pas;
		if (!FMath::IsNearlyEqual(Cible, IntProjecteur[k], 0.5f)) { L->SetIntensity(Cible); IntProjecteur[k] = Cible; }
		if (VolCible != VolProjecteur[k]) { L->SetVolumetricScatteringIntensity(VolCible); VolProjecteur[k] = VolCible; }
		const bool bVis = Cible > 0.5f;
		if (L->IsVisible() != bVis) L->SetVisibility(bVis);
	}
}

void ACasaNuit::MajHalos(const FVector& Vue)
{
	if (!bHalos) return;
	// (2026-12-02, lag de nuit) une instance par tête dans des cases de 200 m construites une fois (au plus 2 par passage),
	// oubliées au-delà du rayon + 300 m ; la taille grandit avec la distance dans le matériau (WPO), plus en C++.
	constexpr float CASE_H = 20000.f;
	const float Rayon = Reglage(TEXT("HaloRayon"), 450.f) * 100.f;
	const float Taille = Reglage(TEXT("HaloTaille"), 1.2f);
	const int32 N = FMath::CeilToInt(Rayon / CASE_H);
	const int32 X0 = FMath::FloorToInt(Vue.X / CASE_H), Y0 = FMath::FloorToInt(Vue.Y / CASE_H);
	for (auto It = CasesHalos.CreateIterator(); It; ++It)
	{
		const int32 X = int32(It->Key >> 32), Y = int32(uint32(It->Key));
		if (FVector2D::Distance(FVector2D((X + 0.5f) * CASE_H, (Y + 0.5f) * CASE_H), FVector2D(Vue)) > Rayon + CASE_H * 1.5f)
		{
			if (It->Value) It->Value->DestroyComponent();
			It.RemoveCurrent();
		}
	}
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Casa/Lumiere/SM_Casa_HaloSphere.SM_Casa_HaloSphere"));
	int32 Budget = 2;
	for (int32 dx = -N; dx <= N && Budget > 0; ++dx)
		for (int32 dy = -N; dy <= N && Budget > 0; ++dy)
		{
			const int64 K = Cle(X0 + dx, Y0 + dy);
			if (CasesHalos.Contains(K)) continue;
			if (FVector2D::Distance(FVector2D((X0 + dx + 0.5f) * CASE_H, (Y0 + dy + 0.5f) * CASE_H), FVector2D(Vue)) > Rayon + CASE_H * 0.75f) continue;
			TArray<FTransform> T;
			const float MinX = (X0 + dx) * CASE_H, MinY = (Y0 + dy) * CASE_H;
			const int32 A0 = FMath::FloorToInt(MinX / CASE_TETES), B0 = FMath::FloorToInt(MinY / CASE_TETES);
			for (int32 a = A0; a < A0 + 4; ++a)
				for (int32 b = B0; b < B0 + 4; ++b)
					if (const TArray<int32>* L = CasesTetes.Find(Cle(a, b)))
						for (int32 i : *L) T.Add(FTransform(FQuat::Identity, Tetes[i] + FVector(0.f, 0.f, 10.f), FVector(Taille)));
			UInstancedStaticMeshComponent* H = nullptr;
			if (T.Num() && Sphere && HaloMat)
			{
				H = NewObject<UInstancedStaticMeshComponent>(this);
				H->SetStaticMesh(Sphere);
				H->SetMaterial(0, HaloMat);
				H->SetMobility(EComponentMobility::Movable);
				H->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				H->SetCastShadow(false);
				H->bAffectDistanceFieldLighting = false;
				H->bAffectDynamicIndirectLighting = false;
				H->SetCullDistances(0, int32(Rayon));
				H->SetupAttachment(RootComponent);
				H->RegisterComponent();
				H->SetWorldTransform(FTransform::Identity);
				H->AddInstances(T, false, true);
			}
			CasesHalos.Add(K, H);
			--Budget;
		}
}

void ACasaNuit::MajJoueur(const FVector& Vue, const FRotator& Rot)
{
	if (!Contour || !Appoint) return;
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	ACharacter* Ch = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
	if (!Ch || Ch->IsHidden())
	{
		if (Contour->IsVisible()) Contour->SetVisibility(false);
		if (Appoint->IsVisible()) Appoint->SetVisibility(false);
		return;
	}
	if (PionCanal.Get() != Ch)
	{
		// les maillages du joueur reçoivent aussi le canal 1 (lumières de contour / d'appoint qui ne touchent que lui)
		TInlineComponentArray<UPrimitiveComponent*> Prims(Ch);
		for (UPrimitiveComponent* P : Prims) if (P) P->SetLightingChannels(true, true, false);
		TArray<AActor*> Attaches; Ch->GetAttachedActors(Attaches, true, true);
		for (AActor* A : Attaches)
		{
			TInlineComponentArray<UPrimitiveComponent*> P2(A);
			for (UPrimitiveComponent* P : P2) if (P) P->SetLightingChannels(true, true, false);
		}
		PionCanal = Ch;
	}
	FVector F = Rot.Vector(); F.Z = 0.f; F = F.GetSafeNormal();
	if (F.IsNearlyZero()) F = FVector::ForwardVector;
	const FVector D = FVector::CrossProduct(FVector::UpVector, F);
	const FVector Torse = Ch->GetActorLocation() + FVector(0.f, 0.f, 40.f);
	// contour : derrière le joueur vu de la caméra, en haut, un peu sur le côté ; appoint : côté caméra, bas et doux
	Contour->SetWorldLocation(Torse + F * Reglage(TEXT("ContourRecul"), 170.f) + FVector(0.f, 0.f, Reglage(TEXT("ContourHaut"), 110.f)) + D * 70.f);
	Appoint->SetWorldLocation(Torse - F * Reglage(TEXT("AppointRecul"), 140.f) + FVector(0.f, 0.f, 30.f) - D * 50.f);
	const float IC = Reglage(TEXT("ContourIntensite"), 60.f) * Nuit, IA = Reglage(TEXT("AppointIntensite"), 12.f) * Nuit;
	if (IC != DerniereIntContour) { Contour->SetIntensity(IC); DerniereIntContour = IC; }
	if (IA != DerniereIntAppoint) { Appoint->SetIntensity(IA); DerniereIntAppoint = IA; }
	if (!Contour->IsVisible()) Contour->SetVisibility(true);
	if (!Appoint->IsVisible()) Appoint->SetVisibility(true);
}

void ACasaNuit::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Lumiere.IsValid())
		for (TActorIterator<ACasaLumiere> It(GetWorld()); It; ++It) { Lumiere = *It; break; }
	const bool bN = Lumiere.IsValid() && Lumiere->EstNuit();
	Nuit = FMath::FInterpConstantTo(Nuit, bN ? 1.f : 0.f, Dt, 0.7f);
	if (Nuit <= 0.f) { if (bNuitAppliquee) Eteindre(); return; }
	if (!bTetesLues) LireTetes();
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC) return;
	FVector Vue; FRotator Rot; PC->GetPlayerViewPoint(Vue, Rot);
	bNuitAppliquee = true;
	if (bJoueur) MajJoueur(Vue, Rot);
	Attente -= Dt; AttenteSol -= Dt;
	const bool bFondu = Nuit < 1.f;
	if (Attente > 0.f && !bFondu) return;
	Attente = 0.2f;
	if (bTetesLues)
	{
		if (bLumieres) MajProjecteurs(Vue);
		if (bHalos) MajHalos(Vue);
		if (HaloMat && bFondu) { HaloMat->SetScalarParameterValue(TEXT("Force"), Reglage(TEXT("HaloForce"), 6.f) * Nuit); bForceHaloPleine = false; }
		else if (HaloMat && !bForceHaloPleine) { HaloMat->SetScalarParameterValue(TEXT("Force"), Reglage(TEXT("HaloForce"), 6.f)); bForceHaloPleine = true; }
	}
	if (bFenetres && FenetresMat && PPV)
	{
		if (AttenteSol <= 0.f)
		{
			// sol sous la caméra (repère des 4 m sans fenêtres allumées) : un rayon vers le bas toutes les 0,5 s
			AttenteSol = 0.5f;
			FHitResult H; FCollisionQueryParams Q(SCENE_QUERY_STAT(CasaNuitSol), false);
			if (APawn* P = PC->GetPawn()) Q.AddIgnoredActor(P);
			SolZ = GetWorld()->LineTraceSingleByChannel(H, Vue, Vue - FVector(0.f, 0.f, 8000.f), ECC_Visibility, Q) ? H.ImpactPoint.Z : Vue.Z - 170.f;
		}
		const FLinearColor ValA(Reglage(TEXT("FenetresForce"), 3.f) * Nuit, Reglage(TEXT("FenetresPart"), 0.4f), Reglage(TEXT("FenetresSeuil"), 0.07f), 0.f);
		if (ValA != DernierA || FMath::Abs(SolZ - DernierSolZ) > 20.f)
		{
		DernierA = ValA; DernierSolZ = SolZ;
		FenetresMat->SetVectorParameterValue(TEXT("A"), FLinearColor(Reglage(TEXT("FenetresForce"), 3.f) * Nuit, Reglage(TEXT("FenetresPart"), 0.4f), Reglage(TEXT("FenetresSeuil"), 0.07f), 0.f));
		FenetresMat->SetVectorParameterValue(TEXT("B"), FLinearColor(Reglage(TEXT("FenetresLargeur"), 320.f), Reglage(TEXT("FenetresEtage"), 310.f), Reglage(TEXT("FenetresDistance"), 600.f) * 100.f, 0.f));
		FenetresMat->SetScalarParameterValue(TEXT("SolZ"), SolZ);
		FenetresMat->SetScalarParameterValue(TEXT("Att"), Reglage(TEXT("FenetresAttenuation"), 450.f) * 100.f);
		}
		if (!PPV->bEnabled) { PPV->AddOrUpdateBlendable(FenetresMat, 1.f); PPV->bEnabled = true; }
	}
}
