// Animation du personnage morocco (2026-11-12) : mélange ses propres animations (Idle, Walk, Run, Jump de
// morocco.glb) selon la vitesse, comme src/embeddedCharacter.js du jeu. Remplace l'AnimBP du modèle Third Person,
// fait pour le squelette de Manny (il laissait morocco en pose de référence : maillot étiré entre les jambes).
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AnimNodes/AnimNode_RetargetPoseFromMesh.h"
#include "CasaAnimPersonnage.generated.h"

class UAnimSequence;
class UIKRetargeter;

// Pose de l'entrée / sortie de voiture (2026-11-12, d'après src/vehicleEntryPose.js du jeu) : cibles en monde (cm),
// index 0 = gauche, 1 = droite. Remplie par le contrôleur à chaque image pendant l'entrée / la sortie.
struct FCasaPoseEntree
{
	bool bActif = false;
	FVector Hanches = FVector::ZeroVector;      // position des hanches
	float Penche = 0.f, PencheCote = 0.f;       // buste penché en avant / sur le côté (rad, comme le jeu)
	FVector Pieds[2], Mains[2];                 // chevilles, poignets
	float LacetPieds[2] = { 0.f, 0.f };         // rotation des pieds autour de la verticale (degrés, sens d'Unreal)
	bool bToit = false; float ToitZ = 0.f; FVector ToitBord = FVector::ZeroVector, ToitCote = FVector::ZeroVector;
	float Ecoule = 0.f;                         // s depuis le début (fondu de 0,16 s depuis la marche)
	// City Sample (2026-11-13) : animation imposée (entrée / sortie de voiture, banc, conducteur assis), jouée à
	// TempsSequence ; translation dans les hanches (root motion coupé), le contrôleur place le composant.
	UAnimSequence* Sequence = nullptr;
	float TempsSequence = 0.f;
	bool bBoucle = false;
    // Part 7: world-space contacts, applied AFTER the City Sample animation.
    bool bIKMains = false, bConduiteIK = false, bPoigneeExterieure = true;
    FVector PoigneeExterieure = FVector::ZeroVector, PoigneeInterieure = FVector::ZeroVector;
    FVector VolantMains[2] = { FVector::ZeroVector, FVector::ZeroVector };
};

// (2026-12-01, étape personnage du plan Sleeping Dogs) réglages de la posture (Donnees/personnage.ini, lus au démarrage)
struct FCasaReglagesPosture
{
	bool bPosture = true, bMainsMur = true;
	float Repos = 1.f, PeriodeAppui = 13.f, DecalHanche = 3.f, BaisseHanche = 1.2f, BascBassin = 4.f, ContreBuste = 1.3f;
	float DemiLargeurPieds = 13.f, ResserrerPieds = .75f, AvancePiedLibre = 6.f, PiedLibreDehors = 8.f;
	float BrasRepos = .85f, BrasMarche = .45f, BrasEcart = .10f, BrasAvant = .06f, Coude = 14.f, Detendre = .7f;
	float LacetBuste = 2.5f, Respiration = .8f, TeteLacet = 4.f;
	void Charger();
};
// mains posées sur un mur (contrôleur -> animation) : cibles en monde (cm), poids 0..1, index 0 = gauche
struct FCasaMainsMur
{
	float Poids[2] = { 0.f, 0.f };
	FVector Cibles[2] = { FVector::ZeroVector, FVector::ZeroVector };
	FVector Normale = FVector::ZeroVector;
};

struct FCasaAnimProxy : public FAnimInstanceProxy
{
	FCasaAnimProxy() {}
	FCasaAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void Update(float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	UAnimSequence* Seq[4] = { nullptr, nullptr, nullptr, nullptr };   // Idle, Walk, Run, Jump
	float Poids[4] = { 1.f, 0.f, 0.f, 0.f };
	float Vitesse = 0.f;   // m/s au sol
	bool bEnAir = false, bEtaitEnAir = false;
	float TempsIdle = 0.f, Phase = 0.f, TempsSaut = 0.f;
	FCasaPoseEntree Entree;
	FTransform Composant;                        // composant -> monde
	FVector AvantPerso = FVector::ForwardVector, DroitePerso = FVector::RightVector;   // personnage, en monde
	void PoseEntree(FPoseContext& Output);
	void AjusterMains(FPoseContext& Output);
    bool bMesurerIK = false;
	// GASP (2026-11-13) : pose recopiée du mannequin parent (motion matching) par le retargeter, au lieu des 4 animations
	FAnimNode_RetargetPoseFromMesh Retarget;
	bool bRetarget = false;
	virtual void CacheBones_WithRoot(FAnimNode_Base* InRootNode) override;
	// Small camera-led upper-body overlay, evaluated after locomotion/retargeting.
	float RegardCibleYaw = 0.f, RegardCiblePitch = 0.f, RegardYaw = 0.f, RegardPitch = 0.f;
	bool bRegardAutorise = false, bOsRegardInitialises = false;
	FBoneReference OsRegard[3];
	void AppliquerRegard(FPoseContext& Output);
	// (2026-11-30, Sleeping Dogs V10.1) Overlay d'animation mocap complete (combat, esquive, roulade, vault) avec fondu propre
	struct FCasaAnimAction
	{
		UAnimSequence* Sequence = nullptr;
		float Temps = 0.f;
		float Poids = 0.f;
		bool bGarderHipsZ = false;
	};
	FCasaAnimAction Action;
	void AppliquerAction(FPoseContext& Output);
	// (2026-12-01) posture de repos asymétrique (appui sur une jambe, bras relâchés, petites variations) et bras moins
	// écartés en marche (pose en A résiduelle du retarget GASP -> morocco) ; mains posées sur un mur au contact
	FCasaReglagesPosture Reg;
	FCasaMainsMur Mur;
	float PoidsRepos = 0.f, PoidsMarche = 0.f, TempsPosture = 0.f;
	bool bOsPosture = false, bMesurePosture = false; float ProchaineMesure = 0.f;
	FBoneReference OsP[17];
	void AppliquerPosture(FPoseContext& Output);
	void AppliquerMainsMur(FPoseContext& Output);
};

UCLASS(Transient)
class CASA_API UCasaAnimPersonnage : public UAnimInstance
{
	GENERATED_BODY()
public:
	UPROPERTY() TObjectPtr<UAnimSequence> Idle;
	UPROPERTY() TObjectPtr<UAnimSequence> Walk;
	UPROPERTY() TObjectPtr<UAnimSequence> Run;
	UPROPERTY() TObjectPtr<UAnimSequence> Jump;
	FCasaPoseEntree PoseEntree;   // (fil du jeu) recopiée dans le proxy à chaque mise à jour
	FCasaMainsMur MainsMur;       // (2026-12-01) idem, remplie par le contrôleur
	FCasaReglagesPosture ReglagesPosture;
	UPROPERTY() TObjectPtr<UAnimSequence> ActionSequence;
	float ActionTemps = 0.f;
	float ActionPoids = 0.f;
	bool bActionGarderHipsZ = false;
	// GASP : retargeter mannequin UEFN -> morocco ; si donné, la pose vient du maillage parent (le mannequin animé par GASP)
	UPROPERTY() TObjectPtr<UIKRetargeter> Retargeteur;
	FVector2D RegardLocomotion() { const auto& P = GetProxyOnGameThread<FCasaAnimProxy>(); return FVector2D(P.RegardYaw, P.RegardPitch); }
protected:
	virtual void NativeInitializeAnimation() override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FCasaAnimProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override { delete InProxy; }
};
