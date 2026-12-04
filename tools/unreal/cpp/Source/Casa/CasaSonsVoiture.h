// Sons et effets de la voiture du joueur (2026-11-13, points 5 et 6 de la liste City Sample) : composant ajouté à la
// S600 par le contrôleur (le code de la voiture n'est pas touché). Sons de City Sample : dérapage (départ + boucle),
// frein à main, passage de vitesse, pédale de frein, retour de flamme au lâcher d'accélérateur, bosses et suspension ;
// effets : fumée des pneus quand on glisse (NS_TireSmoke_Skid), fumée du capot après de gros chocs (NS_CarHood_Smoke),
// feux stop et de recul (lumières rouges / blanches à l'arrière).
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CasaSonsVoiture.generated.h"

class UAudioComponent;
class UNiagaraComponent;
class UNiagaraSystem;
class UPointLightComponent;
class USpotLightComponent;
class UDecalComponent;
class UMaterialInterface;
class USoundBase;
class UAnimSequence;

UCLASS()
class CASA_API UCasaSonsVoiture : public UActorComponent
{
	GENERATED_BODY()
public:
	UCasaSonsVoiture();
	virtual void BeginPlay() override;
	virtual void TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	void Portiere(const AActor* Voiture, bool bOuvre);
	// (2026-11-30, Sleeping Dogs V9 Lot P2) Effets sonores + flamme lors d'un Action Ram (Maj Gauche)
	void DeclencherRam(float Direction);
	bool PharesAllumes() const { return bPharesActifs; }
	bool CompteurVisible() const { return bCompteur; }
	// (2026-11-30, Sleeping Dogs V8 Lot P1) Radio diegetique en voiture (touche B)
	int32 StationRadio() const { return IndexRadio; }
	float TempsAffichageRadio() const { return AffichageRadio; }
	const TCHAR* SigleRadio() const;
	const TCHAR* NomRadio() const;
	const TCHAR* PisteRadio() const;

private:
	UFUNCTION() void Choc(UPrimitiveComponent* Moi, AActor* Autre, UPrimitiveComponent* AutreComp, FVector Impulsion, const FHitResult& Hit);
	void Jouer(const TCHAR* const* Liste, int32 N, float Volume, float Hauteur = 1.f);
	void PrechargerSons();
	void SonsPrecharges();
	void PoserSkidmarks(class AWheeledVehiclePawn* V, float Intensite);
	USoundBase* Son(const TCHAR* Chemin);
	UPROPERTY() TMap<FString, TObjectPtr<USoundBase>> CacheSons;
	UPROPERTY() TObjectPtr<UAnimSequence> Assis;
	UPROPERTY() TObjectPtr<UAudioComponent> Glisse;
	UPROPERTY() TObjectPtr<UAudioComponent> Roulement;       // (2026-11-30) roulement bitume + vent aéro continu
	UPROPERTY() TObjectPtr<UAudioComponent> RoulementPluie;  // (2026-11-30) chuintement pneus route mouillee
	UPROPERTY() TObjectPtr<UAudioComponent> RadioComp;       // (2026-11-30, Lot P1) radio diegetique 4 stations
	UPROPERTY() TObjectPtr<UMaterialInterface> MatSkid;
	UPROPERTY() TArray<TObjectPtr<UNiagaraComponent>> Fumees;   // roues arrière
	UPROPERTY() TArray<TObjectPtr<UNiagaraComponent>> SprayRoues; // (2026-11-29) gerbes d'eau sous la pluie
	UPROPERTY() TObjectPtr<UNiagaraComponent> Capot;
	UPROPERTY() TObjectPtr<UNiagaraComponent> Echappement;      // (2026-11-29) fumee douce au pot (non electrique)
	UPROPERTY() TObjectPtr<UNiagaraSystem> SysEtincelles;       // (2026-11-29) etincelles collision GPU
	UPROPERTY() TObjectPtr<UNiagaraSystem> SysFlamme;           // (2026-11-29) retour de flamme sportives
	UPROPERTY() TObjectPtr<UNiagaraSystem> SysFeuilles;         // (2026-11-30, Lot P3) gerbe de feuilles choc arbre/palmier
	TWeakObjectPtr<class ACasaAmbiance> AmbianceRef;
	FVector PosEchappement = FVector::ZeroVector;
	float TempsEtincelles = 0.f, TempsFeuilles = 0.f;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Stops;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Recul;
	UPROPERTY() TArray<TObjectPtr<USpotLightComponent>> Phares;
	TArray<TWeakObjectPtr<UDecalComponent>> Skids;
	FVector DernierSkid[2] = { FVector::ZeroVector, FVector::ZeroVector };
	bool bSkidInit[2] = { false, false };
	float FreinMainAvant = 0.f, FreinAvant = 0.f, GazAvant = 0.f, VzAvant = 0.f, TempsBosse = 0.f, Degats = 0.f;
	int32 RapportAvant = 0;
	bool bGlissait = false;
	bool bCompteur = true, bToucheCompteur = false;
	bool bPharesForce = false, bPharesManuel = false, bPharesActifs = false, bTouchePhares = false;
	int32 IndexRadio = 0;         // 0 = OFF, 1..4 = stations Casa
	bool bToucheRadio = false, bConduitAvant = false;
	float AffichageRadio = 0.f, DuckingRadio = 0.f;
	float TempsJournal = 0.f;
};
