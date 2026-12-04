#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaEssaiLocomotion.generated.h"

UCLASS()
class CASA_API ACasaEssaiLocomotion : public AActor
{
	GENERATED_BODY()
public:
	ACasaEssaiLocomotion();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
private:
	UPROPERTY() TObjectPtr<class ACameraActor> Camera;
	FString Dossier, Csv;
	double Debut = -1., DerniereMesure = -1.;
	int32 Phase = -1, Photo = -1;
	bool bTermine = false, bCalibre = false, bSautVu = false;
	FVector DirectionTeteLocale = FVector::ForwardVector, DebutMarche = FVector::ZeroVector;
	float RegardGauche = 0.f, RegardDroite = 0.f, RegardMax = 0.f, PitchMax = 0.f;
	float DistanceMarche = 0.f, VitesseCourse = 0.f, VitesseArret = 1e6f;
};
