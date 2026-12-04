#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaVillasCotieres.generated.h"

// Coastal replacement houses are streamed by cell; existing map actors are never removed here.
UCLASS()
class CASA_API ACasaVillasCotieres:public AActor
{
    GENERATED_BODY()
public:
    ACasaVillasCotieres();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaTime) override;
private:
    struct FCellule
    {
        FString Cle,Sol; FVector Origine;
        TMap<int32,TArray<FTransform>> Maisons,Portails;
        TArray<FTransform> Palmiers;
    };
    TArray<FCellule> Cellules;
    UPROPERTY() TMap<int32,TObjectPtr<USceneComponent>> Actives;
    UPROPERTY() TMap<int32,TObjectPtr<class UStaticMesh>> ModelesMaisons;
    UPROPERTY() TMap<int32,TObjectPtr<class UStaticMesh>> ModelesPortails;
    UPROPERTY() TObjectPtr<class UStaticMesh> ModelePalmier;
    float DerniereDistance=0;
    bool ValidationFaite=false;
    void Charger(int32 Index,float Distance);
    void Retirer(int32 Index);
    class UStaticMesh* Modele(int32 Id,bool Portail);
};
