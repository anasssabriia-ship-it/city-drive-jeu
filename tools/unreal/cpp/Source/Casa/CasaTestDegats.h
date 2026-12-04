#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaTestDegats.generated.h"
UCLASS()
class CASA_API ACasaTestDegats : public AActor
{
    GENERATED_BODY()
public:
    ACasaTestDegats();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
private:
    UPROPERTY() TObjectPtr<class UBoxComponent> Piste;
    UPROPERTY() TObjectPtr<class UBoxComponent> Mur;
    UPROPERTY() TObjectPtr<class ACasaVoiture> Voiture;
    UPROPERTY() TObjectPtr<class ACameraActor> Camera;
    FString Dossier,Modele,Csv;
    double Debut=-1,DerniereLigne=-1;
    int32 Etape=0;
    bool bPetitChoc=false,bPhotoImpact=false,bPhotoFin=false,bEcrit=false;
    void Photo(const FString& Nom);
};
