#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaTestBoite.generated.h"

UCLASS()
class CASA_API ACasaTestBoite : public AActor
{
    GENERATED_BODY()
public:
    ACasaTestBoite();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    virtual void EndPlay(const EEndPlayReason::Type Raison) override;
private:
    UPROPERTY() TObjectPtr<class UBoxComponent> Piste;
    UPROPERTY() TObjectPtr<class ACasaVoiture> Voiture;
    FString Dossier, Csv;
    double Debut = -1, DerniereMesure = -1;
    bool bEcrit = false, bStop = false;
    bool bAudioTest=false,bFinAudio=false,bContactCoupe=false;
    double FinAudioWall=-1;
    UPROPERTY() TObjectPtr<class USoundSubmix> SousMixage;
    void Ecrire();
};
