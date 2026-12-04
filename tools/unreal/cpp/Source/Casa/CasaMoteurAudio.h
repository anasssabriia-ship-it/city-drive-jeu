#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CasaMoteurAudio.generated.h"

class UAudioComponent;
class USoundBase;
class USoundSubmix;

UCLASS()
class CASA_API UCasaMoteurAudio : public UActorComponent
{
    GENERATED_BODY()
public:
    UCasaMoteurAudio();
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    void Actualiser(float Dt,float Rpm,float Gaz,float Enveloppe);
    bool Contact(bool bOn);
    bool EstPret() const { return bPret; }
    bool EstElectrique() const { return bElectrique; }
    float DelaiDemarrage() const { return Delai; }
    USoundSubmix* SousMixage() const { return Mixage; }
    float RpmLisse() const { return Regime; }
    float Energie() const { return Niveau; }
    int32 VoixActives() const { return Actives; }
private:
    UAudioComponent* AjouterVoix(const FString& Nom,USoundBase* Son);
    UPROPERTY() TArray<TObjectPtr<UAudioComponent>> Voix;
    UPROPERTY() TObjectPtr<UAudioComponent> Evenement;
    UPROPERTY() TObjectPtr<USoundBase> Demarrage;
    UPROPERTY() TObjectPtr<USoundBase> Coupure;
    UPROPERTY() TObjectPtr<USoundSubmix> Mixage;
    TArray<float> References,Gains,VolumesCouche;
    float CentsParTour=0.f;   // >0 : hauteur = 2^((régime-réf)*cents/1200) comme markeasting/engine-audio ; 0 : régime/réf
    TArray<int32> Modes;
    float Regime=0,Charge=0,Niveau=0,Delai=.9f;
    int32 Actives=0;
    bool bPret=false,bElectrique=false;
};
