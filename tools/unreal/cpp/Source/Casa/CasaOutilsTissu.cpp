#include "CasaOutilsTissu.h"
#include "Engine/SkeletalMesh.h"
#include "PhysicsEngine/PhysicsAsset.h"
#if WITH_EDITOR
#include "ClothingAssetFactory.h"
#include "ClothingAsset.h"
#include "SkeletalMeshClothingSystemUtilities.h"
#include "ChaosCloth/ChaosClothConfig.h"
#include "Rendering/SkeletalMeshModel.h"
#endif

FString UCasaOutilsTissu::CreerTissu(USkeletalMesh* Maillage, int32 Section, UPhysicsAsset* Physique, float MaxBas, float MaxManche, float MaxCorps, float HauteurBas)
{
#if WITH_EDITOR
	if (!Maillage) return TEXT("pas de maillage");
	// anciens tissus retirés
	for (int32 s = 0; s < Maillage->GetImportedModel()->LODModels[0].Sections.Num(); ++s)
		if (Maillage->GetImportedModel()->LODModels[0].Sections[s].HasClothingData())
			FSkeletalMeshClothingSystemUtilities::RemoveClothingFromSection(Maillage, 0, s, nullptr);
	TArray<TObjectPtr<UClothingAssetBase>> Anciens = Maillage->GetMeshClothingAssets();
	for (UClothingAssetBase* A : Anciens) Maillage->GetMeshClothingAssets().Remove(A);

	FSkeletalMeshClothBuildParams P;
	P.AssetName = TEXT("Tissu_tshirt"); P.LodIndex = 0; P.SourceSection = Section; P.bRemoveFromMesh = false;
	P.PhysicsAsset = Physique;
	UClothingAssetFactory* Fabrique = GetMutableDefault<UClothingAssetFactory>();
	UClothingAssetCommon* Tissu = Cast<UClothingAssetCommon>(Fabrique->CreateFromSkeletalMesh(Maillage, P));
	if (!Tissu) return TEXT("CreateFromSkeletalMesh a échoué");
	Maillage->AddClothingAsset(Tissu);
	if (Physique) Tissu->PhysicsAsset = Physique;

	FClothLODDataCommon& Lod = Tissu->LodData[0];
	const TArray<FVector3f>& V = Lod.PhysicalMeshData.Vertices;
	const int32 N = V.Num();
	float ZMin = 1e9f, ZMax = -1e9f; FVector2f Centre(0, 0);
	for (const FVector3f& X : V) { ZMin = FMath::Min(ZMin, X.Z); ZMax = FMath::Max(ZMax, X.Z); Centre += FVector2f(X.X, X.Y); }
	Centre /= FMath::Max(1, N);
	float RMax = 0.f;
	for (const FVector3f& X : V) RMax = FMath::Max(RMax, (FVector2f(X.X, X.Y) - Centre).Size());
	FPointWeightMap& Poids = Lod.PointWeightMaps.AddDefaulted_GetRef();
	Poids.Initialize(N);
	Poids.Name = TEXT("MaxDistance"); Poids.CurrentTarget = (uint8)EWeightMapTargetCommon::MaxDistance; Poids.bEnabled = true;
	int32 Libres = 0;
	for (int32 i = 0; i < N; ++i)
	{
		const FVector3f& X = V[i];
		const float Bas = FMath::Clamp(1.f - (X.Z - ZMin) / HauteurBas, 0.f, 1.f);
		const float R = (FVector2f(X.X, X.Y) - Centre).Size();
		const bool bHautDuCorps = X.Z > ZMin + .45f * (ZMax - ZMin);
		const float Manche = bHautDuCorps ? FMath::Clamp((R - (RMax - 8.f)) / 8.f, 0.f, 1.f) : 0.f;
		const float Haut = FMath::Clamp((ZMax - X.Z - 14.f) / 10.f, 0.f, 1.f);   // 14 cm du haut (épaules, col) collés, fondu sur 10 cm
		float D = FMath::Max3(MaxCorps, MaxBas * Bas * Bas, MaxManche * Manche) * Haut;
		Poids[i] = D; if (D > 1.f) ++Libres;
	}
	// les cartes créées par la fabrique (valeurs par défaut) sont retirées : seule la nôtre compte
	for (int32 k = Lod.PointWeightMaps.Num() - 2; k >= 0; --k)
		if (Lod.PointWeightMaps[k].CurrentTarget == (uint8)EWeightMapTargetCommon::MaxDistance) Lod.PointWeightMaps.RemoveAt(k);
	Tissu->ApplyParameterMasks(true);
	{
		FPointWeightMap& M = Lod.PhysicalMeshData.FindOrAddWeightMap(EWeightMapTargetCommon::MaxDistance);
		M.Values = Poids.Values;
	}
	float VMin = 1e9f, VMax = -1e9f; int32 Fixes = 0;
	for (float X : Lod.PhysicalMeshData.GetWeightMap(EWeightMapTargetCommon::MaxDistance).Values) { VMin = FMath::Min(VMin, X); VMax = FMath::Max(VMax, X); Fixes += X <= 0.01f; }
	if (UChaosClothConfig* C = Tissu->GetClothConfig<UChaosClothConfig>())
	{
		C->MassMode = EClothMassMode::Density; C->Density = 0.20f;      // coton léger
		C->EdgeStiffnessWeighted = { .8f, .8f };
		C->BendingStiffnessWeighted = { .08f, .08f };                   // tombe et ondule
		C->AreaStiffnessWeighted = { .8f, .8f };
		C->DampingCoefficient = 0.03f;
		C->CollisionThickness = 1.5f; C->FrictionCoefficient = 0.4f;
		C->bUsePointBasedWindModel = false;
		C->Drag = { .08f, .08f }; C->Lift = { .06f, .06f };             // vent (WindDirectionalSource du jeu)
		C->LinearVelocityScale = FVector(.6f, .6f, .6f); C->AngularVelocityScale = .6f;
		C->bEnableLinearVelocityClamping = true;                        // pas d'arrachement en voiture / téléport
		C->AnimDriveStiffness = { .25f, .25f };                         // rappel doux vers la forme animée
		C->AnimDriveDamping = { .2f, .2f };
	}
	Tissu->CalculateReferenceBoneIndex();
	FString Erreur;
	const bool bOk = FSkeletalMeshClothingSystemUtilities::AssignClothingToSection(Maillage, Tissu, 0, Section, 0, &Erreur);
	Maillage->PostEditChange(); Maillage->MarkPackageDirty();
	return FString::Printf(TEXT("tissu %s : %d points, %d libres (> 1 cm), %d fixes, distance max %.2f..%.2f cm, hauteur %.0f cm, rayon %.0f cm, attaché=%d %s"),
		*Tissu->GetName(), N, Libres, Fixes, VMin, VMax, ZMax - ZMin, RMax, bOk, *Erreur);
#else
	return TEXT("éditeur seulement");
#endif
}
