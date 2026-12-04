#include "CasaSonsVoiture.h"
#include "CasaVoiture.h"
#include "CasaDegatsVoiture.h"
#include "CasaSonsCS.h"
#include "WheeledVehiclePawn.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "NiagaraComponent.h"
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
		return P;
	}
}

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
	Assis = Cast<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCS/Vehicle_HeroCar_Enter_C_Morocco.Vehicle_HeroCar_Enter_C_Morocco")).ResolveObject());
	UE_LOG(LogTemp, Display, TEXT("[optimisation] sons voiture : %d charges en arriere-plan"), CacheSons.Num());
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
	if (UNiagaraSystem* NS = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Effect/Niagara/Pyro/NS_TireSmoke_Skid.NS_TireSmoke_Skid")))
		for (const FVector& P : RouesArriere)
		{
			UNiagaraComponent* F = NewObject<UNiagaraComponent>(V);
			F->SetAsset(NS); F->SetupAttachment(Caisse); F->SetRelativeLocation(P); F->bAutoActivate = false; F->RegisterComponent();
			Fumees.Add(F);
		}
	if (UNiagaraSystem* NS = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Effect/Niagara/Pyro/NS_CarHood_Smoke.NS_CarHood_Smoke")))
	{
		Capot = NewObject<UNiagaraComponent>(V);
		Capot->SetAsset(NS); Capot->SetupAttachment(Caisse); Capot->SetRelativeLocation(FVector((Fi.RouesPos[0].X+Fi.RouesPos[1].X)*.5f+10.f,0.f,Fi.SolCm()+Fi.Toit*55.f)); Capot->bAutoActivate = false; Capot->RegisterComponent();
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
	}
	Caisse->SetNotifyRigidBodyCollision(true);
	Caisse->OnComponentHit.AddDynamic(this, &UCasaSonsVoiture::Choc);
}

void UCasaSonsVoiture::Choc(UPrimitiveComponent*, AActor*, UPrimitiveComponent*, FVector Impulsion, const FHitResult&)
{
	const float Force = Impulsion.Size() / 1000.f;   // N s / 1000
	if (Force < 8.f || TempsBosse < 0.4f) return;
	TempsBosse = 0.f;
	if (Force > 25.f) Jouer(SonsCS_SuspFort, UE_ARRAY_COUNT(SonsCS_SuspFort), 1.f); else Jouer(SonsCS_SuspMoyen, UE_ARRAY_COUNT(SonsCS_SuspMoyen), 0.8f);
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
	if (CV && CV->Fiche.Son==TEXT("sport") && GazAvant > 0.8f && Gaz < 0.1f && Vitesse > 14.f && FMath::FRand() < 0.2f) Jouer(SonsCS_Retour, UE_ARRAY_COUNT(SonsCS_Retour), 0.55f);
	// bosses : à-coup vertical de la caisse
	const float Vz = Vit.Z, Saut = Vz - VzAvant;
	if (Saut > 1.2f && TempsBosse > 0.25f && Vitesse > 3.f)
	{
		TempsBosse = 0.f;
		if (Saut > 4.f) { Jouer(SonsCS_BosseFort, UE_ARRAY_COUNT(SonsCS_BosseFort), 0.9f); Jouer(SonsCS_SuspFort, UE_ARRAY_COUNT(SonsCS_SuspFort), 0.7f); }
		else if (Saut > 2.5f) { Jouer(SonsCS_BosseMoyen, UE_ARRAY_COUNT(SonsCS_BosseMoyen), 0.7f); Jouer(SonsCS_SuspMoyen, UE_ARRAY_COUNT(SonsCS_SuspMoyen), 0.5f); }
		else { Jouer(SonsCS_BosseLeger, UE_ARRAY_COUNT(SonsCS_BosseLeger), 0.5f); Jouer(SonsCS_SuspLeger, UE_ARRAY_COUNT(SonsCS_SuspLeger), 0.4f); }
	}
	// feux stop (frein ou frein à main) et de recul
	const bool bStop = Frein > 0.1f || FreinMain > 0.5f;
	const bool bRecule = Avant < -0.3f && Rapport < 0;
	for (UPointLightComponent* L : Stops) L->SetIntensity(bStop ? 18.f : 2.f);   // veilleuses allumées un peu (60 cd : grosse flaque rouge au sol en plein jour)
	for (UPointLightComponent* L : Recul) L->SetIntensity(bRecule ? 30.f : 0.f);
	TempsJournal += Dt;
	// conducteur assis (CasaEntreeCS) : son instance d'animation peut être recréée par Unreal après sa création, ce qui
	// perdait l'animation assise (il apparaissait debout, penché, la tête hors du toit) -> on la remet à chaque image
	if (USkeletalMeshComponent* C = V->FindComponentByTag<USkeletalMeshComponent>(TEXT("casa_conducteur")))
		if (C->IsVisible())
			if (UCasaAnimPersonnage* A = Cast<UCasaAnimPersonnage>(C->GetAnimInstance()))
				if (!A->PoseEntree.Sequence && Assis)
				{
					// (2026-11-21) l'animation est desormais chargee en arriere-plan avec les sons : plus de LoadObject ici.
					A->PoseEntree.Sequence = Assis; A->PoseEntree.bBoucle = false; A->PoseEntree.bActif = false;
					A->PoseEntree.TempsSequence = (float)Assis->GetPlayLength();
				}
	if (TempsJournal > 1.f && Vitesse > 0.5f) { TempsJournal = 0.f; UE_LOG(LogTemp, Display, TEXT("[compteur] %.1f km/h rapport %d %.0f tr/min gaz %.2f"), Vitesse * 3.6f, M->GetCurrentGear(), M->GetEngineRotationSpeed(), Gaz); }
	// compteur (comme la vidéo « Chaos Vehicle Tuning ») : vitesse, rapport, régime — touche V pour l'afficher / le cacher
	if (APlayerController* PC = Cast<APlayerController>(V->GetController()))
	{
		const bool bV = PC->IsInputKeyDown(EKeys::V);
		if (bV && !bToucheCompteur) bCompteur = !bCompteur;
		bToucheCompteur = bV;
		if (bCompteur && GEngine)
			GEngine->AddOnScreenDebugMessage(4250, 0.f, FColor(120, 255, 140), FString::Printf(TEXT("Vitesse : %.0f km/h   Rapport : %s   Régime : %.0f tr/min"),
				Vitesse * 3.6f, Rapport < 0 ? TEXT("R") : Rapport == 0 ? TEXT("N") : *FString::FromInt(Rapport), M->GetEngineRotationSpeed()), true, FVector2D(1.4f, 1.4f));
	}
	FreinMainAvant = FreinMain; FreinAvant = Frein; GazAvant = Gaz; VzAvant = Vz;
}
