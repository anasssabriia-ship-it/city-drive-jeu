#include "CasaLivraison.h"
#include "CasaVoiture.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "Engine/Engine.h"
#include "DrawDebugHelpers.h"
#include "Misc/ConfigCacheIni.h"

ACasaLivraison::ACasaLivraison() { PrimaryActorTick.bCanEverTick = true; }
void ACasaLivraison::BeginPlay()
{
	Super::BeginPlay();
	GConfig->GetInt(TEXT("CasaProgression"), TEXT("Argent"), Etat.Argent, GGameUserSettingsIni);
	Etat.Argent = FMath::Max(0, Etat.Argent);
}
void ACasaLivraison::Tick(float Dt)
{
	Super::Tick(Dt);
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	APawn* P = PC ? PC->GetPawn() : nullptr;
	if (!P) return;
	// (2026-12-01) Y, plus T : T change l'heure (CasaReglages) et lançait/annulait aussi la livraison
	const bool Touche = PC->IsInputKeyDown(EKeys::Y);
	if (Touche && !bAppuye)
	{
		Etat.bActive = !Etat.bActive;
		UE_LOG(LogTemp, Display, TEXT("[livraison] %s"), Etat.bActive ? TEXT("colis pris") : TEXT("annulee"));
	}
	bAppuye = Touche;
	FString Message = FString::Printf(TEXT("%d DH  |  Y : livraison de quartier"), Etat.Argent);
	if (Etat.bActive)
	{
		const float Distance = FVector::Dist2D(P->GetActorLocation(), Destination) / 100.f;
		Message = FString::Printf(TEXT("Livraison : %.0f m | rejoins la balise en S600 puis gare-toi | Y : annuler"), Distance);
		FHitResult Sol; FCollisionQueryParams Q(NAME_None, true, P);
		if (GetWorld()->LineTraceSingleByChannel(Sol, Destination + FVector(0, 0, 1500), Destination - FVector(0, 0, 1000), ECC_Visibility, Q))
		{
			const FVector Base = Sol.ImpactPoint + FVector(0, 0, 15);
			DrawDebugCylinder(GetWorld(), Base, Base + FVector(0, 0, 200), 120.f, 24, FColor::Yellow, false, -1.f, 0, 3.f);
		}
		if (Etat.Essayer(Cast<ACasaVoiture>(P) != nullptr, Distance, P->GetVelocity().Size()))
		{
			GConfig->SetInt(TEXT("CasaProgression"), TEXT("Argent"), Etat.Argent, GGameUserSettingsIni);
			GConfig->Flush(false, GGameUserSettingsIni);
			Etat.bActive = false;
			UE_LOG(LogTemp, Display, TEXT("[livraison] terminee, +50 DH, total %d"), Etat.Argent);
			if (GEngine) GEngine->AddOnScreenDebugMessage(4251, 5.f, FColor::Green, TEXT("Colis livre : +50 DH"));
		}
	}
	if (GEngine) GEngine->AddOnScreenDebugMessage(4250, 0.f, FColor::Yellow, Message);
}
