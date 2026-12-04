#include "CasaNiagaraBuilder.h"

#if WITH_EDITOR
#include "NiagaraSystem.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraSpriteRendererProperties.h"
#include "NiagaraMeshRendererProperties.h"
#include "Stateless/NiagaraStatelessEmitter.h"
#include "Stateless/NiagaraStatelessSpawnInfo.h"
#include "Stateless/NiagaraStatelessModule.h"
#include "Stateless/Modules/NiagaraStatelessModule_InitializeParticle.h"
#include "Stateless/Modules/NiagaraStatelessModule_ShapeLocation.h"
#include "Stateless/Modules/NiagaraStatelessModule_AddVelocity.h"
#include "Stateless/Modules/NiagaraStatelessModule_GravityForce.h"
#include "Stateless/Modules/NiagaraStatelessModule_Drag.h"
#include "Stateless/Modules/NiagaraStatelessModule_CurlNoiseForce.h"
#include "Stateless/Modules/NiagaraStatelessModule_ScaleColor.h"
#include "Stateless/Modules/NiagaraStatelessModule_ScaleSpriteSize.h"
#include "Stateless/Modules/NiagaraStatelessModule_MeshRotationRate.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "UObject/SavePackage.h"
#include "Misc/PackageName.h"

namespace
{
	void SetModuleEnabled(UNiagaraStatelessModule* Mod, bool bEnabled)
	{
		if (!Mod) return;
		if (FBoolProperty* Prop = FindFProperty<FBoolProperty>(Mod->GetClass(), TEXT("bModuleEnabled")))
			Prop->SetPropertyValue_InContainer(Mod, bEnabled);
	}

	template<typename TMod>
	TMod* EnsureModule(UNiagaraStatelessEmitter* Em, bool bEnable = true)
	{
		if (!Em) return nullptr;
		if (TMod* Ex = const_cast<TMod*>(Em->GetModule<TMod>()))
		{
			SetModuleEnabled(Ex, bEnable);
			return Ex;
		}
		// Ajouter dans le tableau Modules si absent du template
		if (FArrayProperty* ArrProp = FindFProperty<FArrayProperty>(UNiagaraStatelessEmitter::StaticClass(), TEXT("Modules")))
		{
			TMod* NewMod = NewObject<TMod>(Em, NAME_None, RF_Transactional);
			SetModuleEnabled(NewMod, bEnable);
			TArray<TObjectPtr<UNiagaraStatelessModule>>* Arr = ArrProp->ContainerPtrToValuePtr<TArray<TObjectPtr<UNiagaraStatelessModule>>>(Em);
			if (Arr) Arr->Add(NewMod);
			return NewMod;
		}
		return nullptr;
	}

	void SetRangeVec2(FNiagaraDistributionRangeVector2& D, const FVector2f& MinV, const FVector2f& MaxV)
	{
		D.Mode = ENiagaraDistributionMode::NonUniformRange;
		D.Min = MinV;
		D.Max = MaxV;
		D.ChannelConstantsAndRanges = { MinV.X, MinV.Y, MaxV.X, MaxV.Y };
	}

	void SetRangeVec3(FNiagaraDistributionRangeVector3& D, const FVector3f& MinV, const FVector3f& MaxV)
	{
		D.Mode = ENiagaraDistributionMode::NonUniformRange;
		D.Min = MinV;
		D.Max = MaxV;
		D.ChannelConstantsAndRanges = { MinV.X, MinV.Y, MinV.Z, MaxV.X, MaxV.Y, MaxV.Z };
	}

	void SetAlphaFadeCurve(FNiagaraDistributionColor& D, float A0, float A1, float A2, float T1 = 0.25f)
	{
		D.Mode = ENiagaraDistributionMode::ColorGradient;
		D.ChannelCurves.SetNum(4);
		for (int32 c = 0; c < 3; ++c)
		{
			D.ChannelCurves[c].Reset();
			D.ChannelCurves[c].AddKey(0.f, 1.f);
			D.ChannelCurves[c].AddKey(1.f, 1.f);
		}
		D.ChannelCurves[3].Reset();
		D.ChannelCurves[3].AddKey(0.f, A0);
		D.ChannelCurves[3].AddKey(T1, A1);
		D.ChannelCurves[3].AddKey(1.f, A2);
		D.UpdateValuesFromDistribution();
	}

	void SetScaleSizeCurve(FNiagaraDistributionVector2& D, float S0, float S1)
	{
		D.Mode = ENiagaraDistributionMode::UniformCurve;
		D.ChannelCurves.SetNum(1);
		D.ChannelCurves[0].Reset();
		D.ChannelCurves[0].AddKey(0.f, S0);
		D.ChannelCurves[0].AddKey(1.f, S1);
		D.UpdateValuesFromDistribution();
	}

	UNiagaraSystem* DupTemplate(const TCHAR* TemplatePath, const TCHAR* DestName)
	{
		const FString PkgPath = FString::Printf(TEXT("/Game/Casa/Effets/%s"), DestName);
		UNiagaraSystem* Src = LoadObject<UNiagaraSystem>(nullptr, TemplatePath);
		if (!Src)
		{
			UE_LOG(LogTemp, Error, TEXT("[niagara-builder] Template introuvable : %s"), TemplatePath);
			return nullptr;
		}
		UPackage* Pkg = CreatePackage(*PkgPath);
		Pkg->FullyLoad();
		if (UObject* Old = StaticFindObject(nullptr, Pkg, DestName))
		{
			Old->ClearFlags(RF_Public | RF_Standalone);
			Old->Rename(nullptr, GetTransientPackage(), REN_DontCreateRedirectors | REN_ForceNoResetLoaders);
		}
		UNiagaraSystem* Sys = Cast<UNiagaraSystem>(StaticDuplicateObject(Src, Pkg, DestName));
		if (Sys)
		{
			Sys->SetFlags(RF_Public | RF_Standalone);
			FAssetRegistryModule::AssetCreated(Sys);
		}
		return Sys;
	}

	bool SaveSystem(UNiagaraSystem* Sys)
	{
		if (!Sys) return false;
		Sys->Modify();
		Sys->PostEditChange();
		Sys->RequestCompile(true);
		Sys->WaitForCompilationComplete(false, false);
		UPackage* Pkg = Sys->GetOutermost();
		Pkg->MarkPackageDirty();
		const FString FilePath = FPackageName::LongPackageNameToFilename(Pkg->GetName(), FPackageName::GetAssetPackageExtension());
		FSavePackageArgs Args;
		Args.TopLevelFlags = RF_Public | RF_Standalone;
		Args.SaveFlags = SAVE_NoError;
		const bool bOk = UPackage::SavePackage(Pkg, Sys, *FilePath, Args);
		UE_LOG(LogTemp, Display, TEXT("[niagara-builder] Sauvegarde %s -> %s"), *Sys->GetPathName(), bOk ? TEXT("OK") : TEXT("FAIL"));
		return bOk;
	}

	UNiagaraStatelessEmitter* GetFirstStateless(UNiagaraSystem* Sys)
	{
		if (!Sys || Sys->GetEmitterHandles().Num() == 0) return nullptr;
		return Sys->GetEmitterHandles()[0].GetStatelessEmitter();
	}

	void SetFixedBoundsBoth(UNiagaraSystem* Sys, UNiagaraStatelessEmitter* Em, const FBox& Box)
	{
		if (Sys)
		{
			Sys->bFixedBounds = true;
			Sys->SetFixedBounds(Box);
		}
		if (Em)
			if (FStructProperty* Prop = FindFProperty<FStructProperty>(UNiagaraStatelessEmitter::StaticClass(), TEXT("FixedBounds")))
				*Prop->ContainerPtrToValuePtr<FBox>(Em) = Box;
	}

	void SetSpriteRenderer(UNiagaraStatelessEmitter* Em, const TCHAR* MatPath, ENiagaraSpriteAlignment Align)
	{
		if (!Em) return;
		UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, MatPath);
		for (UNiagaraRendererProperties* R : Em->GetRenderers())
			if (UNiagaraSpriteRendererProperties* SR = Cast<UNiagaraSpriteRendererProperties>(R))
			{
				if (Mat) SR->Material = Mat;
				SR->Alignment = Align;
				SR->FacingMode = ENiagaraSpriteFacingMode::FaceCamera;
			}
	}
}
#endif

bool UCasaNiagaraBuilder::CreerEffetsNiagara()
{
#if WITH_EDITOR
	const TCHAR* TplBurst = TEXT("/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight.DirectionalBurstLightweight");
	const TCHAR* TplFountain = TEXT("/Niagara/DefaultAssets/Templates/Systems/FountainLightweight.FountainLightweight");
	bool bToutOk = true;

	// 1. NS_Casa_Etincelles : gerbe d'etincelles metalliques HDR au choc
	if (UNiagaraSystem* Sys = DupTemplate(TplBurst, TEXT("NS_Casa_Etincelles")))
	{
		if (UNiagaraStatelessEmitter* Em = GetFirstStateless(Sys))
		{
			if (FNiagaraStatelessSpawnInfo* Sp = Em->GetSpawnInfoByIndex(0))
			{
				Sp->Type = ENiagaraStatelessSpawnInfoType::Burst;
				Sp->Amount.Mode = ENiagaraDistributionMode::UniformRange;
				Sp->Amount.Min = 22; Sp->Amount.Max = 38;
			}
			if (auto* Init = EnsureModule<UNiagaraStatelessModule_InitializeParticle>(Em))
			{
				Init->LifetimeDistribution.InitRange(0.24f, 0.56f);
				SetRangeVec2(Init->SpriteSizeDistribution, FVector2f(2.6f, 16.f), FVector2f(4.2f, 28.f));
				Init->ColorDistribution.InitConstant(FLinearColor(1.0f, 0.65f, 0.16f, 1.0f));
			}
			if (auto* Vel = EnsureModule<UNiagaraStatelessModule_AddVelocity>(Em))
			{
				Vel->VelocityType = ENSM_VelocityType::InCone;
				Vel->ConeRotationType = ENSM_ConeRotationType::Direction;
				Vel->ConeDirection.InitConstant(FVector3f(1.f, 0.f, 0.25f));
				Vel->ConeAngle = 72.f;
				Vel->ConeVelocityDistribution.InitRange(260.f, 720.f);
				Vel->CoordinateSpace = ENiagaraCoordinateSpace::Local;
			}
			if (auto* Grav = EnsureModule<UNiagaraStatelessModule_GravityForce>(Em))
				Grav->GravityDistribution.InitConstant(FVector3f(0.f, 0.f, -1400.f));
			if (auto* Drag = EnsureModule<UNiagaraStatelessModule_Drag>(Em))
				Drag->DragDistribution.InitConstant(1.2f);
			if (auto* SC = EnsureModule<UNiagaraStatelessModule_ScaleColor>(Em))
				SetAlphaFadeCurve(SC->ScaleDistribution, 1.f, 0.9f, 0.f, 0.45f);
			SetSpriteRenderer(Em, TEXT("/Game/Casa/Effets/M_Casa_Etincelle.M_Casa_Etincelle"), ENiagaraSpriteAlignment::VelocityAligned);
			SetFixedBoundsBoth(Sys, Em, FBox(FVector(-400.f), FVector(400.f)));
		}
		bToutOk &= SaveSystem(Sys);
	}

	// 2. NS_Casa_Flamme : retour de flamme sec au pot sur les sportives
	if (UNiagaraSystem* Sys = DupTemplate(TplBurst, TEXT("NS_Casa_Flamme")))
	{
		if (UNiagaraStatelessEmitter* Em = GetFirstStateless(Sys))
		{
			if (FNiagaraStatelessSpawnInfo* Sp = Em->GetSpawnInfoByIndex(0))
			{
				Sp->Type = ENiagaraStatelessSpawnInfoType::Burst;
				Sp->Amount.Mode = ENiagaraDistributionMode::UniformRange;
				Sp->Amount.Min = 10; Sp->Amount.Max = 16;
			}
			if (auto* Init = EnsureModule<UNiagaraStatelessModule_InitializeParticle>(Em))
			{
				Init->LifetimeDistribution.InitRange(0.08f, 0.16f);
				SetRangeVec2(Init->SpriteSizeDistribution, FVector2f(10.f, 18.f), FVector2f(16.f, 30.f));
				Init->ColorDistribution.InitConstant(FLinearColor(1.0f, 0.50f, 0.10f, 1.0f));
			}
			if (auto* Vel = EnsureModule<UNiagaraStatelessModule_AddVelocity>(Em))
			{
				Vel->VelocityType = ENSM_VelocityType::InCone;
				Vel->ConeRotationType = ENSM_ConeRotationType::Direction;
				Vel->ConeDirection.InitConstant(FVector3f(-1.f, 0.f, 0.05f));
				Vel->ConeAngle = 18.f;
				Vel->ConeVelocityDistribution.InitRange(320.f, 620.f);
				Vel->CoordinateSpace = ENiagaraCoordinateSpace::Local;
			}
			if (auto* Grav = EnsureModule<UNiagaraStatelessModule_GravityForce>(Em))
				Grav->GravityDistribution.InitConstant(FVector3f(0.f, 0.f, 30.f));
			if (auto* SC = EnsureModule<UNiagaraStatelessModule_ScaleColor>(Em))
				SetAlphaFadeCurve(SC->ScaleDistribution, 1.f, 0.85f, 0.f, 0.35f);
			SetSpriteRenderer(Em, TEXT("/Game/Casa/Effets/M_Casa_Flamme.M_Casa_Flamme"), ENiagaraSpriteAlignment::VelocityAligned);
			SetFixedBoundsBoth(Sys, Em, FBox(FVector(-250.f), FVector(250.f)));
		}
		bToutOk &= SaveSystem(Sys);
	}

	// 3. NS_Casa_Echappement : filet de fumee douce au pot (coupe sur electriques)
	if (UNiagaraSystem* Sys = DupTemplate(TplFountain, TEXT("NS_Casa_Echappement")))
	{
		if (UNiagaraStatelessEmitter* Em = GetFirstStateless(Sys))
		{
			if (FNiagaraStatelessSpawnInfo* Sp = Em->GetSpawnInfoByIndex(0))
			{
				Sp->Type = ENiagaraStatelessSpawnInfoType::Rate;
				Sp->Rate.InitConstant(11.f);
			}
			if (auto* Init = EnsureModule<UNiagaraStatelessModule_InitializeParticle>(Em))
			{
				Init->LifetimeDistribution.InitRange(0.55f, 1.05f);
				SetRangeVec2(Init->SpriteSizeDistribution, FVector2f(13.f, 13.f), FVector2f(21.f, 21.f));
				Init->SpriteRotationDistribution.InitRange(0.f, 360.f);
				Init->ColorDistribution.InitConstant(FLinearColor(0.68f, 0.72f, 0.78f, 0.30f));
			}
			if (auto* Vel = EnsureModule<UNiagaraStatelessModule_AddVelocity>(Em))
			{
				Vel->VelocityType = ENSM_VelocityType::InCone;
				Vel->ConeRotationType = ENSM_ConeRotationType::Direction;
				Vel->ConeDirection.InitConstant(FVector3f(-1.f, 0.f, 0.14f));
				Vel->ConeAngle = 22.f;
				Vel->ConeVelocityDistribution.InitRange(65.f, 145.f);
				Vel->CoordinateSpace = ENiagaraCoordinateSpace::Local;
			}
			if (auto* Grav = EnsureModule<UNiagaraStatelessModule_GravityForce>(Em))
				Grav->GravityDistribution.InitConstant(FVector3f(0.f, 0.f, 52.f));
			if (auto* Drag = EnsureModule<UNiagaraStatelessModule_Drag>(Em))
				Drag->DragDistribution.InitConstant(2.3f);
			if (auto* Noise = EnsureModule<UNiagaraStatelessModule_CurlNoiseForce>(Em))
			{
				Noise->NoiseStrength = 28.f; Noise->NoiseFrequency = 14.f;
			}
			if (auto* SS = EnsureModule<UNiagaraStatelessModule_ScaleSpriteSize>(Em))
				SetScaleSizeCurve(SS->ScaleDistribution, 1.0f, 2.4f);
			if (auto* SC = EnsureModule<UNiagaraStatelessModule_ScaleColor>(Em))
				SetAlphaFadeCurve(SC->ScaleDistribution, 0.f, 1.f, 0.f, 0.22f);
			SetSpriteRenderer(Em, TEXT("/Game/Casa/Effets/M_Casa_Echappement.M_Casa_Echappement"), ENiagaraSpriteAlignment::Unaligned);
			SetFixedBoundsBoth(Sys, Em, FBox(FVector(-350.f), FVector(350.f)));
		}
		bToutOk &= SaveSystem(Sys);
	}

	// 4. NS_Casa_AmbianceRue : fines poussieres dorees dans la brise atlantique
	if (UNiagaraSystem* Sys = DupTemplate(TplFountain, TEXT("NS_Casa_AmbianceRue")))
	{
		Sys->SetWarmupTime(2.0f);
		if (UNiagaraStatelessEmitter* Em = GetFirstStateless(Sys))
		{
			if (FNiagaraStatelessSpawnInfo* Sp = Em->GetSpawnInfoByIndex(0))
			{
				Sp->Type = ENiagaraStatelessSpawnInfoType::Rate;
				Sp->Rate.InitConstant(28.f);
			}
			if (auto* Shape = EnsureModule<UNiagaraStatelessModule_ShapeLocation>(Em))
			{
				Shape->ShapePrimitive = ENSM_ShapePrimitive::Box;
				Shape->BoxSize.InitConstant(FVector3f(4200.f, 4200.f, 850.f));
			}
			if (auto* Init = EnsureModule<UNiagaraStatelessModule_InitializeParticle>(Em))
			{
				Init->LifetimeDistribution.InitRange(3.5f, 6.0f);
				SetRangeVec2(Init->SpriteSizeDistribution, FVector2f(3.2f, 3.2f), FVector2f(7.0f, 7.0f));
				Init->ColorDistribution.InitConstant(FLinearColor(1.0f, 0.91f, 0.72f, 0.40f));
			}
			if (auto* Vel = EnsureModule<UNiagaraStatelessModule_AddVelocity>(Em))
			{
				Vel->VelocityType = ENSM_VelocityType::Linear;
				SetRangeVec3(Vel->LinearVelocityDistribution, FVector3f(95.f, 35.f, -4.f), FVector3f(185.f, 75.f, 18.f));
				Vel->CoordinateSpace = ENiagaraCoordinateSpace::World;
			}
			if (auto* Grav = EnsureModule<UNiagaraStatelessModule_GravityForce>(Em))
				Grav->GravityDistribution.InitConstant(FVector3f(0.f, 0.f, -5.f));
			if (auto* Noise = EnsureModule<UNiagaraStatelessModule_CurlNoiseForce>(Em))
			{
				Noise->NoiseStrength = 55.f; Noise->NoiseFrequency = 18.f;
			}
			if (auto* SC = EnsureModule<UNiagaraStatelessModule_ScaleColor>(Em))
				SetAlphaFadeCurve(SC->ScaleDistribution, 0.f, 1.f, 0.f, 0.25f);
			SetSpriteRenderer(Em, TEXT("/Game/Casa/Effets/M_Casa_Poussiere.M_Casa_Poussiere"), ENiagaraSpriteAlignment::Unaligned);
			SetFixedBoundsBoth(Sys, Em, FBox(FVector(-4200.f, -4200.f, -1200.f), FVector(4200.f, 4200.f, 2000.f)));
		}
		bToutOk &= SaveSystem(Sys);
	}

	// 5. NS_Casa_Papiers : quelques feuilles/papiers City Sample portes par le vent
	if (UNiagaraSystem* Sys = DupTemplate(TplFountain, TEXT("NS_Casa_Papiers")))
	{
		Sys->SetWarmupTime(2.0f);
		if (UNiagaraStatelessEmitter* Em = GetFirstStateless(Sys))
		{
			if (FNiagaraStatelessSpawnInfo* Sp = Em->GetSpawnInfoByIndex(0))
			{
				Sp->Type = ENiagaraStatelessSpawnInfoType::Rate;
				Sp->Rate.InitConstant(1.4f);
			}
			if (auto* Shape = EnsureModule<UNiagaraStatelessModule_ShapeLocation>(Em))
			{
				Shape->ShapePrimitive = ENSM_ShapePrimitive::Box;
				Shape->BoxSize.InitConstant(FVector3f(3000.f, 3000.f, 260.f));
			}
			if (auto* Init = EnsureModule<UNiagaraStatelessModule_InitializeParticle>(Em))
			{
				Init->LifetimeDistribution.InitRange(4.5f, 7.5f);
				SetRangeVec3(Init->MeshScaleDistribution, FVector3f(0.75f), FVector3f(1.25f));
				Init->ColorDistribution.InitConstant(FLinearColor::White);
			}
			if (auto* Vel = EnsureModule<UNiagaraStatelessModule_AddVelocity>(Em))
			{
				Vel->VelocityType = ENSM_VelocityType::Linear;
				SetRangeVec3(Vel->LinearVelocityDistribution, FVector3f(130.f, 40.f, 15.f), FVector3f(250.f, 95.f, 55.f));
				Vel->CoordinateSpace = ENiagaraCoordinateSpace::World;
			}
			if (auto* Grav = EnsureModule<UNiagaraStatelessModule_GravityForce>(Em))
				Grav->GravityDistribution.InitConstant(FVector3f(0.f, 0.f, -26.f));
			if (auto* Noise = EnsureModule<UNiagaraStatelessModule_CurlNoiseForce>(Em))
			{
				Noise->NoiseStrength = 95.f; Noise->NoiseFrequency = 25.f;
			}
			if (auto* Rot = EnsureModule<UNiagaraStatelessModule_MeshRotationRate>(Em))
				SetRangeVec3(Rot->RotationRateDistribution, FVector3f(-180.f), FVector3f(180.f));
			// Remplacer le SpriteRenderer par un MeshRenderer utilisant PaperDebris de City Sample
			if (UStaticMesh* PaperSM = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Effect/Models/Debris/Paper/PaperDebris.PaperDebris")))
			{
				TArray<UNiagaraRendererProperties*> Anciens = Em->GetRenderers();
				for (UNiagaraRendererProperties* R : Anciens) Em->RemoveRenderer(R, FGuid());
				UNiagaraMeshRendererProperties* MR = NewObject<UNiagaraMeshRendererProperties>(Em, NAME_None, RF_Transactional);
				FNiagaraMeshRendererMeshProperties MP;
				MP.Mesh = PaperSM;
				MR->Meshes.Add(MP);
				Em->AddRenderer(MR, FGuid());
			}
			SetFixedBoundsBoth(Sys, Em, FBox(FVector(-3800.f, -3800.f, -1000.f), FVector(3800.f, 3800.f, 1800.f)));
		}
		bToutOk &= SaveSystem(Sys);
	}

	// 6. NS_Casa_Pluie : pluie GPU legere (desactivee par defaut, touche R)
	if (UNiagaraSystem* Sys = DupTemplate(TplFountain, TEXT("NS_Casa_Pluie")))
	{
		Sys->SetWarmupTime(1.0f);
		if (UNiagaraStatelessEmitter* Em = GetFirstStateless(Sys))
		{
			if (FNiagaraStatelessSpawnInfo* Sp = Em->GetSpawnInfoByIndex(0))
			{
				Sp->Type = ENiagaraStatelessSpawnInfoType::Rate;
				Sp->Rate.InitConstant(440.f);
			}
			if (auto* Shape = EnsureModule<UNiagaraStatelessModule_ShapeLocation>(Em))
			{
				Shape->ShapePrimitive = ENSM_ShapePrimitive::Box;
				Shape->BoxSize.InitConstant(FVector3f(3400.f, 3400.f, 250.f));
				Shape->TransformOffset.InitConstant(FVector3f(0.f, 0.f, 1350.f));
			}
			if (auto* Init = EnsureModule<UNiagaraStatelessModule_InitializeParticle>(Em))
			{
				Init->LifetimeDistribution.InitRange(0.90f, 1.25f);
				SetRangeVec2(Init->SpriteSizeDistribution, FVector2f(2.0f, 46.f), FVector2f(2.8f, 66.f));
				Init->ColorDistribution.InitConstant(FLinearColor(0.82f, 0.89f, 0.98f, 0.55f));
			}
			if (auto* Vel = EnsureModule<UNiagaraStatelessModule_AddVelocity>(Em))
			{
				Vel->VelocityType = ENSM_VelocityType::Linear;
				SetRangeVec3(Vel->LinearVelocityDistribution, FVector3f(140.f, 45.f, -1600.f), FVector3f(230.f, 95.f, -1900.f));
				Vel->CoordinateSpace = ENiagaraCoordinateSpace::World;
			}
			if (auto* Grav = EnsureModule<UNiagaraStatelessModule_GravityForce>(Em))
				Grav->GravityDistribution.InitConstant(FVector3f(0.f, 0.f, -400.f));
			if (auto* SC = EnsureModule<UNiagaraStatelessModule_ScaleColor>(Em))
				SetAlphaFadeCurve(SC->ScaleDistribution, 0.f, 1.f, 0.25f, 0.12f);
			SetSpriteRenderer(Em, TEXT("/Game/Casa/Effets/M_Casa_Pluie.M_Casa_Pluie"), ENiagaraSpriteAlignment::VelocityAligned);
			SetFixedBoundsBoth(Sys, Em, FBox(FVector(-3500.f, -3500.f, -1800.f), FVector(3500.f, 3500.f, 2400.f)));
		}
		bToutOk &= SaveSystem(Sys);
	}

	// 7. NS_Casa_SprayPluie : gerbe / brume d'eau derriere les roues sous la pluie (> 22 km/h)
	if (UNiagaraSystem* Sys = DupTemplate(TplFountain, TEXT("NS_Casa_SprayPluie")))
	{
		if (UNiagaraStatelessEmitter* Em = GetFirstStateless(Sys))
		{
			if (FNiagaraStatelessSpawnInfo* Sp = Em->GetSpawnInfoByIndex(0))
			{
				Sp->Type = ENiagaraStatelessSpawnInfoType::Rate;
				Sp->Rate.InitConstant(24.f);
			}
			if (auto* Init = EnsureModule<UNiagaraStatelessModule_InitializeParticle>(Em))
			{
				Init->LifetimeDistribution.InitRange(0.28f, 0.58f);
				SetRangeVec2(Init->SpriteSizeDistribution, FVector2f(16.f, 16.f), FVector2f(28.f, 28.f));
				Init->SpriteRotationDistribution.InitRange(0.f, 360.f);
				Init->ColorDistribution.InitConstant(FLinearColor(0.76f, 0.82f, 0.88f, 0.34f));
			}
			if (auto* Vel = EnsureModule<UNiagaraStatelessModule_AddVelocity>(Em))
			{
				Vel->VelocityType = ENSM_VelocityType::InCone;
				Vel->ConeRotationType = ENSM_ConeRotationType::Direction;
				Vel->ConeDirection.InitConstant(FVector3f(-1.f, 0.f, 0.32f));
				Vel->ConeAngle = 28.f;
				Vel->ConeVelocityDistribution.InitRange(140.f, 320.f);
				Vel->CoordinateSpace = ENiagaraCoordinateSpace::Local;
			}
			if (auto* Grav = EnsureModule<UNiagaraStatelessModule_GravityForce>(Em))
				Grav->GravityDistribution.InitConstant(FVector3f(0.f, 0.f, -320.f));
			if (auto* Drag = EnsureModule<UNiagaraStatelessModule_Drag>(Em))
				Drag->DragDistribution.InitConstant(2.6f);
			if (auto* SS = EnsureModule<UNiagaraStatelessModule_ScaleSpriteSize>(Em))
				SetScaleSizeCurve(SS->ScaleDistribution, 0.9f, 2.5f);
			if (auto* SC = EnsureModule<UNiagaraStatelessModule_ScaleColor>(Em))
				SetAlphaFadeCurve(SC->ScaleDistribution, 0.f, 1.f, 0.f, 0.18f);
			SetSpriteRenderer(Em, TEXT("/Game/Casa/Effets/M_Casa_SprayPluie.M_Casa_SprayPluie"), ENiagaraSpriteAlignment::Unaligned);
			SetFixedBoundsBoth(Sys, Em, FBox(FVector(-400.f), FVector(400.f)));
		}
		bToutOk &= SaveSystem(Sys);
	}

	// 8. NS_Casa_Feuilles : gerbe de feuilles vert olive lors d'un choc voiture contre arbre/palmier (Sleeping Dogs V10 Lot P3)
	if (UNiagaraSystem* Sys = DupTemplate(TplBurst, TEXT("NS_Casa_Feuilles")))
	{
		if (UNiagaraStatelessEmitter* Em = GetFirstStateless(Sys))
		{
			if (FNiagaraStatelessSpawnInfo* Sp = Em->GetSpawnInfoByIndex(0))
			{
				Sp->Type = ENiagaraStatelessSpawnInfoType::Burst;
				Sp->Amount.Mode = ENiagaraDistributionMode::UniformRange;
				Sp->Amount.Min = 24; Sp->Amount.Max = 36;
			}
			if (auto* Shape = EnsureModule<UNiagaraStatelessModule_ShapeLocation>(Em))
			{
				Shape->ShapePrimitive = ENSM_ShapePrimitive::Box;
				Shape->BoxSize.InitConstant(FVector3f(180.f, 180.f, 140.f));
			}
			if (auto* Init = EnsureModule<UNiagaraStatelessModule_InitializeParticle>(Em))
			{
				Init->LifetimeDistribution.InitRange(1.6f, 2.5f);
				SetRangeVec2(Init->SpriteSizeDistribution, FVector2f(8.f, 16.f), FVector2f(13.f, 24.f));
				Init->SpriteRotationDistribution.InitRange(0.f, 360.f);
				Init->ColorDistribution.InitConstant(FLinearColor(0.24f, 0.44f, 0.14f, 0.95f));
			}
			if (auto* Vel = EnsureModule<UNiagaraStatelessModule_AddVelocity>(Em))
			{
				Vel->VelocityType = ENSM_VelocityType::InCone;
				Vel->ConeRotationType = ENSM_ConeRotationType::Direction;
				Vel->ConeDirection.InitConstant(FVector3f(0.f, 0.f, 1.f));
				Vel->ConeAngle = 82.f;
				Vel->ConeVelocityDistribution.InitRange(130.f, 340.f);
				Vel->CoordinateSpace = ENiagaraCoordinateSpace::World;
			}
			if (auto* Grav = EnsureModule<UNiagaraStatelessModule_GravityForce>(Em))
				Grav->GravityDistribution.InitConstant(FVector3f(0.f, 0.f, -190.f));
			if (auto* Drag = EnsureModule<UNiagaraStatelessModule_Drag>(Em))
				Drag->DragDistribution.InitConstant(1.6f);
			if (auto* Noise = EnsureModule<UNiagaraStatelessModule_CurlNoiseForce>(Em))
			{
				Noise->NoiseStrength = 120.f; Noise->NoiseFrequency = 14.f;
			}
			if (auto* SC = EnsureModule<UNiagaraStatelessModule_ScaleColor>(Em))
				SetAlphaFadeCurve(SC->ScaleDistribution, 0.f, 1.f, 0.f, 0.12f);
			SetSpriteRenderer(Em, TEXT("/Game/Casa/Effets/M_Casa_SprayPluie.M_Casa_SprayPluie"), ENiagaraSpriteAlignment::Unaligned);
			SetFixedBoundsBoth(Sys, Em, FBox(FVector(-650.f), FVector(650.f)));
		}
		bToutOk &= SaveSystem(Sys);
	}

	UE_LOG(LogTemp, Display, TEXT("[niagara-builder] Generation 8 systemes Niagara Casa : %s"), bToutOk ? TEXT("TOUT OK") : TEXT("ERREURS"));
	return bToutOk;
#else
	return false;
#endif
}
