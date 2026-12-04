// Lumière & Couleurs de Casablanca :
// - Par défaut : couleurs et lumière d'avant (exactes : Unreal d'avant ou Jeu/M_Casa_Rendu selon la config sauvegardée).
// - Touche U : bascule entre Couleurs d'avant (Unreal) -> Nouvelle lumière (Golden Hour / Ciel réaliste) -> Couleurs d'avant (Jeu).
// - Touche T : change l'heure du jour en mode Nouvelle lumière (16h00 Golden Hour -> 09h30 Matin -> 12h30 Midi -> 18h15 Coucher -> 21h30 Nuit -> Cycle Auto).
// - Touche P : couleurs Unreal + relevé ombres Stencil 1.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Components/SkyLightComponent.h"
#include "CasaLumiere.generated.h"

UCLASS()
class CASA_API ACasaLumiere : public AActor
{
	GENERATED_BODY()
public:
	ACasaLumiere();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	void Style(bool bGta4, bool bLut);
	void Basculer();
	bool EstLumiereDuJeu() const { return ModeLumiere == 2; }
	bool EstNouvelleLumiere() const { return ModeLumiere == 1; }
	FString NomModeLumiere() const;
	void ModeP(bool bActif);
	bool EstModeP() const { return bModeP; }

	// Cycle heure du jour / nuit (touche T, active automatiquement le mode Nouvelle lumière)
	FString ChangerHeure();
	float HeureCourante() const { return ModeLumiere == 1 ? HeureActuelle : HeureClassique; }
	bool EstNuit() const { return ModeLumiere == 1 && (HeureActuelle < 6.4f || HeureActuelle > 18.4f); }
	FString TexteHeure() const;

private:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Ciel;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> CielMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Rendu;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> OmbresP;
	TMap<FString, float> Reglages;
	// 0 = Couleurs d'avant (Unreal), 1 = Nouvelle lumière (Golden Hour / T), 2 = Couleurs d'avant (Jeu / M_Casa_Rendu)
	int32 ModeLumiere = 0;
	bool bGta4 = true, bLut = true, bModeP = false;
	float HeureClassique = 12.5f;
	float HeureActuelle = 16.0f;
	int32 IndexHeure = 0;
	bool bCycleAuto = false;
	float TempsRecapture = 0.f;
	void Appliquer();
	void MettreAJourSoleilNouveau(float Heure, bool bRecapturerCiel);
	// (2026-12-01, bugs nuit) crépuscule : 0 de jour (soleil > 12°) et la nuit, 1 quand le soleil touche l'horizon
	float Crepuscule(float Heure) const;
	// (2026-12-02) 0 à 18h36 (crépuscule bleu) -> 1 à 23h30 (nuit profonde) ; le matin 1 -> 0 entre 4h30 et 6h
	static float ProgresNuit(float Heure);
	// bornes d'exposition automatique du mode Nouvelle lumière selon l'heure (midi : valeurs d'avant)
	void BornesExposition(float Heure);
	float RecaptureDifferee = -1.f;   // 2e capture du ciel juste après un changement d'heure (le ciel a eu le temps de se mettre à jour)
	UPROPERTY() TObjectPtr<class ADirectionalLight> DL;
	UPROPERTY() TObjectPtr<class ASkyLight> SL;
	UPROPERTY() TObjectPtr<class APostProcessVolume> PPV;
	UPROPERTY() TObjectPtr<class UMaterialParameterCollection> MpcMeteo;
	FRotator SoleilRotJeu; float SoleilIntensiteJeu = 5.f; FLinearColor SoleilCouleurJeu = FLinearColor::White;
	struct FAvant
	{
		TArray<TWeakObjectPtr<UActorComponent>> Ambiance;
		FRotator Rotation; float Intensite = 10.f; FColor Couleur = FColor::White; bool bTemperature = false; float Angle = 0.5f; bool bAtmosphere = true;
		bool bTempsReel = false; TEnumAsByte<ESkyLightSourceType> Source = SLS_CapturedScene; TWeakObjectPtr<class UTextureCube> Cubemap; float IntensiteCiel = 1.f; bool bBasNoir = true; FLinearColor CouleurCiel = FLinearColor::White;
		float FogDensity = 0.002f; float FogFalloff = 0.2f; bool bVolumetricFog = false;
		FLinearColor FogColor = FLinearColor(0.45f, 0.56f, 0.70f);
		FLinearColor DirFogColor = FLinearColor::White;
		float DirFogExponent = 4.f;
	} Avant;
	float R(const TCHAR* Cle, float Defaut) const { const float* V = Reglages.Find(Cle); return V ? *V : Defaut; }
};
