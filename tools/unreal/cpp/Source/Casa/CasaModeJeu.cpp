#include "CasaModeJeu.h"
#include "CasaControleur.h"
#include "CasaProjectionHUD.h"
#include "CasaVoiture.h"
#include "CasaInstances.h"
#include "CasaCirculation.h"
#include "CasaPietons.h"
#include "CasaSol.h"
#include "CasaLumiere.h"
#include "CasaValidation.h"
#include "CasaLivraison.h"
#include "CasaMer.h"
#include "CasaTram.h"
#include "CasaRue.h"
#include "CasaTerrasse.h"
#include "CasaNuit.h"
#include "CasaMesure.h"
#include "Misc/CommandLine.h"
#include "EngineUtils.h"
#include "UObject/ConstructorHelpers.h"

ACasaModeJeu::ACasaModeJeu()
{
    HUDClass=ACasaProjectionHUD::StaticClass();
	PlayerControllerClass = ACasaControleur::StaticClass();
	static ConstructorHelpers::FClassFinder<APawn> Joueur(TEXT("/Game/Casa/Personnage/BP_Casa_Joueur"));
	if (Joueur.Succeeded()) DefaultPawnClass = Joueur.Class;
}

// GASP (2026-11-13) : personnage à motion matching de l'exemple d'Epic, morocco retargeté (-CasaAncienPerso : l'ancien).
// Chargé au début de la partie et pas dans le constructeur : ses Blueprints ont besoin de plugins (DrawDebugLibrary,
// Chooser...) chargés après le module Casa.
void ACasaModeJeu::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaAncienPerso"))) return;
	if (UClass* Gasp = LoadClass<APawn>(nullptr, TEXT("/Game/Casa/Personnage/BP_Casa_JoueurGASP.BP_Casa_JoueurGASP_C"))) DefaultPawnClass = Gasp;
}

void ACasaModeJeu::StartPlay()
{
	Super::StartPlay();
	GetWorld()->SpawnActor<ACasaLivraison>();
	float DureeValidation = 0.f;
	if (FParse::Value(FCommandLine::Get(), TEXT("CasaValidation="), DureeValidation)) GetWorld()->SpawnActor<ACasaValidation>();
	// lumière du jeu (soleil de 15 h, ciel, brume, rendu)
	GetWorld()->SpawnActor<ACasaLumiere>();
	GetWorld()->SpawnActor<ACasaTram>();
	GetWorld()->SpawnActor<ACasaMer>();   // mer (matériau d'eau du plugin Water)
	// objets répétés (arbres, palmiers, lampadaires…) posés autour de la vue
	GetWorld()->SpawnActor<ACasaInstances>();
	GetWorld()->SpawnActor<ACasaSol>();
	// (2026-12-01) la nuit : flaques de lumière, halos, fenêtres allumées, joueur lisible (CasaNuit.cpp, Donnees/nuit.ini)
	GetWorld()->SpawnActor<ACasaNuit>();
	// (2026-12-02) mesure fine de la fluidité : -CasaMesure=<fichier> (CasaMesure.cpp)
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaMesure")) || FCString::Strifind(FCommandLine::Get(), TEXT("CasaMesure="))) GetWorld()->SpawnActor<ACasaMesure>();
	// (2026-12-01) rues et façades : usure des façades, kit de rez-de-chaussée, ouvertures meublées (CasaRue.cpp)
	GetWorld()->SpawnActor<ACasaRue>();
	// (2026-12-01) terrasse du café Aria : mobilier en instances + clients assis (CasaTerrasse.cpp)
	GetWorld()->SpawnActor<ACasaTerrasse>();
	// circulation et piétons (pas pendant les tours de captures ni l'essai de conduite)
	if (!FParse::Param(FCommandLine::Get(), TEXT("CasaSansVie")))
	{
		GetWorld()->SpawnActor<ACasaCirculation>();
		GetWorld()->SpawnActor<ACasaPietons>();
	}
	// une S600 au départ de la voiture du jeu, s'il n'y en a pas déjà une dans le niveau
	// (2026-11-15) la voiture déjà posée dans le niveau (une S600) est remplacée, à la même place, par le modèle de départ
	FString Modele = TEXT("bmw_m5_f90");   // (2026-11-23) voiture principale : BMW M5 F90
	FParse::Value(FCommandLine::Get(), TEXT("CasaVoiture="), Modele);
	for (TActorIterator<ACasaVoiture> It(GetWorld()); It; ++It)
	{
		if (It->Fiche.Nom == Modele) return;
		const FTransform T = It->GetActorTransform(); It->Destroy();
		ACasaVoiture::Creer(GetWorld(), Modele, T);
		return;
	}
	// jeu (x, y, z) en m -> Unreal (x, z, y) en cm ; cap : le jeu tourne autour de Y, l'avant de la voiture vers -Z du jeu
	const FVector Pos(-30.5f * 100.f, -90.f * 100.f, 150.f);
	const float Cap = 90.f - FMath::RadiansToDegrees(-2.91f);   // avant du jeu (sin cap, cos cap) en (x, z) -> lacet Unreal
	// -CasaVoiture=<nom> : autre modèle au départ (fiche Donnees/voitures/<nom>.json : tesla_model_s, ferrari_ff, ...)
	ACasaVoiture::Creer(GetWorld(), Modele, FTransform(FRotator(0.f, Cap, 0.f), Pos));
}
