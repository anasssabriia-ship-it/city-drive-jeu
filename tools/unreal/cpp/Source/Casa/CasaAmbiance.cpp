#include "CasaAmbiance.h"
#include "CasaCirculation.h"
#include "CasaInterfaces.h"
#include "Components/AudioComponent.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "Materials/MaterialParameterCollection.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Engine/AssetManager.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Camera/PlayerCameraManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	const FCasaSonAmbient Passages[] = {
		{ TEXT("/Game/Audio/MetaSounds/Ambient/sfx_amb_Swt_CityMixedCarBy_meta.sfx_amb_Swt_CityMixedCarBy_meta"), 5.f, 0.8f },
		{ TEXT("/Game/Audio/MetaSounds/Ambient/sfx_amb_Swt_CitySmallWhooshCarBy_meta.sfx_amb_Swt_CitySmallWhooshCarBy_meta"), 4.f, 0.7f },
		{ TEXT("/Game/Audio/MetaSounds/Ambient/sfx_amb_Swt_CityBusBy_meta.sfx_amb_Swt_CityBusBy_meta"), 1.5f, 0.8f },
		{ TEXT("/Game/Audio/MetaSounds/Ambient/sfx_Amb_VEH_CityMotorcycle_meta.sfx_Amb_VEH_CityMotorcycle_meta"), 2.f, 0.7f },   // mobylettes
		{ TEXT("/Game/Audio/MetaSounds/Ambient/sfx_Amb_VEH_CityGarbageTruck_meta.sfx_Amb_VEH_CityGarbageTruck_meta"), 0.5f, 0.7f },
		{ TEXT("/Game/Audio/SoundWaves/Ambient/Horns/VEH_SEDAN_Horn_A_001.VEH_SEDAN_Horn_A_001"), 1.2f, 0.45f },              // klaxons
		{ TEXT("/Game/Audio/SoundWaves/Ambient/Horns/VEH_SEDAN_Horn_B_002.VEH_SEDAN_Horn_B_002"), 1.2f, 0.45f },
		{ TEXT("/Game/Audio/SoundWaves/Ambient/VariousCity/amb_sirens_distant_01.amb_sirens_distant_01"), 0.3f, 0.35f } };
	const FCasaSonAmbient Voix[] = {
		{ TEXT("/Game/Audio/MetaSounds/Character/NPC/sfx_amb_vox_Crowd_Adult_Talk_Crowd_meta.sfx_amb_vox_Crowd_Adult_Talk_Crowd_meta"), 1.f, 0.5f },
		{ TEXT("/Game/Audio/MetaSounds/Character/NPC/sfx_amb_vox_Crowd_Adult_Med_Crowd_meta.sfx_amb_vox_Crowd_Adult_Med_Crowd_meta"), 1.f, 0.45f } };
	template<int32 N> const FCasaSonAmbient& Tirer(const FCasaSonAmbient (&L)[N])
	{
		float Total = 0.f; for (const FCasaSonAmbient& S : L) Total += S.Poids;
		float R = FMath::FRand() * Total;
		for (const FCasaSonAmbient& S : L) { if ((R -= S.Poids) <= 0.f) return S; }
		return L[0];
	}
	TArray<FSoftObjectPath> CheminsSons()
	{
		TArray<FSoftObjectPath> P;
		for (const FCasaSonAmbient& A : Passages) P.Add(FSoftObjectPath(A.Chemin));
		for (const FCasaSonAmbient& A : Voix) P.Add(FSoftObjectPath(A.Chemin));
		// (2026-11-29) Effets Niagara + sons continus + MPC meteo precharges en arriere-plan (zero FlushAsyncLoading)
		P.Add(FSoftObjectPath(TEXT("/Game/Audio/Ambient/Starter_Wind05.Starter_Wind05")));
		P.Add(FSoftObjectPath(TEXT("/Game/Audio/Ambient/Starter_Wind06.Starter_Wind06")));
		P.Add(FSoftObjectPath(TEXT("/Game/Audio/SoundWaves/Ambient/VariousCity/amb_veh_freeway_01.amb_veh_freeway_01")));
		P.Add(FSoftObjectPath(TEXT("/Game/Audio/SoundWaves/Ambient/Dock_Water_Loops_Stereo/sfx_Amb_LeaveBehind_Docks_Water_Waves_Stereo_lp_03.sfx_Amb_LeaveBehind_Docks_Water_Waves_Stereo_lp_03")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Effets/MPC_Casa_Meteo.MPC_Casa_Meteo")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_AmbianceRue.NS_Casa_AmbianceRue")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Papiers.NS_Casa_Papiers")));
		P.Add(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Pluie.NS_Casa_Pluie")));
		return P;
	}
}

ACasaAmbiance::ACasaAmbiance() { PrimaryActorTick.bCanEverTick = true; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Racine")); }

void ACasaAmbiance::BeginPlay()
{
	Super::BeginPlay();
	// (2026-11-29) Composants Niagara GPU Stateless autour de la camera (pluie eteinte par defaut)
	auto CreerComp = [&](const TCHAR* Nom) -> UNiagaraComponent*
	{
		UNiagaraComponent* C = NewObject<UNiagaraComponent>(this, Nom);
		C->SetupAttachment(RootComponent);
		C->bAutoActivate = false;
		C->RegisterComponent();
		return C;
	};
	PoussiereRue = CreerComp(TEXT("NiagaraPoussiereRue"));
	PapiersRue = CreerComp(TEXT("NiagaraPapiersRue"));
	PluieComp = CreerComp(TEXT("NiagaraPluie"));
	// (2026-12-01, étape nuit) -CasaPluie : pluie dès le départ, chaussée déjà mouillée (captures de contrôle)
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaPluie"))) { bPluie = true; HumiditePluie = 1.f; }
	// Tous les fonds sonores, passages, MPC meteo et Niagara sont precharges en arriere-plan (zero FlushAsyncLoading).
	ChargerSons();
	if (UWorld* W = GetWorld())
	{
		GetWorldTimerManager().SetTimer(TimerTrafic, this, &ACasaAmbiance::MajTrafic, 0.2f, true);
		GetWorldTimerManager().SetTimer(TimerPassage, this, &ACasaAmbiance::PoserPassage, FMath::FRandRange(3.f, 9.f), false);
		GetWorldTimerManager().SetTimer(TimerVoix, this, &ACasaAmbiance::PoserVoix, FMath::FRandRange(8.f, 20.f), false);
	}
}

void ACasaAmbiance::ChargerSons()
{
	const TArray<FSoftObjectPath> Chemins = CheminsSons();
	if (Chemins.IsEmpty()) return;
	UAssetManager::GetStreamableManager().RequestAsyncLoad(Chemins, FStreamableDelegate::CreateUObject(this, &ACasaAmbiance::SonsCharges));
}

void ACasaAmbiance::SonsCharges()
{
	for (const FSoftObjectPath& Chemin : CheminsSons())
		if (UObject* O = Chemin.ResolveObject())
			if (USoundBase* S = Cast<USoundBase>(O)) CacheSons.Add(Chemin.ToString(), S);
	// (2026-11-29) Fonds continus (vent, trafic, vagues Corniche, pluie) crees apres prechargement async
	auto CreerFond = [&](const TCHAR* Chemin, float VolInit, float PitchInit) -> UAudioComponent*
	{
		if (USoundBase* S = CacheSons.FindRef(FString(Chemin)))
			if (UAudioComponent* A = UGameplayStatics::SpawnSound2D(this, S, VolInit, PitchInit, 0.f, nullptr, true, false))
			{
				A->SetLowPassFilterEnabled(true);
				A->SetLowPassFilterFrequency(20000.f);
				return A;
			}
		return nullptr;
	};
	if (!Fond) Fond = CreerFond(TEXT("/Game/Audio/Ambient/Starter_Wind05.Starter_Wind05"), 0.12f, 1.f);
	if (!Trafic) Trafic = CreerFond(TEXT("/Game/Audio/SoundWaves/Ambient/VariousCity/amb_veh_freeway_01.amb_veh_freeway_01"), 0.02f, 1.f);
	if (!Vagues) Vagues = CreerFond(TEXT("/Game/Audio/SoundWaves/Ambient/Dock_Water_Loops_Stereo/sfx_Amb_LeaveBehind_Docks_Water_Waves_Stereo_lp_03.sfx_Amb_LeaveBehind_Docks_Water_Waves_Stereo_lp_03"), 0.001f, 0.95f);
	if (!SonPluie) SonPluie = CreerFond(TEXT("/Game/Audio/Ambient/Starter_Wind06.Starter_Wind06"), 0.001f, 1.55f);
	if (SonPluie) SonPluie->Stop();
	MpcMeteo = Cast<UMaterialParameterCollection>(FSoftObjectPath(TEXT("/Game/Casa/Effets/MPC_Casa_Meteo.MPC_Casa_Meteo")).ResolveObject());
	if (MpcMeteo && GetWorld())
		UKismetMaterialLibrary::SetScalarParameterValue(GetWorld(), MpcMeteo, TEXT("Pluie"), HumiditePluie);
	// (2026-11-29) Attache les 3 systemes Niagara une fois precharges en async
	if (UNiagaraSystem* NS = Cast<UNiagaraSystem>(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_AmbianceRue.NS_Casa_AmbianceRue")).ResolveObject()))
		if (PoussiereRue) { PoussiereRue->SetAsset(NS); PoussiereRue->Activate(false); }
	if (UNiagaraSystem* NS = Cast<UNiagaraSystem>(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Papiers.NS_Casa_Papiers")).ResolveObject()))
		if (PapiersRue) { PapiersRue->SetAsset(NS); PapiersRue->Activate(false); }
	if (UNiagaraSystem* NS = Cast<UNiagaraSystem>(FSoftObjectPath(TEXT("/Game/Casa/Effets/NS_Casa_Pluie.NS_Casa_Pluie")).ResolveObject()))
		if (PluieComp) { PluieComp->SetAsset(NS); if (bPluie) PluieComp->Activate(false); }
	UE_LOG(LogTemp, Display, TEXT("[optimisation] ambiance : %d sons (fond=%d trafic=%d vagues=%d pluie=%d mpc=%d) + niagara (poussiere=%d papiers=%d pluie=%d)"),
		CacheSons.Num(), Fond != nullptr, Trafic != nullptr, Vagues != nullptr, SonPluie != nullptr, MpcMeteo != nullptr,
		PoussiereRue && PoussiereRue->GetAsset() != nullptr, PapiersRue && PapiersRue->GetAsset() != nullptr, PluieComp && PluieComp->GetAsset() != nullptr);
}

bool ACasaAmbiance::BasculerPluie()
{
	bPluie = !bPluie;
	if (PluieComp && PluieComp->GetAsset())
	{
		if (bPluie) PluieComp->Activate(false);
		else PluieComp->Deactivate();
	}
	return bPluie;
}

bool ACasaAmbiance::bAPied() const
{
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	return !P || !P->GetClass()->ImplementsInterface(UCasaVehicule::StaticClass());
}

void ACasaAmbiance::Poser(const FCasaSonAmbient& A, float DMin, float DMax)
{
	USoundBase* S = CacheSons.FindRef(FString(A.Chemin));
	if (!S) return;   // chargement async encore en cours : on attend la prochaine occurrence
	const float Ang = FMath::FRand() * 2.f * PI, D = FMath::FRandRange(DMin, DMax) * 100.f;
	UGameplayStatics::PlaySoundAtLocation(this, S, Oreille + FVector(FMath::Cos(Ang) * D, FMath::Sin(Ang) * D, -150.f), A.Volume, FMath::FRandRange(0.94f, 1.06f));
}

void ACasaAmbiance::PoserPassage()
{
	Poser(Tirer(Passages), 15.f, 60.f);
	GetWorldTimerManager().SetTimer(TimerPassage, this, &ACasaAmbiance::PoserPassage, FMath::FRandRange(3.f, 9.f), false);
}

void ACasaAmbiance::PoserVoix()
{
	if (bAPied()) Poser(Tirer(Voix), 8.f, 25.f);
	GetWorldTimerManager().SetTimer(TimerVoix, this, &ACasaAmbiance::PoserVoix, FMath::FRandRange(8.f, 20.f), false);
}

void ACasaAmbiance::MajTrafic()
{
	const bool bPied = bAPied();
	const float FreqFiltre = bPied ? 20000.f : 1650.f;
	const bool bCote = Oreille.X < -45000.f || Oreille.Y < -15000.f;
	if (Trafic)
	{
		int32 N = 0;
		for (TActorIterator<ACasaCirculation> It(GetWorld()); It; ++It) N += It->Proches(Oreille, 8000.f);
		const float Cible = 0.05f + 0.27f * FMath::Min(N, 10) / 10.f;
		VolumeTrafic = FMath::FInterpTo(VolumeTrafic, Cible, 0.2f, 0.7f);
		Trafic->SetLowPassFilterFrequency(FreqFiltre);
		Trafic->SetVolumeMultiplier(VolumeTrafic * (bPied ? 1.f : 0.45f));
		if (!Trafic->IsPlaying()) Trafic->Play(FMath::FRandRange(0.f, 20.f));
	}
	if (Fond)
	{
		Fond->SetLowPassFilterFrequency(FreqFiltre);
		Fond->SetVolumeMultiplier((bCote ? 0.22f : 0.11f) * (bPied ? 1.f : 0.4f));
	}
	// (2026-11-29) Vagues de l'Atlantique pres de la Corniche et de la Mosquee Hassan II
	if (Vagues)
	{
		const float VolMer = (bCote ? 0.24f : 0.01f) * (bPied ? 1.f : 0.35f);
		Vagues->SetLowPassFilterFrequency(FreqFiltre);
		Vagues->SetVolumeMultiplier(VolMer);
		if (VolMer > 0.03f && !Vagues->IsPlaying()) Vagues->Play();
		else if (VolMer <= 0.02f && Vagues->IsPlaying()) Vagues->Stop();
	}
	// (2026-11-29) Fond sonore de pluie (filtre habitacle en voiture)
	if (SonPluie)
	{
		const float VolPluie = HumiditePluie * (bPied ? 0.42f : 0.24f);
		SonPluie->SetLowPassFilterFrequency(bPied ? 18000.f : 1350.f);
		SonPluie->SetVolumeMultiplier(VolPluie);
		if (VolPluie > 0.02f && !SonPluie->IsPlaying()) SonPluie->Play();
		else if (VolPluie <= 0.01f && SonPluie->IsPlaying()) SonPluie->Stop();
	}
}

void ACasaAmbiance::Tick(float Dt)
{
	Super::Tick(Dt);
	if (APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0))
	{
		Oreille = Cam->GetCameraLocation();
		SetActorLocation(Oreille);
	}
	// Transition douce chaussee seche <-> mouillee + flaques (~3 s)
	const float CibleHum = bPluie ? 1.f : 0.f;
	HumiditePluie = FMath::FInterpConstantTo(HumiditePluie, CibleHum, Dt, 0.32f);
	if (MpcMeteo && GetWorld() && FMath::Abs(HumiditePluie - DerniereHumidite) > 0.002f)
	{
		DerniereHumidite = HumiditePluie;
		UKismetMaterialLibrary::SetScalarParameterValue(GetWorld(), MpcMeteo, TEXT("Pluie"), HumiditePluie);
	}
}
