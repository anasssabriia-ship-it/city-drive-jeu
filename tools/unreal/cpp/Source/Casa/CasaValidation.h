#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaValidation.generated.h"

// Mesures du vrai processus de jeu, hors chargement initial. Activées par -CasaValidation=<secondes>.
UCLASS()
class CASA_API ACasaValidation : public AActor
{
	GENERATED_BODY()
public:
	ACasaValidation();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void EndPlay(const EEndPlayReason::Type Raison) override;
private:
	double Debut = 0, Precedent = 0;
	float Duree = 60;
	TArray<double> Images;
	FString Dossier;
	bool bEcrit = false, bCapture = false;
	int32 EtapeTestG = 0, CaptureTestG = 0;
	void Ecrire();
};
