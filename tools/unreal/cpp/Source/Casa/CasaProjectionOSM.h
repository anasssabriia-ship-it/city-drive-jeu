#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Components/LineBatchComponent.h"
#include "CasaProjectionOSM.generated.h"

// Optional georeferenced comparison layer. Never changes city geometry/collision.
UCLASS()
class CASA_API ACasaProjectionOSM : public AActor
{
    GENERATED_BODY()
public:
    ACasaProjectionOSM();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaTime) override;
    void Dessiner(class UCanvas* Canvas,class APlayerController* PC);
private:
    UPROPERTY() TObjectPtr<class ULineBatchComponent> Traces;
    UPROPERTY() TObjectPtr<class ACameraActor> Camera;
    UPROPERTY() TObjectPtr<class UWorldPartitionStreamingSourceComponent> ChargementCarte;
    UPROPERTY() TObjectPtr<AActor> VueAvant;
    bool Charge=false, Visible=false, Carte=false;
    bool Villas=false, Candidats=false, Identifiants=true;
    struct FMarqueVilla { FVector Centre; FString Id; bool Incertain; FLinearColor Couleur; };
    TArray<FMarqueVilla> Marques;
    float Hauteur=60000.f;
    int32 BrouillardAvant=1;
    int32 AtmosphereAvant=1;
    int32 VolumeAvant=1;
    TMap<FIntPoint,TArray<FBatchedLine>> Cellules;
    FVector DerniereVue=FVector(1.e20); float DernierRayon=0, Attente=0;
    int32 EtapeTest=0; float TempsTest=0;
    TArray<FBatchedLine> LignesVisibles;
    void BasculerProjection();
    void BasculerCarte();
};
