#include "CasaSonsVoiture.h"
#include "CasaVoiture.h"
#include "CasaDegatsVoiture.h"
#include "CasaSonsCS.h"
#include "WheeledVehiclePawn.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/DecalComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "CasaLumiere.h"
#include "CasaAmbiance.h"
#include "EngineUtils.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "GameFramework/PlayerController.h"
#include "Engine/Engine.h"
#include "CasaAnimPersonnage.h"
#include "Animation/AnimSequence.h"
#include "Engine/AssetManager.h"

namespace
{
	template<int32 N>
	void Ajouter(TArray<FSoftObjectPath>& P, const TCHAR* (&L)[N])
	{
		for (const TCHAR* C : L) P.Add(FSoftObjectPath(C));
	}

	// Tous les sons utilises pendant le Tick, charges une fois en arriere-plan (plus de LoadObject par image).
	TArray<FSoftObjectPath> CheminsSons()
	{
		TArray<FSoftObjectPath> P;
		Ajouter(P, SonsCS_Retour); Ajouter(P, SonsCS_Frein); Ajouter(P, SonsCS_Vitesse);
		Ajouter(P, SonsCS_SuspLeger); Ajouter(P, SonsCS_SuspMoyen); Ajouter(P, SonsCS_SuspFort);
		Ajouter(P, SonsCS_BosseLeger); Ajouter(P, SonsCS_BosseMoyen); Ajouter(P, SonsCS_BosseFort);
		Ajouter(P, SonsCS_PorteOuvre); Ajouter(P, SonsCS_PorteFerme);
		Ajouter(P, SonsCS_DerapageFort); Ajouter(P, SonsCS_DerapageLeger); Ajouter(P, SonsCS_Glisse);
		Ajouter(P, SonsCS_FreinMainFort); Ajouter(P, SonsCS_FreinMainLeger); Ajouter(P, SonsCS_Roule);
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCS/Vehicle_HeroCar_Enter_C_Morocco.Vehicle_HeroCar_Enter_C_Morocco")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Effets/M_Skidmark_Decal.M_Skidmark_Decal")));
		P.Add(FSoftObjectPath(TEXT("/Game/Effect/Niagara/Pyro/NS_TireSmoke_Skid.NS_TireSmoke_Skid")));
		P.Add(FSoftObjectPath(TEXT("/Game/Effect/Niagara/Pyro/NS_CarHood_Smoke.NS_CarHood_Smoke")));
		P.Add(FSoftObjectPath(TEXT("/Game/Effect/Niagara/Squibs/NS_Squib_Glass.NS_Squib_Glass")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Etincelles.NS_Casa_Etincelles")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Echappement.NS_Casa_Echappement")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Flamme.NS_Casa_Flamme")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_SprayPluie.NS_Casa_SprayPluie")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Feuilles.NS_Casa_Feuilles")));
		P.Add(FSoftObjectPath(TEXT("/Game/Audio/MetaSounds/Vehicle/Impacts/sfx_Vehicle_Destruction_Crash_Veh_to-Ground_Impact_Heavy_nl_meta.sfx_Vehicle_Destruction_Crash_Veh_to-Ground_Impact_Heavy_nl_meta")));
		P.Add(FSoftObjectPath(TEXT("/Game/Audio/MetaSounds/Vehicle/Impacts/sfx_Vehicle_Destruction_Crash_Veh_to-Ground_Impact_Med_nl_meta.sfx_Vehicle_Destruction_Crash_Veh_to-Ground_Impact_Med_nl_meta")));
		// (2026-11-30, Sleeping Dogs V7) Boucles continues de roulement bitume + route mouillee (async, zero FlushAsyncLoading)
		P.Add(FSoftObjectPath(TEXT("/Game/Audio/Vehicles/Veh_Shared/wav/sfx_Veh_Shared_RoadNoiseAndWind_lp.sfx_Veh_Shared_RoadNoiseAndWind_lp")));
		P.Add(FSoftObjectPath(TEXT("/Game/Audio/Vehicles/Veh_Shared/wav/sfx_Veh_Shared_TireRoll_Wet_Smooth_lp_01.sfx_Veh_Shared_TireRoll_Wet_Smooth_lp_01")));
		// (2026-11-30, Sleeping Dogs V8 Lot P1) 4 stations radio diegetiques prechargees en async
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Audio/Radio/S_Radio_CasaFM.S_Radio_CasaFM")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Audio/Radio/S_Radio_Corniche.S_Radio_Corniche")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Audio/Radio/S_Radio_AnfaClub.S_Radio_AnfaClub")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Audio/Radio/S_Radio_MaarifJazz.S_Radio_MaarifJazz")));
		return P;
	}

	struct FCasaStationRadio { const TCHAR* Sigle; const TCHAR* Nom; const TCHAR* Piste; const TCHAR* Asset; };
	constexpr FCasaStationRadio StationsRadio[5] = {
		{ TEXT("OFF"), TEXT("RADIO COUPEE"),     TEXT("Silence habitacle"),  nullptr },
		{ TEXT("CFM"), TEXT("CASA FM 98.4"),     TEXT("Gnaoua Groove"),      TEXT("/Game/Casa/Audio/Radio/S_Radio_CasaFM.S_Radio_CasaFM") },
		{ TEXT("COR"), TEXT("CORNICHE LOUNGE"),  TEXT("Atlantic Sunset"),    TEXT("/Game/Casa/Audio/Radio/S_Radio_Corniche.S_Radio_Corniche") },
		{ TEXT("ANF"), TEXT("ANFA CLUB"),        TEXT("Casablanca Nights"),  TEXT("/Game/Casa/Audio/Radio/S_Radio_AnfaClub.S_Radio_AnfaClub") },
		{ TEXT("JAZ"), TEXT("MAARIF JAZZ"),      TEXT("Midnight Medina"),    TEXT("/Game/Casa/Audio/Radio/S_Radio_MaarifJazz.S_Radio_MaarifJazz") }
	};
}

const TCHAR* UCasaSonsVoiture::SigleRadio() const { return StationsRadio[FMath::Clamp(IndexRadio, 0, 4)].Sigle; }
const TCHAR* UCasaSonsVoiture::NomRadio() const { return StationsRadio[FMath::Clamp(IndexRadio, 0, 4)].Nom; }
const TCHAR* UCasaSonsVoiture::PisteRadio() const { return StationsRadio[FMath::Clamp(IndexRadio, 0, 4)].Piste; }

UCasaSonsVoiture::UCasaSonsVoiture() { PrimaryComponentTick.bCanEverTick = true; }

USoundBase* UCasaSonsVoiture::Son(const TCHAR* Chemin)
{
	if (TObjectPtr<USoundBase>* S = CacheSons.Find(FString(Chemin))) return *S;
	return nullptr;   // chargement async encore en cours : on attend la prochaine occurrence du son
}

void UCasaSonsVoiture::PrechargerSons()
{
	const TArray<FSoftObjectPath> P = CheminsSons();
	UAssetManager::GetStreamableManager().RequestAsyncLoad(P, FStreamableDelegate::CreateUObject(this, &UCasaSonsVoiture::SonsPrecharges));
}

void UCasaSonsVoiture::SonsPrecharges()
{
	for (const FSoftObjectPath& Chemin : CheminsSons())
		if (UObject* O = Chemin.ResolveObject())
			if (USoundBase* S = Cast<USoundBase>(O)) CacheSons.Add(Chemin.ToString(), S);
	// La boucle de crissement doit avoir un son des que le chargement est termine.
	if (Glisse) if (USoundBase* S = Son(SonsCS_Glisse[0])) Glisse->SetSound(S);
	if (Roulement) if (USoundBase* S = Son(TEXT("/Game/Audio/Vehicles/Veh_Shared/wav/sfx_Veh_Shared_RoadNoiseAndWind_lp.sfx_Veh_Shared_RoadNoiseAndWind_lp"))) Roulement->SetSound(S);
	if (RoulementPluie) if (USoundBase* S = Son(TEXT("/Game/Audio/Vehicles/Veh_Shared/wav/sfx_Veh_Shared_TireRoll_Wet_Smooth_lp_01.sfx_Veh_Shared_TireRoll_Wet_Smooth_lp_01"))) RoulementPluie->SetSound(S);
	Assis = Cast<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCS/Vehicle_HeroCar_Enter_C_Morocco.Vehicle_HeroCar_Enter_C_Morocco")).ResolveObject());
	MatSkid = Cast<UMaterialInterface>(FSoftObjectPath(TEXT("/Game/Casa/Effets/M_Skidmark_Decal.M_Skidmark_Decal")).ResolveObject());
	if (UNiagaraSystem* NS = Cast<UNiagaraSystem>(FSoftObjectPath(TEXT("/Game/Effect/Niagara/Pyro/NS_TireSmoke_Skid.NS_TireSmoke_Skid")).ResolveObject()))
		for (UNiagaraComponent* F : Fumees) if (F) F->SetAsset(NS);
	if (UNiagaraSystem* NS = Cast<UNiagaraSystem>(FSoftObjectPath(TEXT("/Game/Effect/Niagara/Pyro/NS_CarHood_Smoke.NS_CarHood_Smoke")).ResolveObject()))
		if (Capot) Capot->SetAsset(NS);
	SysEtincelles = Cast<UNiagaraSystem>(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Etincelles.NS_Casa_Etincelles")).ResolveObject());
	SysFlamme = Cast<UNiagaraSystem>(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Flamme.NS_Casa_Flamme")).ResolveObject());
	SysFeuilles = Cast<UNiagaraSystem>(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Feuilles.NS_Casa_Feuilles")).ResolveObject());
	if (UNiagaraSystem* NS = Cast<UNiagaraSystem>(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Echappement.NS_Casa_Echappement")).ResolveObject()))
		if (Echappement) Echappement->SetAsset(NS);
	if (UNiagaraSystem* NS = Cast<UNiagaraSystem>(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_SprayPluie.NS_Casa_SprayPluie")).ResolveObject()))
		for (UNiagaraComponent* Sp : SprayRoues) if (Sp) Sp->SetAsset(NS);
	UE_LOG(LogTemp, Display, TEXT("[optimisation] sons voiture : %d charges en arriere-plan (niagara etinc=%d ech=%d flam=%d spray=%d feuil=%d)"),
		CacheSons.Num(), SysEtincelles != nullptr, Echappement && Echappement->GetAsset() != nullptr, SysFlamme != nullptr, SprayRoues.Num() > 0 && SprayRoues[0]->GetAsset() != nullptr, SysFeuilles != nullptr);
}

void UCasaSonsVoiture::Jouer(const TCHAR* const* Liste, int32 N, float Volume, float Hauteur)
{
	if (N <= 0) return;
	if (USoundBase* S = Son(Liste[FMath::RandRange(0, N - 1)]))
		UGameplayStatics::SpawnSoundAttached(S, GetOwner()->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, Volume, Hauteur);
}

void UCasaSonsVoiture::Portiere(const AActor* Voiture, bool bOuvre)
{
	if (!Voiture) return;
	const TCHAR* const* L = bOuvre ? SonsCS_PorteOuvre : SonsCS_PorteFerme;
	const int32 N = bOuvre ? UE_ARRAY_COUNT(SonsCS_PorteOuvre) : UE_ARRAY_COUNT(SonsCS_PorteFerme);
	if (USoundBase* S = Son(L[FMath::RandRange(0, N - 1)])) UGameplayStatics::PlaySoundAtLocation(Voiture, S, Voiture->GetActorLocation(), 0.9f);
}

void UCasaSonsVoiture::DeclencherRam(float Direction)
{
	AWheeledVehiclePawn* V = Cast<AWheeledVehiclePawn>(GetOwner());
	if (!V) return;
	Jouer(SonsCS_DerapageFort, UE_ARRAY_COUNT(SonsCS_DerapageFort), 0.85f, FMath::FRandRange(0.95f, 1.12f));
	Jouer(SonsCS_SuspMoyen, UE_ARRAY_COUNT(SonsCS_SuspMoyen), 0.70f, 1.05f);
	DuckingRadio = FMath::Max(DuckingRadio, 0.75f);
	if (SysFlamme && V->GetMesh())
		UNiagaraFunctionLibrary::SpawnSystemAttached(SysFlamme, V->GetMesh(), NAME_None, PosEchappement, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, true);
	(void)Direction;
}

void UCasaSonsVoiture::BeginPlay()
{
	Super::BeginPlay();
	PrechargerSons();
	AWheeledVehiclePawn* V = Cast<AWheeledVehiclePawn>(GetOwner());
	if (!V) return;
	USkeletalMeshComponent* Caisse = V->GetMesh();
	// (2026-11-13) roues arrière et feux de la fiche de la voiture (S600 par défaut)
	const ACasaVoiture* CV = Cast<ACasaVoiture>(V);
	const FCasaFicheVoiture Fi = CV ? CV->Fiche : FCasaFicheVoiture();
	const FVector RouesArriere[2] = { Fi.RouesPos[2] - FVector(0, 0, 8.f), Fi.RouesPos[3] - FVector(0, 0, 8.f) };
	const FVector FeuxArriere[2] = { Fi.FeuxArriere[0], Fi.FeuxArriere[1] };
	Glisse = NewObject<UAudioComponent>(V);
	Glisse->SetupAttachment(Caisse); Glisse->bAutoActivate = false; Glisse->RegisterComponent();
	Glisse->SetSound(Son(SonsCS_Glisse[0]));
	Roulement = NewObject<UAudioComponent>(V);
	Roulement->SetupAttachment(Caisse); Roulement->bAutoActivate = false; Roulement->RegisterComponent();
	RoulementPluie = NewObject<UAudioComponent>(V);
	RoulementPluie->SetupAttachment(Caisse); RoulementPluie->bAutoActivate = false; RoulementPluie->RegisterComponent();
	RadioComp = NewObject<UAudioComponent>(V);
	RadioComp->SetupAttachment(Caisse); RadioComp->bAutoActivate = false;
	RadioComp->bOverrideAttenuation = true;
	RadioComp->AttenuationOverrides.bAttenuate = true;
	RadioComp->AttenuationOverrides.bSpatialize = true;
	RadioComp->AttenuationOverrides.AttenuationShapeExtents = FVector(220.f);
	RadioComp->AttenuationOverrides.FalloffDistance = 1800.f;
	RadioComp->SetLowPassFilterEnabled(true);
	RadioComp->SetLowPassFilterFrequency(20000.f);
	RadioComp->RegisterComponent();
	// (2026-11-28) Composants Niagara crees sans LoadObject synchrone : assets attaches dans SonsPrecharges() (zero FlushAsyncLoading)
	for (const FVector& P : RouesArriere)
	{
		UNiagaraComponent* F = NewObject<UNiagaraComponent>(V);
		F->SetupAttachment(Caisse); F->SetRelativeLocation(P); F->bAutoActivate = false; F->RegisterComponent();
		Fumees.Add(F);
		UNiagaraComponent* Sp = NewObject<UNiagaraComponent>(V);
		Sp->SetupAttachment(Caisse); Sp->SetRelativeLocation(P + FVector(-22.f, 0.f, -10.f)); Sp->bAutoActivate = false; Sp->RegisterComponent();
		SprayRoues.Add(Sp);
	}
	Capot = NewObject<UNiagaraComponent>(V);
	Capot->SetupAttachment(Caisse); Capot->SetRelativeLocation(FVector((Fi.RouesPos[0].X+Fi.RouesPos[1].X)*.5f+10.f,0.f,Fi.SolCm()+Fi.Toit*55.f)); Capot->bAutoActivate = false; Capot->RegisterComponent();
	// (2026-11-29) Pot d'echappement (coupe automatiquement sur les vehicules electriques)
	PosEchappement = FVector(Fi.FeuxArriere[0].X - 8.f, Fi.FeuxArriere[0].Y * 0.72f, Fi.SolCm() + 26.f);
	if (Fi.Son != TEXT("electrique"))
	{
		Echappement = NewObject<UNiagaraComponent>(V);
		Echappement->SetupAttachment(Caisse); Echappement->SetRelativeLocation(PosEchappement); Echappement->bAutoActivate = false; Echappement->RegisterComponent();
	}
	for (int32 i = 0; i < 2; ++i)
	{
		UPointLightComponent* S = NewObject<UPointLightComponent>(V);
		S->SetupAttachment(Caisse); S->SetRelativeLocation(FeuxArriere[i] + FVector(-3.f, 0, 0)); S->SetLightColor(FLinearColor(1.f, 0.02f, 0.01f));
		S->SetIntensityUnits(ELightUnits::Candelas); S->SetIntensity(0.f); S->SetAttenuationRadius(45.f); S->SetSourceRadius(4.f); S->SetCastShadows(false);
		S->RegisterComponent(); Stops.Add(S);
		UPointLightComponent* R = NewObject<UPointLightComponent>(V);
		R->SetupAttachment(Caisse); R->SetRelativeLocation(FeuxArriere[i] + FVector(-8.f, i == 0 ? 18.f : -18.f, -6.f)); R->SetLightColor(FLinearColor(1.f, 0.97f, 0.9f));
		R->SetIntensityUnits(ELightUnits::Candelas); R->SetIntensity(0.f); R->SetAttenuationRadius(120.f); R->SetSourceRadius(4.f); R->SetCastShadows(false);
		R->RegisterComponent(); Recul.Add(R);
		// (2026-11-28) Phares avant (auto la nuit + bascule manuelle touche X)
		USpotLightComponent* Ph = NewObject<USpotLightComponent>(V);
		Ph->SetupAttachment(Caisse);
		const float AvantX = (Fi.Cx + Fi.L * 0.94f) * 100.f;
		const float CoteY = (i == 0 ? -1.f : 1.f) * (Fi.W * 68.f);
		Ph->SetRelativeLocation(FVector(AvantX, CoteY, Fi.SolCm() + 72.f));
		Ph->SetRelativeRotation(FRotator(-6.f, 0.f, 0.f));
		Ph->SetLightColor(FLinearColor(1.f, 0.96f, 0.88f));
		Ph->SetIntensityUnits(ELightUnits::Lumens);
		Ph->SetIntensity(0.f);
		Ph->SetAttenuationRadius(4800.f);
		Ph->SetInnerConeAngle(16.f);
		Ph->SetOuterConeAngle(38.f);
		Ph->SetCastShadows(false);
		Ph->RegisterComponent();
		Phares.Add(Ph);
	}
	Caisse->SetNotifyRigidBodyCollision(true);
	Caisse->OnComponentHit.AddDynamic(this, &UCasaSonsVoiture::Choc);
}

void UCasaSonsVoiture::Choc(UPrimitiveComponent*, AActor* Autre, UPrimitiveComponent* AutreComp, FVector Impulsion, const FHitResult& Hit)
{
	const float Force = Impulsion.Size() / 1000.f;   // N s / 1000
	const FVector Pt = Hit.bBlockingHit && !Hit.ImpactPoint.IsZero() ? FVector(Hit.ImpactPoint) : GetOwner()->GetActorLocation();
	// (2026-11-30, Sleeping Dogs V10 Lot P3) Gerbe de feuilles GPU lors d'un choc contre arbre / palmier / haie
	if (Force >= 4.f && TempsFeuilles >= 0.4f && SysFeuilles && GetWorld())
	{
		FString NomObj;
		if (Autre) NomObj += Autre->GetName();
		if (AutreComp) NomObj += TEXT(" ") + AutreComp->GetName();
		if (NomObj.Contains(TEXT("Arbre")) || NomObj.Contains(TEXT("Palmier")) || NomObj.Contains(TEXT("Tree"))
			|| NomObj.Contains(TEXT("Foliage")) || NomObj.Contains(TEXT("Haie")) || NomObj.Contains(TEXT("Plante")) || NomObj.Contains(TEXT("Buisson")))
		{
			TempsFeuilles = 0.f;
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), SysFeuilles, Pt + FVector(0.f, 0.f, 160.f), FRotator::ZeroRotator, FVector(FMath::Clamp(Force / 14.f, 0.85f, 1.5f)), true, true);
		}
	}
	// (2026-11-29) Etincelles GPU Niagara au point exact de choc/frottement
	if (Force >= 6.f && TempsEtincelles >= 0.12f && SysEtincelles && GetWorld())
	{
		TempsEtincelles = 0.f;
		const FVector Norm = Hit.bBlockingHit && !Hit.ImpactNormal.IsNearlyZero() ? FVector(Hit.ImpactNormal) : FVector::UpVector;
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), SysEtincelles, Pt + Norm * 4.f, Norm.Rotation(), FVector(FMath::Clamp(Force / 18.f, 0.75f, 1.8f)), true, true);
	}
	if (Force < 8.f || TempsBosse < 0.4f) return;
	TempsBosse = 0.f;
	DuckingRadio = FMath::Max(DuckingRadio, 1.3f);
	if (Force > 25.f)
	{
		Jouer(SonsCS_SuspFort, UE_ARRAY_COUNT(SonsCS_SuspFort), 1.f);
		if (USoundBase* Crash = Son(TEXT("/Game/Audio/MetaSounds/Vehicle/Impacts/sfx_Vehicle_Destruction_Crash_Veh_to-Ground_Impact_Heavy_nl_meta.sfx_Vehicle_Destruction_Crash_Veh_to-Ground_Impact_Heavy_nl_meta")))
			UGameplayStatics::SpawnSoundAttached(Crash, GetOwner()->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, 0.85f);
	}
	else
	{
		Jouer(SonsCS_SuspMoyen, UE_ARRAY_COUNT(SonsCS_SuspMoyen), 0.8f);
		if (Force > 14.f)
			if (USoundBase* Crash = Son(TEXT("/Game/Audio/MetaSounds/Vehicle/Impacts/sfx_Vehicle_Destruction_Crash_Veh_to-Ground_Impact_Med_nl_meta.sfx_Vehicle_Destruction_Crash_Veh_to-Ground_Impact_Med_nl_meta")))
				UGameplayStatics::SpawnSoundAttached(Crash, GetOwner()->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, 0.65f);
	}
}

void UCasaSonsVoiture::PoserSkidmarks(AWheeledVehiclePawn* V, float Intensite)
{
	if (!MatSkid || !V || !GetWorld()) return;
	const ACasaVoiture* CV = Cast<ACasaVoiture>(V);
	const FCasaFicheVoiture Fi = CV ? CV->Fiche : FCasaFicheVoiture();
	for (int32 r = 0; r < 2; ++r)
	{
		const FVector Local = Fi.RouesPos[2 + r] - FVector(0.f, 0.f, Fi.RayonsRoues[2 + r] - 4.f);
		const FVector Monde = V->GetMesh()->GetComponentTransform().TransformPosition(Local);
		if (bSkidInit[r])
		{
			const float Dist = FVector::Dist2D(Monde, DernierSkid[r]);
			if (Dist < 32.f) continue;
			if (Dist < 220.f)
			{
				const FVector Milieu = (Monde + DernierSkid[r]) * 0.5f;
				const FVector Dir = (Monde - DernierSkid[r]).GetSafeNormal2D();
				const FRotator Rot(-90.f, Dir.Rotation().Yaw, 0.f);
				if (UDecalComponent* D = UGameplayStatics::SpawnDecalAtLocation(GetWorld(), MatSkid, FVector(16.f, 15.f, Dist * 0.62f), Milieu, Rot, 22.f))
				{
					D->SetFadeScreenSize(0.002f);
					Skids.Add(D);
					while (Skids.Num() > 110)
					{
						if (UDecalComponent* Old = Skids[0].Get()) Old->DestroyComponent();
						Skids.RemoveAt(0);
					}
				}
			}
		}
		DernierSkid[r] = Monde;
		bSkidInit[r] = true;
	}
}

void UCasaSonsVoiture::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(Dt, TickType, ThisTickFunction);
	AWheeledVehiclePawn* V = Cast<AWheeledVehiclePawn>(GetOwner());
	UChaosWheeledVehicleMovementComponent* M = V ? Cast<UChaosWheeledVehicleMovementComponent>(V->GetVehicleMovementComponent()) : nullptr;
	if (!M || Dt <= 0.f) return;
    if(const ACasaVoiture* CV=Cast<ACasaVoiture>(V))
        if(CV->Degats() && CV->Degats()->Sante()<.45f && Capot && !Capot->IsActive())Capot->Activate(true);
	TempsBosse += Dt;
	TempsEtincelles += Dt;
	TempsFeuilles += Dt;
	if (Echappement && Echappement->GetAsset())
	{
		const bool bActif = V->GetController() != nullptr && !(Cast<ACasaVoiture>(V) && Cast<ACasaVoiture>(V)->Degats() && Cast<ACasaVoiture>(V)->Degats()->EstHorsService());
		if (bActif && !Echappement->IsActive()) Echappement->Activate(false);
		else if (!bActif && Echappement->IsActive()) Echappement->Deactivate();
	}
	const FVector Vit = V->GetVelocity() / 100.f;
	const float Avant = FVector::DotProduct(Vit, V->GetActorForwardVector()), Cote = FVector::DotProduct(Vit, V->GetActorRightVector());
	const float Vitesse = FMath::Abs(Avant);
	bool bSol = false;
	for (int32 i = 0; i < M->GetNumWheels(); ++i) bSol |= M->GetWheelState(i).bInContact;
	const float Gaz = M->GetThrottleInput(), Frein = M->GetBrakeInput(), FreinMain = M->GetHandbrakeInput();
	// glisse (dérapage) : départ + boucle, fumée des pneus ; patinage sur place (gaz à fond, presque arrêté) aussi
	const float Glissement = FMath::Abs(Cote);
	const bool bPatine = Gaz > 0.9f && Vitesse < 4.f && FreinMain < 0.5f && M->GetCurrentGear() == 1 && bSol && M->GetEngineRotationSpeed() > 4000.f;
	const bool bGlisse = bSol && ((Glissement > 2.5f && Vitesse > 4.f) || bPatine);
	if (bGlisse && !bGlissait)
	{
		if (Glissement > 5.f) Jouer(SonsCS_DerapageFort, UE_ARRAY_COUNT(SonsCS_DerapageFort), 0.9f); else Jouer(SonsCS_DerapageLeger, UE_ARRAY_COUNT(SonsCS_DerapageLeger), 0.7f);
		for (UNiagaraComponent* F : Fumees) F->Activate(true);
	}
	if (!bGlisse && bGlissait) for (UNiagaraComponent* F : Fumees) F->Deactivate();
	bGlissait = bGlisse;
	if (bGlisse || (FreinMain > 0.5f && Vitesse > 3.f && bSol))
		PoserSkidmarks(V, FMath::Clamp(Glissement / 6.f, 0.4f, 1.f));
	else
		bSkidInit[0] = bSkidInit[1] = false;
	// (2026-11-29) Gerbes d'eau Niagara derriere les roues quand il pleut (R) et vitesse > 22 km/h
	if (!AmbianceRef.IsValid())
		for (TActorIterator<ACasaAmbiance> It(GetWorld()); It; ++It) { AmbianceRef = *It; break; }
	const bool bSpray = AmbianceRef.IsValid() && AmbianceRef->EstPluieActive() && bSol && Vitesse > 6.f;
	for (UNiagaraComponent* Sp : SprayRoues)
		if (Sp && Sp->GetAsset())
		{
			if (bSpray && !Sp->IsActive()) Sp->Activate(false);
			else if (!bSpray && Sp->IsActive()) Sp->Deactivate();
		}
	if (Glisse)
	{
		// + frein à main (vidéo « Vehicle Sound System ») : la boucle de crissement tant qu'on le tient en roulant,
		// hauteur selon la vitesse (Map Range 3..25 m/s -> 0,85..1,2)
		const bool bFreinMain = FreinMain > 0.5f && Vitesse > 3.f && bSol;
		const float Vol = FMath::Max(bGlisse ? FMath::Clamp((Glissement - 2.f) / 6.f, 0.25f, 1.f) : 0.f,
			bFreinMain ? FMath::GetMappedRangeValueClamped(FVector2D(3.f, 20.f), FVector2D(.35f, .9f), Vitesse) : 0.f);
		if (Vol > 0.f && !Glisse->IsPlaying()) Glisse->Play();
		Glisse->SetVolumeMultiplier(Vol);
		Glisse->SetPitchMultiplier(FMath::GetMappedRangeValueClamped(FVector2D(3.f, 25.f), FVector2D(.85f, 1.2f), Vitesse));
		if (Vol <= 0.f && Glisse->IsPlaying()) Glisse->FadeOut(0.25f, 0.f);
	}
	// (2026-11-30, Sleeping Dogs V7) Roulement bitume + chuintement pneus sous la pluie
	const bool bConduit = V->GetController() != nullptr;
	const bool bPluie = AmbianceRef.IsValid() && AmbianceRef->EstPluieActive();
	if (Roulement && Roulement->Sound)
	{
		const float VolR = (bConduit && bSol && Vitesse > 2.f)
			? FMath::GetMappedRangeValueClamped(FVector2D(2.f, 42.f), FVector2D(0.04f, 0.36f), Vitesse) : 0.f;
		if (VolR > 0.005f)
		{
			if (!Roulement->IsPlaying()) Roulement->Play();
			Roulement->SetVolumeMultiplier(VolR);
			Roulement->SetPitchMultiplier(FMath::GetMappedRangeValueClamped(FVector2D(2.f, 45.f), FVector2D(0.82f, 1.24f), Vitesse));
		}
		else if (Roulement->IsPlaying()) Roulement->FadeOut(0.25f, 0.f);
	}
	if (RoulementPluie && RoulementPluie->Sound)
	{
		const float VolW = (bConduit && bSol && bPluie && Vitesse > 2.5f)
			? FMath::GetMappedRangeValueClamped(FVector2D(2.5f, 34.f), FVector2D(0.08f, 0.50f), Vitesse) : 0.f;
		if (VolW > 0.005f)
		{
			if (!RoulementPluie->IsPlaying()) RoulementPluie->Play();
			RoulementPluie->SetVolumeMultiplier(VolW);
			RoulementPluie->SetPitchMultiplier(FMath::GetMappedRangeValueClamped(FVector2D(2.5f, 36.f), FVector2D(0.85f, 1.22f), Vitesse));
		}
		else if (RoulementPluie->IsPlaying()) RoulementPluie->FadeOut(0.30f, 0.f);
	}
	// frein à main, pédale de frein, passage de vitesse, retour de flamme au lâcher d'accélérateur (rare)
	if (FreinMain > 0.5f && FreinMainAvant <= 0.5f && Vitesse > 4.f)
		Vitesse > 12.f ? Jouer(SonsCS_FreinMainFort, UE_ARRAY_COUNT(SonsCS_FreinMainFort), 0.9f) : Jouer(SonsCS_FreinMainLeger, UE_ARRAY_COUNT(SonsCS_FreinMainLeger), 0.7f);
	if (Frein > 0.4f && FreinAvant <= 0.4f && Vitesse > 1.f) Jouer(SonsCS_Frein, UE_ARRAY_COUNT(SonsCS_Frein), 0.4f);
	const int32 Rapport = M->GetCurrentGear();
	const ACasaVoiture* CV=Cast<ACasaVoiture>(V);
    const bool bElectrique=CV && CV->Fiche.Son==TEXT("electrique");
    if(Rapport>0)
    {
        if(!bElectrique && RapportAvant>0 && Rapport!=RapportAvant) Jouer(SonsCS_Vitesse,UE_ARRAY_COUNT(SonsCS_Vitesse),Rapport>RapportAvant?.45f:.3f);
        RapportAvant=Rapport;
    }
    else if(Rapport<0)RapportAvant=Rapport;
	if (CV && CV->Fiche.Son==TEXT("sport") && GazAvant > 0.75f && Gaz < 0.1f && Vitesse > 12.f && FMath::FRand() < 0.45f)
	{
		Jouer(SonsCS_Retour, UE_ARRAY_COUNT(SonsCS_Retour), 0.65f);
		if (SysFlamme && V->GetMesh())
			UNiagaraFunctionLibrary::SpawnSystemAttached(SysFlamme, V->GetMesh(), NAME_None, PosEchappement, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, true);
	}
	// bosses : à-coup vertical de la caisse
	const float Vz = Vit.Z, Saut = Vz - VzAvant;
	if (Saut > 1.2f && TempsBosse > 0.25f && Vitesse > 3.f)
	{
		TempsBosse = 0.f;
		if (Saut > 4.f) { Jouer(SonsCS_BosseFort, UE_ARRAY_COUNT(SonsCS_BosseFort), 0.9f); Jouer(SonsCS_SuspFort, UE_ARRAY_COUNT(SonsCS_SuspFort), 0.7f); }
		else if (Saut > 2.5f) { Jouer(SonsCS_BosseMoyen, UE_ARRAY_COUNT(SonsCS_BosseMoyen), 0.7f); Jouer(SonsCS_SuspMoyen, UE_ARRAY_COUNT(SonsCS_SuspMoyen), 0.5f); }
		else { Jouer(SonsCS_BosseLeger, UE_ARRAY_COUNT(SonsCS_BosseLeger), 0.5f); Jouer(SonsCS_SuspLeger, UE_ARRAY_COUNT(SonsCS_SuspLeger), 0.4f); }
	}
	// feux stop, recul et phares avant (auto la nuit + touche X)
	const bool bStop = Frein > 0.1f || FreinMain > 0.5f;
	const bool bRecule = Avant < -0.3f && Rapport < 0;
	for (UPointLightComponent* L : Stops) L->SetIntensity(bStop ? 18.f : 2.f);
	for (UPointLightComponent* L : Recul) L->SetIntensity(bRecule ? 30.f : 0.f);
	bool bNuit = false;
	for (TActorIterator<ACasaLumiere> It(GetWorld()); It; ++It) { bNuit = It->EstNuit(); break; }
	if (APlayerController* PC = Cast<APlayerController>(V->GetController()))
	{
		const bool bX = PC->IsInputKeyDown(EKeys::X);
		if (bX && !bTouchePhares) { bPharesManuel = true; bPharesForce = !bPharesActifs; }
		bTouchePhares = bX;
		const bool bV = PC->IsInputKeyDown(EKeys::V);
		if (bV && !bToucheCompteur) bCompteur = !bCompteur;
		bToucheCompteur = bV;
		// (2026-11-30, Sleeping Dogs V8 Lot P1) Touche B / DPad Droite : changer de station radio
		const bool bB = PC->IsInputKeyDown(EKeys::B) || PC->IsInputKeyDown(EKeys::Gamepad_DPad_Right);
		if (bB && !bToucheRadio)
		{
			IndexRadio = (IndexRadio + 1) % 5;
			AffichageRadio = 4.5f;
			if (RadioComp)
			{
				RadioComp->Stop();
				if (IndexRadio > 0 && StationsRadio[IndexRadio].Asset)
				{
					if (USoundBase* SR = Son(StationsRadio[IndexRadio].Asset))
					{
						RadioComp->SetSound(SR);
						RadioComp->Play(FMath::FRandRange(0.f, 8.f));
					}
				}
			}
			UE_LOG(LogTemp, Display, TEXT("[radio] station=%d (%s - %s)"), IndexRadio, NomRadio(), PisteRadio());
		}
		bToucheRadio = bB;
		if (PC->IsInputKeyDown(EKeys::H) || PC->IsInputKeyDown(EKeys::Gamepad_LeftShoulder))
			DuckingRadio = FMath::Max(DuckingRadio, 0.35f);
	}
	if (bConduit && !bConduitAvant && IndexRadio > 0) AffichageRadio = 3.5f;
	bConduitAvant = bConduit;
	if (AffichageRadio > 0.f) AffichageRadio = FMath::Max(0.f, AffichageRadio - Dt);
	if (DuckingRadio > 0.f) DuckingRadio = FMath::Max(0.f, DuckingRadio - Dt);
	if (RadioComp)
	{
		if (IndexRadio > 0 && RadioComp->Sound)
		{
			if (!RadioComp->IsPlaying()) RadioComp->Play();
			// En habitacle : stereo claire ; a l'exterieur (descendu) : spatialisee 3D + LPF etouffee
			RadioComp->bAllowSpatialization = !bConduit;
			const float BaseVol = bConduit ? 0.34f : 0.22f;
			const float VolDuck = DuckingRadio > 0.f ? BaseVol * 0.38f : BaseVol;
			RadioComp->SetVolumeMultiplier(VolDuck);
			RadioComp->SetLowPassFilterFrequency(bConduit ? 20000.f : 1850.f);
		}
		else if (RadioComp->IsPlaying()) RadioComp->Stop();
	}
	const bool bDemandePhares = (V->GetController() != nullptr) && (bPharesManuel ? bPharesForce : bNuit);
	int32 PharesIntacts = 0;
	for (int32 i = 0; i < Phares.Num(); ++i)
	{
		const bool bCasse = CV && CV->Degats() && CV->Degats()->PhareCasse(i);
		const bool bAllume = bDemandePhares && !bCasse;
		if (bAllume) ++PharesIntacts;
		Phares[i]->SetIntensity(bAllume ? 26000.f : 0.f);
	}
	bPharesActifs = PharesIntacts > 0;
	TempsJournal += Dt;
	if (USkeletalMeshComponent* C = V->FindComponentByTag<USkeletalMeshComponent>(TEXT("casa_conducteur")))
		if (C->IsVisible())
			if (UCasaAnimPersonnage* A = Cast<UCasaAnimPersonnage>(C->GetAnimInstance()))
				if (!A->PoseEntree.Sequence && Assis)
				{
					A->PoseEntree.Sequence = Assis; A->PoseEntree.bBoucle = false; A->PoseEntree.bActif = false;
					A->PoseEntree.TempsSequence = (float)Assis->GetPlayLength();
				}
	// (2026-11-28) Compteur desormais rendu proprement par ACasaProjectionHUD (Canvas) au lieu de AddOnScreenDebugMessage
	FreinMainAvant = FreinMain; FreinAvant = Frein; GazAvant = Gaz; VzAvant = Vz;
}
