// Piétons MetaHuman de City Sample (2026-11-13) : 48 personnages tirés par le code d'Epic dans le projet City Sample
// et « cuits » (tools/unreal/pietons_cuire.py -> Donnees/pietons.json : pièces, matériaux figés, cheveux). Ici on
// habille un ACasaPieton (Codex, CasaPietons.cpp) : squelette de base (CharacterMesh0) + corps, tête MetaHuman, haut,
// bas, chaussures (pose recopiée du squelette de base), cheveux et cils (grooms en cartes) ; animation légère :
// UCasaAnimPieton mélange l'attente et la marche de City Sample (jeux FTN / FTO / FTU / MTN / MTO / MTU selon le corps),
// cadence calée sur la vitesse.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "CasaFoule.generated.h"

class UAnimSequence;
class ACharacter;

struct FCasaAnimPietonProxy : public FAnimInstanceProxy
{
	FCasaAnimPietonProxy() {}
	FCasaAnimPietonProxy(UAnimInstance* I) : FAnimInstanceProxy(I) {}
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void Update(float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;
	UAnimSequence* Attente = nullptr; UAnimSequence* Marche = nullptr;
	float VitesseMarche = 1.3f;   // m/s de l'animation de marche (racine)
	float Vitesse = 0.f, Poids = 0.f, TAttente = 0.f, Phase = 0.f;
	// (2026-11-30, V10.1) Postures combat ennemi : arme (telegraphie), frappe, recul d'impact
	float Arme = 0.f, Frappe = 0.f, Recul = 0.f;
	// (2026-12-01, rues et façades) regard vers le joueur proche : cible dans le repère du composant, poids lissé
	FVector RegardCS = FVector::ZeroVector;
	float RegardCible = 0.f, RegardPoids = 0.f;
};

UCLASS(Transient)
class CASA_API UCasaAnimPieton : public UAnimInstance
{
	GENERATED_BODY()
public:
	UPROPERTY() TObjectPtr<UAnimSequence> Attente;
	UPROPERTY() TObjectPtr<UAnimSequence> Marche;
	float ArmeCombat = 0.f, FrappeCombat = 0.f, ReculCombat = 0.f;
	// (2026-12-01) regard : point du monde à regarder (tête du joueur) et 0/1
	FVector Regard = FVector::ZeroVector;
	float RegardActif = 0.f;
	void Choisir(UAnimSequence* A, UAnimSequence* M, float Decalage);
protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FCasaAnimPietonProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* P) override { delete P; }
};

// habillage des piétons (lecture de pietons.json, une fois)
struct FCasaFoule
{
	bool Charger();
	int32 Nombre() const { return Prets > 0 ? Prets : Pietons.Num(); }
	// habille le personnage avec le piéton n° Index (squelette de base dans GetMesh(), pièces attachées)
	void Habiller(ACharacter* Ch, int32 Index, float Decalage);
	// (2026-11-13) charge au démarrage les N premiers piétons (maillages, matériaux, cheveux, animations) et finit leur
	// préparation : sans ça chaque apparition chargeait un MetaHuman en plein jeu (blocages jusqu'à 17 s)
	void Precharger(int32 N, TArray<TObjectPtr<UObject>>& Gardes);
private:
	struct FPiece { FString Emplacement, Maillage; TArray<FString> Materiaux; };
	struct FCheveux { FString Groom, Liaison; };
	struct FPersonne { TArray<FPiece> Pieces; TArray<FCheveux> Cheveux; FString Jeu; };
	TArray<FPersonne> Pietons;
	bool bCharge = false;
	int32 Prets = 0;
};
