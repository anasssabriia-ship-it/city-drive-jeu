// Touches de réglage du jeu three.js (main.js) reprises dans Unreal (2026-11-12) :
//   J mode d'image (natif, super-échantillonnage 1,5x, qualité 77 %, performance 59 %)
//   K rendu « GTA IV » <-> classique (graphics.js LOOK / LOOK_GTA4 : flou du lointain, halo, flou de mouvement,
//     adaptation de l'œil ; couleurs communes : contraste 1,15, saturation 1,18, lumières chaudes, ombres froides,
//     vignette 0,2, grain)
//   L étalonnage des couleurs en plus (teinte de l'avenue de la mosquée, approchée)
//   G qualité graphique : 4 niveaux Low / Medium / High / Epic (tutoriel UE, menu qualité), O résolution,
//     N son coupé, H aide des touches
//   P couleurs Unreal + ombres de la voiture et du personnage relevées (masque Custom Stencil)
//   F1 images par seconde          F3 journal de performance (stat unit)
// Les choix sont gardés (Saved/Config, GameUserSettings : section [Casa]).
#pragma once

#include "CoreMinimal.h"

class APlayerController;

struct FCasaReglages
{
	void Initialiser(APlayerController* PC);
	void Touches(APlayerController* PC);   // à chaque image (PlayerTick)
	void Annonce(const FString& Texte, float Duree = 2.5f);
	bool EstAide() const { return bAide; }
	bool EstFps() const { return bFps; }
	bool EstMinimap() const { return bMinimap; }
	FString NomQualite() const;

private:
	bool bGta4 = true, bLut = true, bMuet = false, bAide = false, bFps = false, bPerf = false, bModeP = false, bMinimap = true;
	int32 ModeImage = 0, Resolution = 0, Qualite = 2;   // 0 Low, 1 Medium, 2 High (ancien « Haut »), 3 Epic
	TMap<FKey, bool> Avant;
	bool Appui(APlayerController* PC, const FKey& K);
	void AppliquerRendu(APlayerController* PC);
	void AppliquerQualite(APlayerController* PC, bool bInitialisation = false);
	void AppliquerImage(APlayerController* PC, bool bAnnonce);
	void Sauver();
};
