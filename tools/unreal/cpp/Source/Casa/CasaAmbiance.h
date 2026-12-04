// Ambiance sonore de la ville (2026-11-13, point 5 de la liste City Sample) : sons de City Sample posés autour de
// l'auditeur, à 15–60 m dans une direction au hasard (spatialisés) : voitures et bus qui passent, mobylette, camion,
// klaxon, sirène lointaine, dérapage lointain (rares), conversations (à pied) ; un fond de vent léger.
// (2026-11-16, vidéo Gorka Games « GTA in UE5 ») + un fond continu de circulation (amb_veh_freeway_01, City Sample),
// plus fort quand il y a des voitures autour (ACasaCirculation::Proches, 80 m), très bas sinon.
// (2026-11-21, tutoriel Unreal University, points 2/3/4) : les sons sont chargés en arrière-plan une fois pour toutes,
// les sons posés et le comptage du trafic passent par des timers, et le cast vers ACasaVoiture est remplacé par
// l'interface UCasaVehicule. Le Tick ne fait plus que mémoriser la position de l'oreille.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TimerManager.h"
#include "CasaAmbiance.generated.h"

// Description d'un son ambient : chemin /Game/, poids au tirage au sort, volume.
struct FCasaSonAmbient
{
	const TCHAR* Chemin;
	float Poids;
	float Volume;
};

UCLASS()
class CASA_API ACasaAmbiance : public AActor
{
	GENERATED_BODY()
public:
	ACasaAmbiance();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	// (2026-11-29) Pluie Niagara GPU en option (touche R, eteinte par defaut)
	bool BasculerPluie();
	bool EstPluieActive() const { return bPluie; }
private:
	UPROPERTY() TObjectPtr<class UAudioComponent> Fond;
	UPROPERTY() TObjectPtr<class UAudioComponent> Trafic;   // (2026-11-16) fond continu de circulation
	UPROPERTY() TObjectPtr<class UAudioComponent> Vagues;   // (2026-11-29) vagues Atlantique sur la Corniche
	UPROPERTY() TObjectPtr<class UAudioComponent> SonPluie; // (2026-11-29) ambiance pluie (filtree en habitacle)
	UPROPERTY() TObjectPtr<class UNiagaraComponent> PoussiereRue;
	UPROPERTY() TObjectPtr<class UNiagaraComponent> PapiersRue;
	UPROPERTY() TObjectPtr<class UNiagaraComponent> PluieComp;
	UPROPERTY() TObjectPtr<class UMaterialParameterCollection> MpcMeteo;
	bool bPluie = false;
	float HumiditePluie = 0.f;
	float DerniereHumidite = -1.f;
	UPROPERTY() TMap<FString, TObjectPtr<class USoundBase>> CacheSons;   // chargés async au démarrage
	float VolumeTrafic = 0.f;
	FVector Oreille = FVector::ZeroVector;
	FTimerHandle TimerPassage, TimerVoix, TimerTrafic;
	void ChargerSons();
	void SonsCharges();
	void PoserPassage();
	void PoserVoix();
	void MajTrafic();
	void Poser(const FCasaSonAmbient& A, float DMin, float DMax);
	bool bAPied() const;
};
