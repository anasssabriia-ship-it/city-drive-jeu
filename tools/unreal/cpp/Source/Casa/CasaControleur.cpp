#include "CasaControleur.h"
#include "Misc/App.h"
#include "Kismet/GameplayStatics.h"
#include "Components/AudioComponent.h"
#include "CasaPietons.h"
#include "CasaCirculation.h"
#include "CasaVoiture.h"
#include <initializer_list>
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "Components/CapsuleComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputMappingContext.h"
#include "InputAction.h"
#include "UObject/ConstructorHelpers.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "Camera/CameraActor.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
#include "UnrealClient.h"
#include "Animation/AnimationAsset.h"
#include "Animation/AnimSequence.h"
#include "CasaAnimPersonnage.h"
#include "CasaEssaiConduite.h"
#include "CasaTestBoite.h"
#include "Components/WindDirectionalSourceComponent.h"
#include "CasaTestDegats.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "Components/SkeletalMeshComponent.h"
#include "Retargeter/IKRetargeter.h"
#include "CasaSonsVoiture.h"
#include "CasaAmbiance.h"
#include "CasaGenere.h"
#include "CasaProjectionOSM.h"
#include "CasaVillasCotieres.h"
#include "CasaEssaiLocomotion.h"
#include "Engine/AssetManager.h"
#include "Sound/SoundBase.h"

ACasaControleur::ACasaControleur()
{
	// touches du modèle Third Person (le contrôleur Blueprint du modèle les ajoutait ; ici c'est ce contrôleur C++)
	static ConstructorHelpers::FObjectFinder<UInputMappingContext> Defaut(TEXT("/Game/Input/IMC_Default.IMC_Default"));
	static ConstructorHelpers::FObjectFinder<UInputMappingContext> Souris(TEXT("/Game/Input/IMC_MouseLook.IMC_MouseLook"));
	if (Defaut.Succeeded()) Contextes.Add(Defaut.Object);
	if (Souris.Succeeded()) Contextes.Add(Souris.Object);
}

void ACasaControleur::BeginPlay()
{
	Super::BeginPlay();
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestLocomotion"))) GetWorld()->SpawnActor<ACasaEssaiLocomotion>();
    GetWorld()->SpawnActor<ACasaProjectionOSM>();
    GetWorld()->SpawnActor<ACasaVillasCotieres>();
	bTest = FParse::Param(FCommandLine::Get(), TEXT("CasaTest"));
    if(FParse::Param(FCommandLine::Get(),TEXT("CasaTestDegats"))){GetWorld()->SpawnActor<ACasaTestDegats>();bTest=false;}
    if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestBoite")) || FParse::Param(FCommandLine::Get(), TEXT("CasaTestSons")))
    {
        GetWorld()->SpawnActor<ACasaTestBoite>();
        bTest = false;
    }
    FString Captures;
    if (FParse::Value(FCommandLine::Get(), TEXT("CasaValidationSortie="), Captures))
        GetMutableDefault<UEngine>()->GameScreenshotSaveDirectory.Path = Captures;
	FString Fichier;
	if (FParse::Value(FCommandLine::Get(), TEXT("CasaConduite="), Fichier))
	{
		FString Sortie = FPaths::ProjectSavedDir() / TEXT("Conduite");
		FParse::Value(FCommandLine::Get(), TEXT("CasaConduiteSortie="), Sortie);
		if (ACasaEssaiConduite* E = GetWorld()->SpawnActor<ACasaEssaiConduite>()) E->Charger(Fichier, Sortie);
		bTest = false;
	}
	if (FParse::Value(FCommandLine::Get(), TEXT("CasaTour="), Fichier))
	{
		TArray<FString> Lignes; FFileHelper::LoadFileToStringArray(Lignes, *Fichier);
		for (const FString& L : Lignes)
		{
			TArray<FString> C; L.ParseIntoArray(C, TEXT(";"));
			if (C.Num() < 7) continue;
			Tour.Add({ C[0], FVector(FCString::Atof(*C[1]), FCString::Atof(*C[2]), FCString::Atof(*C[3])),
				FVector(FCString::Atof(*C[4]), FCString::Atof(*C[5]), FCString::Atof(*C[6])) });
		}
		FParse::Value(FCommandLine::Get(), TEXT("CasaTourSortie="), DossierTour);
		FParse::Value(FCommandLine::Get(), TEXT("CasaTourAttente="), AttenteTour);
		if (DossierTour.IsEmpty()) DossierTour = FPaths::ProjectSavedDir() / TEXT("Tour");
		UE_LOG(LogTemp, Display, TEXT("[tour] %d points, captures dans %s"), Tour.Num(), *DossierTour);
		bTest = false;
	}
	FParse::Value(FCommandLine::Get(), TEXT("CasaDepart="), DepartTxt, false);
	// (2026-12-01) étape personnage : -CasaPersoAvant (rendu / allure d'avant), -CasaTestPerso=<dossier> (captures)
	bPersoAvant = FParse::Param(FCommandLine::Get(), TEXT("CasaPersoAvant"));
	if (FParse::Value(FCommandLine::Get(), TEXT("CasaTestPerso="), DossierPerso, false) && !DossierPerso.IsEmpty())
	{
		bEssaiPerso = true; bTest = false;
		IFileManager::Get().MakeDirectory(*DossierPerso, true);
		UE_LOG(LogTemp, Display, TEXT("[perso] essai, captures dans %s"), *DossierPerso);
	}
	SetInputMode(FInputModeGameOnly());
	GetWorld()->SpawnActor<ACasaAmbiance>();   // ambiance sonore de City Sample (CasaAmbiance.cpp)
	GetWorld()->SpawnActor<ACasaGenere>();     // bâtiments générés (tools/generateur, Donnees/genere_*.json)
	PrechargerAudioJoueur();
	if (!bTest) Reglages.Initialiser(this);
	if (UEnhancedInputLocalPlayerSubsystem* S = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
		for (UInputMappingContext* C : Contextes) if (C && !bGasp) S->AddMappingContext(C, 0);
}

void ACasaControleur::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	// voiture : sons et effets de City Sample (CasaSonsVoiture.cpp)
	if (ACasaVoiture* V = Cast<ACasaVoiture>(InPawn))
	{
		if (!V->FindComponentByClass<UCasaSonsVoiture>()) { UCasaSonsVoiture* S = NewObject<UCasaSonsVoiture>(V); S->RegisterComponent(); V->AddInstanceComponent(S); }
		// (2026-11-18, mode P) seul le vehicule conduit porte le stencil 1 : le materiau
		// M_Casa_Ombres_P ne releve donc que ses ombres, pas celles de la ville entiere.
		if (VoitureModeP && VoitureModeP != V) VoitureModeP->StencilModeP(false);
		VoitureModeP = V;
		V->StencilModeP(true);
	}
	else if (VoitureModeP)
	{
		VoitureModeP->StencilModeP(false);
		VoitureModeP = nullptr;
	}
	ACharacter* Ch = Cast<ACharacter>(InPawn);
	if (!Ch) return;
	// GASP (2026-11-13, vidéo « ALS vs GASP ») : le mannequin UEFN est animé par GASP (motion matching, enjambement,
	// escalade) mais caché ; morocco lui est attaché et recopie sa pose par le retargeter RTG_UEFN_Morocco.
	const USkeletalMesh* M = Ch->GetMesh()->GetSkeletalMeshAsset();
	bGasp = M && M->GetName().Contains(TEXT("UEFN"));
	bAliasAvantAzerty = bAliasGaucheAzerty = true;
	if (bGasp)
	{
		if (!Ch->FindComponentByTag<USkeletalMeshComponent>(TEXT("casa_corps")))
		{
			USkeletalMeshComponent* C = NewObject<USkeletalMeshComponent>(Ch, TEXT("CasaCorps"));
			C->ComponentTags.Add(TEXT("casa_corps"));
			// (2026-11-30) morocco_tissu : même morocco + t-shirt séparé en tissu Chaos (tools/tissu) ; -CasaSansTissu : l'ancien
			// (2026-12-01) morocco_peau : morocco_tissu avec peau / cheveux lissés et matériau de peau M_Casa_PeauJoueur
			// (tools/personnage) ; -CasaPersoAvant : morocco_tissu d'avant
			const bool bSansTissu = FParse::Param(FCommandLine::Get(), TEXT("CasaSansTissu"));
			bPersoAvant = FParse::Param(FCommandLine::Get(), TEXT("CasaPersoAvant"));   // (OnPossess passe avant BeginPlay)
			USkeletalMesh* Maillage = (bSansTissu || bPersoAvant) ? nullptr
				: LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Casa/Personnage/MoroccoPeau/morocco_peau.morocco_peau"));
			if (!Maillage && !bSansTissu) Maillage = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Casa/Personnage/MoroccoTissu/morocco_tissu.morocco_tissu"));
			if (!Maillage) Maillage = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/morocco.morocco"));
			C->SetSkeletalMeshAsset(Maillage);
			C->SetupAttachment(Ch->GetMesh());
			// vent léger autour du joueur seulement (point de vent de 8 m qui le suit) : le bas du t-shirt flotte
			if (Maillage && Maillage->GetMeshClothingAssets().Num() > 0 && !FParse::Param(FCommandLine::Get(), TEXT("CasaSansVent")))
			{
				UWindDirectionalSourceComponent* Vent = NewObject<UWindDirectionalSourceComponent>(Ch, TEXT("CasaVentTissu"));
				Vent->bPointWind = true; Vent->Radius = 800.f; Vent->Strength = 1.f; Vent->Speed = 3.f;
				Vent->MinGustAmount = .2f; Vent->MaxGustAmount = .6f;
				Vent->SetupAttachment(Ch->GetRootComponent());
				Vent->SetRelativeLocation(FVector(-400.f, 250.f, 0.f));   // le vent arrive de derrière, à gauche
				Vent->RegisterComponent(); Ch->AddInstanceComponent(Vent);
				UE_LOG(LogTemp, Display, TEXT("[casa] t-shirt en tissu Chaos (%s), vent local"), *Maillage->GetName());
			}
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			// (mode P) le corps visible est morocco, pas le mannequin GASP cache
			C->SetRenderCustomDepth(true);
			C->SetCustomDepthStencilValue(1);
			C->RegisterComponent();
			C->SetAnimInstanceClass(UCasaAnimPersonnage::StaticClass());
			if (UCasaAnimPersonnage* A = Cast<UCasaAnimPersonnage>(C->GetAnimInstance()))
				A->Retargeteur = LoadObject<UIKRetargeter>(nullptr, TEXT("/Game/Casa/Personnage/RTG_UEFN_Morocco.RTG_UEFN_Morocco"));
			Ch->AddInstanceComponent(C);
		}
		// le mannequin reste animé (GASP) mais n'est plus dessiné
		Ch->GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Ch->GetMesh()->SetVisibility(false, false);
		Ch->GetMesh()->SetCastShadow(false);
		if (USkeletalMeshComponent* Visible = Corps(Ch))
			if (Visible != Ch->GetMesh()) Visible->AddTickPrerequisiteComponent(Ch->GetMesh());
		// touches : les contextes du modèle Third Person (IA_Move / IA_Look sur ZQSD et la souris) passaient avant ceux de
		// GASP et consommaient la souris -> on les retire, on met IMC_Sandbox de GASP (la voiture lit les touches directement)
		if (UEnhancedInputLocalPlayerSubsystem* S = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
		{
			for (UInputMappingContext* C : Contextes) if (C) S->RemoveMappingContext(C);
			if (UInputMappingContext* G = LoadObject<UInputMappingContext>(nullptr, TEXT("/Game/Input/IMC_Sandbox.IMC_Sandbox")))
			{
				if (!S->HasMappingContext(G)) S->AddMappingContext(G, 0);
				for (const FEnhancedActionKeyMapping& Mapping : G->GetMappings())
					if (Mapping.Action && Mapping.Action->GetName().Contains(TEXT("Move")))
					{
						if (Mapping.Key == EKeys::Z) bAliasAvantAzerty = false;
						if (Mapping.Key == EKeys::Q) bAliasGaucheAzerty = false;
					}
			}
		}
		UE_LOG(LogTemp, Display, TEXT("[casa] personnage GASP : corps morocco retargeté"));
		return;
	}
	// personnage à pied : animation C++ (animations propres de morocco), vitesse de marche du jeu (3 m/s)
	if (!bGasp)
	{
		Ch->GetMesh()->SetRenderCustomDepth(true);
		Ch->GetMesh()->SetCustomDepthStencilValue(1);
	}
	if (Ch->GetMesh()->GetAnimClass() != UCasaAnimPersonnage::StaticClass()) Ch->GetMesh()->SetAnimInstanceClass(UCasaAnimPersonnage::StaticClass());
	Ch->GetCharacterMovement()->MaxWalkSpeed = 300.f;
}

USkeletalMeshComponent* ACasaControleur::Corps(ACharacter* Ch)
{
	if (!Ch) return nullptr;
	if (USkeletalMeshComponent* C = Ch->FindComponentByTag<USkeletalMeshComponent>(TEXT("casa_corps"))) return C;
	return Ch->GetMesh();
}

bool ACasaControleur::AutoriseRegardLocomotion() const
{
	return Entree == EEntree::Aucune && Banc == EBanc::Aucun && !bVault;
}

void ACasaControleur::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	// -CasaDepart=x,y[,lacet] : téléporte le joueur au sol à ce point dès que le sol est chargé (essai pendant 15 s)
	if (!DepartTxt.IsEmpty())
		if (APawn* P = GetPawn())
		{
			DepartT += DeltaTime;
			TArray<FString> V; DepartTxt.ParseIntoArray(V, TEXT(","));
			if (V.Num() >= 2 && DepartT > .5f)
			{
				const double X = FCString::Atod(*V[0]), Y = FCString::Atod(*V[1]);
				FHitResult H; FCollisionQueryParams Q; Q.AddIgnoredActor(P);
				const bool bSol = GetWorld()->LineTraceSingleByChannel(H, FVector(X, Y, 50000.), FVector(X, Y, -50000.), ECC_Visibility, Q);
				if (bSol || DepartT > 15.f)
				{
					P->SetActorLocation(FVector(X, Y, (bSol ? H.ImpactPoint.Z : 300.) + 120.), false, nullptr, ETeleportType::TeleportPhysics);
					if (V.Num() >= 3) SetControlRotation(FRotator(0.f, FCString::Atof(*V[2]), 0.f));
					UE_LOG(LogTemp, Display, TEXT("[depart] %s (sol %d)"), *DepartTxt, bSol ? 1 : 0);
					DepartTxt.Empty();
				}
			}
		}
	// Maj : courir (7,5 m/s comme dans le jeu)
	// Maj : courir (7,5 m/s comme dans le jeu)
	if (!bTest && Entree == EEntree::Aucune)
		if (ACharacter* Ch = Cast<ACharacter>(GetPawn()))
		{
			if (!bGasp)
			{
				const float VitesseCible = (IsInputKeyDown(EKeys::LeftShift) || IsInputKeyDown(EKeys::Gamepad_LeftThumbstick)) ? 750.f : 300.f;
				Ch->GetCharacterMovement()->MaxWalkSpeed = FMath::FInterpTo(Ch->GetCharacterMovement()->MaxWalkSpeed, VitesseCible, DeltaTime, 7.f);
			}
			// (2026-12-01) GASP : Z = marche, Maj = course, Maj maintenu 1,5 s = sprint (CasaPersonnage.cpp)
			else AllureGasp(Ch, DeltaTime, bEssaiPerso ? AllureTest : -1);
			// clavier AZERTY comme dans le jeu : Z avance, Q à gauche (S et D sont déjà dans IMC_Default)
			const FRotator Cap(0.f, GetControlRotation().Yaw, 0.f);
			if (bAliasAvantAzerty && IsInputKeyDown(EKeys::Z)) Ch->AddMovementInput(FRotationMatrix(Cap).GetUnitAxis(EAxis::X), 1.f);
			if (bAliasGaucheAzerty && IsInputKeyDown(EKeys::Q)) Ch->AddMovementInput(FRotationMatrix(Cap).GetUnitAxis(EAxis::Y), -1.f);

			// (2026-11-28) Bruitages de pas (Foley MetaSounds) par distance de foulee + atterrissage
			const UCharacterMovementComponent* CMC = Ch->GetCharacterMovement();
			const bool bEnAir = CMC && CMC->IsFalling();
			if (bEnAir) TempsEnAir += DeltaTime; else TempsEnAir = 0.f;
			const FVector Pos = Ch->GetActorLocation();
			if (!bEnAir && bEtaitEnAir)
			{
				if (SonAtterrissage)
					UGameplayStatics::PlaySoundAtLocation(this, SonAtterrissage, Pos - FVector(0, 0, 80.f), 0.75f, FMath::FRandRange(0.92f, 1.08f));
				if (bAttenteRouladeSaut)
				{
					bAttenteRouladeSaut = false;
					if (AnimRoulade) DemarrerAction(AnimRoulade, 1.28f, 2.30f, 1.35f, true, true);
				}
			}
			bEtaitEnAir = bEnAir;
			if (!bEnAir && !DernierPosPas.IsZero())
			{
				const float d = FVector::Dist2D(Pos, DernierPosPas);
				if (d < 250.f) DistancePas += d;
				const float Vit = Ch->GetVelocity().Size2D();
				const bool bCourt = Vit > 360.f;
				const float Foulee = bCourt ? 135.f : 92.f;
				if (DistancePas >= Foulee && Vit > 45.f)
				{
					DistancePas = 0.f;
					// (2026-11-30, Sleeping Dogs V8 Lot P1) Bruits de pas contextuels (surface + flaques pluie + metal/rails)
					if (!AmbiancePas.IsValid())
						for (TActorIterator<ACasaAmbiance> It(GetWorld()); It; ++It) { AmbiancePas = *It; break; }
					const bool bPluie = AmbiancePas.IsValid() && AmbiancePas->EstPluieActive();
					FHitResult HSol; FCollisionQueryParams QSol(NAME_None, false, Ch);
					const bool bSol = GetWorld()->LineTraceSingleByChannel(HSol, Pos, Pos - FVector(0, 0, 140.f), ECC_Visibility, QSol);
					FString NomSurf;
					if (bSol)
					{
						if (HSol.GetComponent())
						{
							NomSurf = HSol.GetComponent()->GetName();
							if (UMaterialInterface* Mat = HSol.GetComponent()->GetMaterial(0)) NomSurf += TEXT(" ") + Mat->GetName();
						}
						if (HSol.GetActor()) NomSurf += TEXT(" ") + HSol.GetActor()->GetName();
					}
					const bool bMetal = NomSurf.Contains(TEXT("Tram")) || NomSurf.Contains(TEXT("Rail")) || NomSurf.Contains(TEXT("Metal"))
						|| NomSurf.Contains(TEXT("Plaque")) || NomSurf.Contains(TEXT("Caniveau")) || NomSurf.Contains(TEXT("Grille"));
					const bool bSouple = NomSurf.Contains(TEXT("Sable")) || NomSurf.Contains(TEXT("Plage")) || NomSurf.Contains(TEXT("Gazon"));
					const FVector PosPied = bSol ? FVector(HSol.ImpactPoint) : (Pos - FVector(0, 0, 85.f));
					USoundBase* SonPas = (bCourt && SonPasCourse) ? SonPasCourse.Get() : SonPasMarche.Get();
					if (SonPas)
					{
						const float VolBase = (bCourt ? 0.55f : 0.38f) * (bSouple ? 0.72f : 1.f);
						const float PitchBase = bSouple ? FMath::FRandRange(0.82f, 0.94f) : FMath::FRandRange(0.92f, 1.08f);
						UGameplayStatics::PlaySoundAtLocation(this, SonPas, PosPied, VolBase, PitchBase);
					}
					if (bPluie && !bSouple && SonPasFlaque)
						UGameplayStatics::PlaySoundAtLocation(this, SonPasFlaque, PosPied, bCourt ? 0.44f : 0.28f, FMath::FRandRange(0.88f, 1.16f));
					if (bMetal && SonPasMetal)
						UGameplayStatics::PlaySoundAtLocation(this, SonPasMetal, PosPied, bCourt ? 0.36f : 0.22f, FMath::FRandRange(0.92f, 1.10f));
				}
			}
			DernierPosPas = Pos;
		}
	if (bTest) Essai();
	if (Tour.Num()) PasTour();
	Reglages.Touches(this);
	PasEntree(DeltaTime);
	// (2026-11-30, Sleeping Dogs V9 Lot P2) Suivi porte apres bail-out + reprise friction roulade + parkour vault
	if (TempsPorteSaut > 0.f)
	{
		TempsPorteSaut -= DeltaTime;
		if (TempsPorteSaut <= 0.f && VoitureSautee.IsValid())
		{
			VoitureSautee->OuvrirPorte(0.f);
			VoitureSautee->bArret = false;
			VoitureSautee.Reset();
		}
	}
	if (TempsRouladeSaut > 0.f)
	{
		TempsRouladeSaut -= DeltaTime;
		if (TempsRouladeSaut <= 0.f)
			if (ACharacter* ChS = Cast<ACharacter>(GetPawn()))
				if (UCharacterMovementComponent* CMC = ChS->GetCharacterMovement()) CMC->GroundFriction = 8.f;
	}
	const bool bEnVault = PasVault(DeltaTime);
	const bool bContreFait = PasCombat(DeltaTime);
    if (Entree == EEntree::Aucune)
    {
        if (ACasaVoiture* V = Cast<ACasaVoiture>(GetPawn())) ConducteurCS(V, true, DeltaTime);
        else if (ACharacter* ChCam = Cast<ACharacter>(GetPawn())) { MajCameraPied(ChCam, DeltaTime); MajMainsMur(ChCam, DeltaTime); }
    }
	if (bEssaiPerso) EssaiPerso(DeltaTime);
	PasBanc(DeltaTime);
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestBanc"))) EssaiBanc(DeltaTime);
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestPietons"))) EssaiPietons(DeltaTime);
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestCombat"))) EssaiCombat(DeltaTime);
	// (2026-11-28) Prompts contextuels rendus proprement par ACasaProjectionHUD (plus de texte jaune debug)
	PromptHUD.Empty();
	if (!Tour.Num() && !bEnVault && Entree == EEntree::Aucune && Cast<ACharacter>(GetPawn()))
	{
		ACharacter* ChP = Cast<ACharacter>(GetPawn());
		FTransform B;
		FVector VSom, VArr;
		const bool bPeutVault = (Banc == EBanc::Aucun) && DetecterVault(ChP, VSom, VArr);
		const bool bAvance = IsInputKeyDown(EKeys::Z) || IsInputKeyDown(EKeys::W) || IsInputKeyDown(EKeys::Up);
		const bool bEspace = IsInputKeyDown(EKeys::SpaceBar) || IsInputKeyDown(EKeys::Gamepad_FaceButton_Bottom);
		const bool bShift = IsInputKeyDown(EKeys::LeftShift) || IsInputKeyDown(EKeys::RightShift);
		// (2026-11-30, P2 v2) Declenche sur Maj+Espace OU Espace en courant vers l'obstacle (resout conflit GASP IA_Jump)
		const bool bAppuiVault = bEspace && (bShift || bAvance);
		if (bPeutVault && bAppuiVault && !bToucheVault) DemarrerVault(ChP, VSom, VArr);
		bToucheVault = bEspace;
		if (!ACasaPietons::AttaquantEnTelegraphie())
		{
			if (Banc == EBanc::Aucun && bGasp && BancProche(B, 200.f)) PromptHUD = TEXT("[E] S'asseoir");
			else if (VoitureProche(600.f)) PromptHUD = TEXT("[F] Conduire");
			else if (bPeutVault) PromptHUD = TEXT("[Maj+Espace] Franchir");
		}
	}
	else bToucheVault = false;
	// (2026-11-28) klaxon precharge en async (zero LoadObject synchrone dans PlayerTick)
	if (ACasaVoiture* VK = Cast<ACasaVoiture>(GetPawn()); VK && Entree == EEntree::Aucune && (IsInputKeyDown(EKeys::H) || IsInputKeyDown(EKeys::Gamepad_LeftShoulder)))
	{
		if ((!Klaxon || !Klaxon->IsPlaying()) && SonKlaxon)
			Klaxon = UGameplayStatics::SpawnSoundAttached(SonKlaxon, VK->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, 1.f);
		ACasaPietons::KlaxonPos = VK->GetActorLocation(); ACasaPietons::KlaxonTemps = GetWorld()->GetTimeSeconds();
	}
	else if (Klaxon && Klaxon->IsPlaying()) Klaxon->FadeOut(0.08f, 0.f);
	const bool Appui = IsInputKeyDown(EKeys::F) || IsInputKeyDown(EKeys::E) || IsInputKeyDown(EKeys::Gamepad_FaceButton_Top);
	if (Appui && !bAppuye && !bContreFait) Basculer();
	bAppuye = Appui;
}

void ACasaControleur::PrechargerAudioJoueur()
{
	TArray<FSoftObjectPath> Chemins = {
		FSoftObjectPath(TEXT("/Game/Audio/SoundWaves/Ambient/Horns/VEH_SEDAN_Horn_A_001.VEH_SEDAN_Horn_A_001")),
		FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Walk.MSS_FoleySound_Walk")),
		FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Run.MSS_FoleySound_Run")),
		FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Land.MSS_FoleySound_Land")),
		FSoftObjectPath(TEXT("/Game/Casa/Audio/SFX/S_Casa_PasFlaque.S_Casa_PasFlaque")),
		FSoftObjectPath(TEXT("/Game/Casa/Audio/SFX/S_Casa_PasMetal.S_Casa_PasMetal")),
		FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Punch.MSS_FoleySound_Punch")),
		FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Kick.MSS_FoleySound_Kick")),
		FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Scuff.MSS_FoleySound_Scuff")),
		// (2026-11-30, V10.1) Animations mocap combat / esquive / parkour retargetees sur morocco (async)
		FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_Attack_01_Morocco.MM_Attack_01_Morocco")),
		FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_Attack_02_Morocco.MM_Attack_02_Morocco")),
		FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_Attack_03_Morocco.MM_Attack_03_Morocco")),
		FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_ChargedAttack_Morocco.MM_ChargedAttack_Morocco")),
		FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_Dash_Morocco.MM_Dash_Morocco")),
		FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_HitReact_Front_Lgt_01_Morocco.MM_HitReact_Front_Lgt_01_Morocco")),
		FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/M_Neutral_Traversal_Vault_1_0_run_F_Lfoot_Morocco.M_Neutral_Traversal_Vault_1_0_run_F_Lfoot_Morocco")),
		FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/M_Neutral_Traversal_Hurdle_1_0_run_F_Lfoot_Morocco.M_Neutral_Traversal_Hurdle_1_0_run_F_Lfoot_Morocco")),
		FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/M_Neutral_Jump_F_Land_Roll_Lfoot_Morocco.M_Neutral_Jump_F_Land_Roll_Lfoot_Morocco")),
	};
	UAssetManager::GetStreamableManager().RequestAsyncLoad(Chemins, FStreamableDelegate::CreateUObject(this, &ACasaControleur::AudioJoueurCharge));
}

void ACasaControleur::AudioJoueurCharge()
{
	SonKlaxon = Cast<USoundBase>(FSoftObjectPath(TEXT("/Game/Audio/SoundWaves/Ambient/Horns/VEH_SEDAN_Horn_A_001.VEH_SEDAN_Horn_A_001")).ResolveObject());
	SonPasMarche = Cast<USoundBase>(FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Walk.MSS_FoleySound_Walk")).ResolveObject());
	SonPasCourse = Cast<USoundBase>(FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Run.MSS_FoleySound_Run")).ResolveObject());
	SonAtterrissage = Cast<USoundBase>(FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Land.MSS_FoleySound_Land")).ResolveObject());
	SonPasFlaque = Cast<USoundBase>(FSoftObjectPath(TEXT("/Game/Casa/Audio/SFX/S_Casa_PasFlaque.S_Casa_PasFlaque")).ResolveObject());
	SonPasMetal = Cast<USoundBase>(FSoftObjectPath(TEXT("/Game/Casa/Audio/SFX/S_Casa_PasMetal.S_Casa_PasMetal")).ResolveObject());
	SonCoupPoing = Cast<USoundBase>(FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Punch.MSS_FoleySound_Punch")).ResolveObject());
	SonCoupPied = Cast<USoundBase>(FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Kick.MSS_FoleySound_Kick")).ResolveObject());
	SonEsquive = Cast<USoundBase>(FSoftObjectPath(TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Scuff.MSS_FoleySound_Scuff")).ResolveObject());
	AnimAttaque[0] = Cast<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_Attack_01_Morocco.MM_Attack_01_Morocco")).ResolveObject());
	AnimAttaque[1] = Cast<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_Attack_02_Morocco.MM_Attack_02_Morocco")).ResolveObject());
	AnimAttaque[2] = Cast<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_Attack_03_Morocco.MM_Attack_03_Morocco")).ResolveObject());
	AnimContre = Cast<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_ChargedAttack_Morocco.MM_ChargedAttack_Morocco")).ResolveObject());
	AnimEsquive = Cast<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_Dash_Morocco.MM_Dash_Morocco")).ResolveObject());
	AnimDegat = Cast<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/MM_HitReact_Front_Lgt_01_Morocco.MM_HitReact_Front_Lgt_01_Morocco")).ResolveObject());
	AnimVault = Cast<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/M_Neutral_Traversal_Vault_1_0_run_F_Lfoot_Morocco.M_Neutral_Traversal_Vault_1_0_run_F_Lfoot_Morocco")).ResolveObject());
	AnimHurdle = Cast<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/M_Neutral_Traversal_Hurdle_1_0_run_F_Lfoot_Morocco.M_Neutral_Traversal_Hurdle_1_0_run_F_Lfoot_Morocco")).ResolveObject());
	AnimRoulade = Cast<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Casa/Personnage/AnimsCombat/M_Neutral_Jump_F_Land_Roll_Lfoot_Morocco.M_Neutral_Jump_F_Land_Roll_Lfoot_Morocco")).ResolveObject());
	UE_LOG(LogTemp, Display, TEXT("[optimisation] audio joueur async : klaxon=%d walk=%d run=%d land=%d flaque=%d metal=%d punch=%d kick=%d scuff=%d | anims atk=%d/%d/%d ctr=%d esq=%d deg=%d vlt=%d hrd=%d rol=%d"),
		SonKlaxon != nullptr, SonPasMarche != nullptr, SonPasCourse != nullptr, SonAtterrissage != nullptr, SonPasFlaque != nullptr, SonPasMetal != nullptr,
		SonCoupPoing != nullptr, SonCoupPied != nullptr, SonEsquive != nullptr,
		AnimAttaque[0] != nullptr, AnimAttaque[1] != nullptr, AnimAttaque[2] != nullptr, AnimContre != nullptr,
		AnimEsquive != nullptr, AnimDegat != nullptr, AnimVault != nullptr, AnimHurdle != nullptr, AnimRoulade != nullptr);
}

namespace
{
	float Doux(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3.f - 2.f * T); }
	// vehicleEntry.js curve : courbe d'Hermite monotone par clés (t, valeur)
	float Courbe(float T, std::initializer_list<FVector2f> Cles)
	{
		const TArray<FVector2f> K(Cles);
		if (T <= K[0].X) return K[0].Y;
		TArray<float> Pentes; for (int32 i = 0; i + 1 < K.Num(); ++i) Pentes.Add((K[i + 1].Y - K[i].Y) / (K[i + 1].X - K[i].X));
		auto Tangente = [&](int32 i) -> float
		{
			if (i == 0 || i == K.Num() - 1) return 0.f;
			const float A = Pentes[i - 1], B = Pentes[i];
			if (A * B <= 0.f) return 0.f;
			const float H0 = K[i].X - K[i - 1].X, H1 = K[i + 1].X - K[i].X, W0 = 2 * H1 + H0, W1 = H1 + 2 * H0;
			return (W0 + W1) / (W0 / A + W1 / B);
		};
		for (int32 i = 0; i < Pentes.Num(); ++i)
		{
			if (T > K[i + 1].X) continue;
			const float H = K[i + 1].X - K[i].X, U = (T - K[i].X) / H;
			return (2 * U * U * U - 3 * U * U + 1) * K[i].Y + (U * U * U - 2 * U * U + U) * H * Tangente(i) + (-2 * U * U * U + 3 * U * U) * K[i + 1].Y + (U * U * U - U * U) * H * Tangente(i + 1);
		}
		return K.Last().Y;
	}
	float Amortir(float De, float Vers, float Taux, float Dt) { return De + FMath::FindDeltaAngleDegrees(De, Vers) * (1.f - FMath::Exp(-Taux * Dt)); }
	FVector DirLacet(float Lacet) { return FRotator(0.f, Lacet, 0.f).Vector(); }
	FVector GaucheLacet(float Lacet) { return -FRotationMatrix(FRotator(0.f, Lacet, 0.f)).GetUnitAxis(EAxis::Y); }
}

// Repère de la voiture comme dans le jeu (vehicleEntryPath.js) : x latéral vers la portière du conducteur (gauche),
// y hauteur au-dessus du sol, z vers l'avant, en mètres, depuis le centre au sol. Dimensions de la S600 (voiture_squelette.py).
struct FCasaRepereVoiture
{
	FTransform Caisse; float Cote = 1.f;
	// dimensions de la fiche de la voiture (2026-11-13, base modulaire ; S600 : 1,047 / 2,525 / 1,51 / -0,164 / -0,21)
	float W = 1.047f, L = 2.525f, Toit = 1.51f, Cx = -0.164f, Sol = -0.21f;
	FCasaRepereVoiture() {}
	explicit FCasaRepereVoiture(const ACasaVoiture* V)
	{
		if (!V) return;
		Caisse = V->GetMesh()->GetComponentTransform();
		W = V->Fiche.W; L = V->Fiche.L; Toit = V->Fiche.Toit; Cx = V->Fiche.Cx; Sol = V->Fiche.Sol;
	}
	FVector Point(const FVector& Q) const { return Caisse.TransformPosition(FVector((Cx + Q.Z) * 100.f, -Q.X * 100.f, (Sol + Q.Y) * 100.f)); }
	FVector Local(const FVector& P) const { const FVector M = Caisse.InverseTransformPosition(P); return FVector(-M.Y / 100.f, M.Z / 100.f - Sol, M.X / 100.f - Cx); }
	FVector Q(float X, float Y, float Z) const { return FVector(X * Cote, Y, Z); }   // point du côté de la sortie
	float SolZ() const { return Point(FVector::ZeroVector).Z; }
	FVector Charniere() const { return FVector(W * .93f, Toit * .47f, L * .29f); }
	FVector Poignee() const { return Q(W * .99f, Toit * .72f, -L * .09f); }
	FVector Debout() const { return Q(W + .46f, 0.f, -L * .09f - .20f); }
	FVector Siege() const { return Q(W * .43f, FMath::Clamp(Toit - .90f, .28f, .60f), -L * .08f); }
	FVector Volant() const { return Q(W * .43f, Toit * .68f, -L * .08f + .42f); }
	float Bas() const { return Toit * .23f; }
	float Avant() const { return L * .29f; }
	FVector Tirette() const { return Q(W * .77f, Toit * .51f + .0325f, (-L * .20f + L * .29f) / 2.f + .15f); }
};

ACasaVoiture* ACasaControleur::VoitureProche(float Rayon) const
{
	const APawn* P = GetPawn();
	if (!P) return nullptr;
	ACasaVoiture* Proche = nullptr; float Meilleur = Rayon;
	for (TActorIterator<ACasaVoiture> It(GetWorld()); It; ++It)
	{
		const float D = FVector::Dist(It->GetActorLocation(), P->GetActorLocation());
		if (D < Meilleur) { Meilleur = D; Proche = *It; }
	}
	return Proche;
}

void ACasaControleur::Basculer()
{
	APawn* Actuel = GetPawn();
	if (!Actuel) return;
	if (Entree == EEntree::Approche) { FinEntree(false); return; }   // F pendant l'approche : annulée
	if (Entree != EEntree::Aucune) return;
	if (!Cast<ACasaVoiture>(Actuel) && ToucheBanc()) return;   // banc tout près : s'asseoir / se lever (CasaBanc.cpp)
	if (Cast<ACasaVoiture>(Actuel)) { CommencerSortie(); return; }
	ACasaVoiture* V = VoitureProche(800.f);
	// (2026-11-13, base modulaire) pas de voiture du joueur tout près : on prend une voiture de la circulation (toute
	// voiture qui a sa fiche), remplacée sur place par une ACasaVoiture de ce modèle
	if (!V || FVector::Dist(V->GetActorLocation(), Actuel->GetActorLocation()) > 450.f)
		for (TActorIterator<ACasaCirculation> It(GetWorld()); It; ++It)
		{
			FString Modele; FTransform T; float SolZ = 0.f; FLinearColor Couleur;
			if (!It->Prendre(Actuel->GetActorLocation(), 500.f, Modele, T, SolZ, Couleur)) continue;
			const FCasaFicheVoiture& F = FCasaFicheVoiture::Charger(Modele);
			T.SetLocation(T.GetLocation() + FVector(0.f, 0.f, -F.SolCm() + 8.f));   // bas des roues sur le sol
			if (ACasaVoiture* N = ACasaVoiture::Creer(GetWorld(), Modele, T, &Couleur)) V = N;   // même couleur
			break;
		}
	if (V) CommencerEntree(V);
}

void ACasaControleur::CommencerEntree(ACasaVoiture* V)
{
	ACharacter* Ch = Cast<ACharacter>(GetPawn());
	if (!Ch || !V || V->GetVelocity().Size() > 120.f) return;
	Pieton = Ch; VoitureEntree = V;
	Entree = EEntree::Approche; TempsEntree = 0.f; CoteSortie = 1; IndexChemin = 0;
	// chemin : directement à la portière, ou par le coin avant / arrière gauche si on est de l'autre côté
	FCasaRepereVoiture R(V);
	const FVector Moi = R.Local(Ch->GetActorLocation());
	Chemin.Reset();
	if (Moi.X < R.W + 0.3f)
	{
		const float Hw = R.W + 0.34f + 0.06f, Hl = R.L + 0.34f + 0.06f, Sz = Moi.Z >= 0.f ? 1.f : -1.f;
		if (Moi.X < -R.W) Chemin.Add(FVector(-Hw, 0.f, Sz * Hl));
		Chemin.Add(FVector(Hw, 0.f, Sz * Hl));
	}
	Chemin.Add(R.Debout());
	// City Sample : on marche jusqu'au début de l'animation d'Epic ; si la portière conducteur est bloquée
	// par un obstacle (mur, bus, autre voiture), on bascule automatiquement sur l'entrée côté passager (Sleeping Dogs V7).
	if (AnimsCS())
	{
		const float Demi = Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		auto LibreEntree = [&](int32 C) -> bool
		{
			FCasaRepereVoiture R2 = R; R2.Cote = float(C);
			FCollisionQueryParams Q(NAME_None, false, V); Q.AddIgnoredActor(Ch);
			for (int32 i = 0; i <= 6; ++i)
			{
				const FVector P = R2.Point(FVector((R2.W + .42f + .46f * i / 6.f) * C, 0.f, R2.Siege().Z - .15f)) + FVector(0, 0, Demi + 5.f);
				if (GetWorld()->OverlapAnyTestByChannel(P, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(28.f, Demi - 10.f), Q)) return false;
			}
			return true;
		};
		const bool bConducteurLibre = LibreEntree(1);
		const bool bPassager = !bConducteurLibre && LibreEntree(-1);
		if (bPassager)
		{
			Chemin.Reset();
			CoteSortie = -1;
			if (Moi.X > -(R.W + 0.3f))
			{
				const float Hw = R.W + 0.40f, Hl = R.L + 0.40f, Sz = Moi.Z >= 0.f ? 1.f : -1.f;
				if (Moi.X > R.W) Chemin.Add(FVector(Hw, 0.f, Sz * Hl));
				Chemin.Add(FVector(-Hw, 0.f, Sz * Hl));
			}
			UE_LOG(LogTemp, Display, TEXT("[entree] portiere conducteur bloquee -> bascule entree cote passager"));
		}
		const FVector D = R.Local(DepartCS(V, bPassager));
		if (bPassager) Chemin.Add(D); else Chemin.Last() = D;
	}
	SetIgnoreMoveInput(true);
}

void ACasaControleur::CommencerSortie()
{
	ACasaVoiture* V = Cast<ACasaVoiture>(GetPawn());
	if (!V || !Pieton) return;
	// (2026-11-30, Sleeping Dogs V9 Lot P2) Saut en marche (bail-out) au-dessus de ~18 km/h
	if (V->GetVelocity().Size() > 500.f)
	{
		ExecuterSautVehicule(V);
		return;
	}
	VoitureEntree = V;
	V->bArret = true;
	Entree = EEntree::Arret; TempsEntree = 0.f;
}

void ACasaControleur::ExecuterSautVehicule(ACasaVoiture* V)
{
	ACharacter* Ch = Cast<ACharacter>(Pieton);
	if (!V || !Ch || !GetWorld()) return;
	const float Demi = Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FCasaRepereVoiture R(V);
	auto LibreSaut = [&](int32 C) -> bool
	{
		FCasaRepereVoiture R2 = R; R2.Cote = float(C);
		FCollisionQueryParams Q(NAME_None, false, V); Q.AddIgnoredActor(Ch);
		const FVector P = R2.Point(FVector((R2.W + 0.95f) * C, 0.f, R2.Siege().Z)) + FVector(0, 0, Demi + 10.f);
		return !GetWorld()->OverlapAnyTestByChannel(P, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(32.f, Demi - 10.f), Q);
	};
	const int32 Cote = LibreSaut(1) ? 1 : (LibreSaut(-1) ? -1 : 1);
	const FVector VelVeh = V->GetVelocity();
	const FVector SortieExt = (-V->GetActorRightVector()) * float(Cote);
	const FVector PosSaut = R.Point(FVector((R.W + 0.95f) * Cote, 0.f, R.Siege().Z)) + FVector(0, 0, Demi + 14.f);

	ConducteurCS(V, false, 0.f);
	if (Cote > 0) V->OuvrirPorte(0.95f);
	if (UCasaSonsVoiture* SV = V->FindComponentByClass<UCasaSonsVoiture>()) SV->Portiere(V, true);
	V->bArret = true; // Frein a main bloque -> traces de gomme comme Sleeping Dogs
	VoitureSautee = V;
	TempsPorteSaut = 2.6f;

	LibererCorpsCS(Ch);
	Ch->SetActorLocationAndRotation(PosSaut, FRotator(0.f, V->GetActorRotation().Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	Ch->SetActorHiddenInGame(false);
	if (USkeletalMeshComponent* Cp = Corps(Ch)) Cp->SetVisibility(true);
	Ch->SetActorEnableCollision(true);
	if (UCharacterMovementComponent* CMC = Ch->GetCharacterMovement())
	{
		CMC->SetMovementMode(MOVE_Walking);
		CMC->GroundFriction = 1.6f; // glissade / roulade courte amortie
	}
	AActor* Avant = GetViewTarget();
	Possess(Ch);
	SetViewTarget(Avant);
	SetViewTargetWithBlend(Ch, 0.45f, VTBlend_EaseInOut, 2.f);
	const FVector ImpulsionSaut = VelVeh * 0.52f + SortieExt * 380.f + FVector(0.f, 0.f, 210.f);
	Ch->LaunchCharacter(ImpulsionSaut, true, true);
	TempsRouladeSaut = 0.95f;
	bAttenteRouladeSaut = true;
	if (SonAtterrissage)
		UGameplayStatics::PlaySoundAtLocation(this, SonAtterrissage, PosSaut, 0.80f, FMath::FRandRange(0.90f, 1.05f));
	UE_LOG(LogTemp, Display, TEXT("[conduite] bail-out vitesse=%.1f km/h cote=%d"), VelVeh.Size() * 0.036f, Cote);
}

bool ACasaControleur::DetecterVault(ACharacter* Ch, FVector& OutSommet, FVector& OutArrivee) const
{
	if (!Ch || !GetWorld()) return false;
	const UCharacterMovementComponent* CMC = Ch->GetCharacterMovement();
	// (2026-11-30, P2 v2) Autorise jusqu'a 0,25 s apres debut de saut car GASP IA_Jump passe IsFalling=true avant PlayerTick
	if (!CMC || TempsEnAir > 0.25f) return false;
	const float Demi = Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Pieds = Ch->GetActorLocation() - FVector(0.f, 0.f, Demi);
	// Direction : axe camera horizontal (ce que regarde le joueur), secours orientation personnage
	FVector Fwd = FRotator(0.f, GetControlRotation().Yaw, 0.f).Vector().GetSafeNormal2D();
	if (Fwd.IsNearlyZero()) Fwd = Ch->GetActorForwardVector().GetSafeNormal2D();
	if (Fwd.IsNearlyZero()) return false;

	FCollisionQueryParams Q(NAME_None, false, Ch);
	// Sonde sphere 22 cm depuis 20 cm en arriere jusqu'a 130 cm devant : capte barres fines, murets, jardinieres meme colle au mur
	FHitResult HBas, HHaut;
	const FVector DepBas = Pieds - Fwd * 20.f + FVector(0.f, 0.f, 52.f);
	const bool bBas = GetWorld()->SweepSingleByChannel(HBas, DepBas, DepBas + Fwd * 145.f, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(22.f), Q);
	if (!bBas || Cast<ACharacter>(HBas.GetActor()) || Cast<ACasaVoiture>(HBas.GetActor())) return false;

	// Verifier que le haut (au-dessus de 168 cm) est degage
	const FVector DepHaut = Pieds + FVector(0.f, 0.f, 168.f);
	const bool bHaut = GetWorld()->SweepSingleByChannel(HHaut, DepHaut, DepHaut + Fwd * 135.f, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(18.f), Q);
	if (bHaut) return false;

	// Mesurer la crete de l'obstacle sur 2 profondeurs (20 cm et 45 cm)
	FHitResult HCrete;
	bool bCrete = false;
	for (float Prof : { 20.f, 45.f })
	{
		const FVector PtC = FVector(HBas.ImpactPoint.X, HBas.ImpactPoint.Y, Pieds.Z) + Fwd * Prof;
		if (GetWorld()->LineTraceSingleByChannel(HCrete, PtC + FVector(0.f, 0.f, 175.f), PtC + FVector(0.f, 0.f, 15.f), ECC_Visibility, Q))
		{
			bCrete = true;
			break;
		}
	}
	if (!bCrete) return false;
	const float HautObs = HCrete.ImpactPoint.Z - Pieds.Z;
	if (HautObs < 35.f || HautObs > 152.f) return false;

	// Chercher une reception propre de l'autre cote (95 / 135 / 175 cm) OU monter sur la plateforme (55 cm) si mur large
	const float Distances[] = { 95.f, 135.f, 175.f, 55.f };
	for (float DistDest : Distances)
	{
		FHitResult HAtterr;
		const FVector PtDest = FVector(HBas.ImpactPoint.X, HBas.ImpactPoint.Y, Pieds.Z) + Fwd * DistDest;
		if (!GetWorld()->LineTraceSingleByChannel(HAtterr, PtDest + FVector(0.f, 0.f, 195.f), PtDest - FVector(0.f, 0.f, 220.f), ECC_Visibility, Q)) continue;
		if (HAtterr.ImpactNormal.Z < 0.70f) continue;
		const FVector CentreDest = HAtterr.ImpactPoint + FVector(0.f, 0.f, Demi + 6.f);
		if (GetWorld()->OverlapAnyTestByChannel(CentreDest, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(26.f, Demi - 12.f), Q)) continue;
		OutSommet = FVector(HCrete.ImpactPoint.X, HCrete.ImpactPoint.Y, FMath::Max(HCrete.ImpactPoint.Z, HAtterr.ImpactPoint.Z) + Demi + 16.f);
		OutArrivee = CentreDest;
		return true;
	}
	return false;
}

void ACasaControleur::DemarrerVault(ACharacter* Ch, const FVector& Sommet, const FVector& Arrivee)
{
	if (!Ch) return;
	ArreterAction(Ch);
	Ch->StopJumping();
	bVault = true;
	TempsVault = 0.f;
	TempsEnAir = 0.f;
	DureeVault = 0.54f;
	VaultDepart = Ch->GetActorLocation();
	VaultSommet = Sommet;
	VaultArrivee = Arrivee;
	bVaultHaut = (Sommet.Z - VaultDepart.Z) > 90.f;
	VaultDir = (Arrivee - VaultDepart).GetSafeNormal2D();
	if (VaultDir.IsNearlyZero()) VaultDir = Ch->GetActorForwardVector().GetSafeNormal2D();
	if (UCharacterMovementComponent* CMC = Ch->GetCharacterMovement())
	{
		CMC->StopMovementImmediately();
		CMC->SetMovementMode(MOVE_Flying);
	}
	Ch->SetActorEnableCollision(false);
	SetIgnoreMoveInput(true);
	if (SonPasCourse)
		UGameplayStatics::PlaySoundAtLocation(this, SonPasCourse, VaultDepart, 0.65f, 1.12f);
	UE_LOG(LogTemp, Display, TEXT("[parkour] vault mocap declenche de %s vers %s"), *VaultDepart.ToString(), *VaultArrivee.ToString());
}

bool ACasaControleur::PasVault(float Dt)
{
	if (!bVault) return false;
	ACharacter* Ch = Cast<ACharacter>(GetPawn());
	if (!Ch) { bVault = false; SetIgnoreMoveInput(false); return false; }
	TempsVault += FMath::Clamp(Dt, 0.f, 0.05f);
	const float T = FMath::Clamp(TempsVault / DureeVault, 0.f, 1.f);
	const float U = T * T * (3.f - 2.f * T);
	// Courbe de Bezier quadratique fluide + vraie animation GASP Vault/Hurdle synchronisee
	const FVector A = FMath::Lerp(VaultDepart, VaultSommet, U);
	const FVector B = FMath::Lerp(VaultSommet, VaultArrivee, U);
	const FVector Pos = FMath::Lerp(A, B, U);
	Ch->SetActorLocationAndRotation(Pos, FRotator(0.f, VaultDir.Rotation().Yaw, 0.f));
	if (UCasaAnimPersonnage* Anim = Cast<UCasaAnimPersonnage>(Corps(Ch)->GetAnimInstance()))
	{
		UAnimSequence* SeqV = bVaultHaut ? (AnimVault ? AnimVault.Get() : AnimHurdle.Get()) : (AnimHurdle ? AnimHurdle.Get() : AnimVault.Get());
		if (SeqV)
		{
			const float T0 = (SeqV == AnimVault) ? 0.55f : 0.36f;
			const float T1 = (SeqV == AnimVault) ? 1.55f : 1.32f;
			const float PoidsV = FMath::SmoothStep(0.f, 0.14f, T) * (1.f - FMath::SmoothStep(0.82f, 1.f, T));
			Anim->ActionSequence = SeqV;
			Anim->ActionTemps = FMath::Lerp(T0, T1, T);
			Anim->ActionPoids = PoidsV;
			Anim->bActionGarderHipsZ = true;
		}
	}
	if (T >= 1.f)
	{
		bVault = false;
		if (UCasaAnimPersonnage* Anim = Cast<UCasaAnimPersonnage>(Corps(Ch)->GetAnimInstance()))
		{
			Anim->ActionSequence = nullptr;
			Anim->ActionPoids = 0.f;
		}
		Ch->SetActorEnableCollision(true);
		if (UCharacterMovementComponent* CMC = Ch->GetCharacterMovement())
		{
			CMC->SetMovementMode(MOVE_Walking);
			CMC->Velocity = VaultDir * 390.f; // conserve l'elan fluide a la reception
		}
		SetIgnoreMoveInput(false);
		if (SonAtterrissage)
			UGameplayStatics::PlaySoundAtLocation(this, SonAtterrissage, VaultArrivee - FVector(0, 0, 80.f), 0.60f, FMath::FRandRange(0.96f, 1.08f));
	}
	return true;
}

void ACasaControleur::DemarrerAction(UAnimSequence* Seq, float Debut, float Fin, float Vitesse, bool bGarderHipsZ, bool bBloquerDeplacement)
{
	if (!Seq) return;
	const float MaxLen = FMath::Max(0.1f, (float)Seq->GetPlayLength() - 0.01f);
	ActionCourante = Seq;
	ActionDebut = FMath::Clamp(Debut, 0.f, MaxLen);
	ActionFin = FMath::Clamp(Fin, ActionDebut + 0.05f, MaxLen);
	ActionTemps = ActionDebut;
	ActionVitesse = FMath::Max(0.25f, Vitesse);
	ActionEcoule = 0.f;
	ActionDuree = (ActionFin - ActionDebut) / ActionVitesse;
	bActionHipsZ = bGarderHipsZ;
	if (bBloquerDeplacement && !bBlocageMoveCombat)
	{
		bBlocageMoveCombat = true;
		SetIgnoreMoveInput(true);
	}
	else if (!bBloquerDeplacement && bBlocageMoveCombat)
	{
		bBlocageMoveCombat = false;
		SetIgnoreMoveInput(false);
	}
}

void ACasaControleur::ArreterAction(ACharacter* Ch)
{
	ActionCourante = nullptr;
	ActionEcoule = 0.f;
	ActionDuree = 0.f;
	bImpactEnAttente = false;
	TempsEsquive = 0.f;
	TempsAvanceAttaque = 0.f;
	TempsReculDegat = 0.f;
	if (bBlocageMoveCombat)
	{
		bBlocageMoveCombat = false;
		SetIgnoreMoveInput(false);
	}
	if (Ch)
		if (UCasaAnimPersonnage* Anim = Cast<UCasaAnimPersonnage>(Corps(Ch)->GetAnimInstance()))
		{
			Anim->ActionSequence = nullptr;
			Anim->ActionPoids = 0.f;
		}
}

void ACasaControleur::MajAction(ACharacter* Ch, float Dt)
{
	if (!Ch) return;
	UCasaAnimPersonnage* Anim = Cast<UCasaAnimPersonnage>(Corps(Ch)->GetAnimInstance());
	if (!ActionCourante)
	{
		if (Anim && Anim->ActionPoids > 0.f) { Anim->ActionSequence = nullptr; Anim->ActionPoids = 0.f; }
		return;
	}
	ActionEcoule += Dt;
	ActionTemps += Dt * ActionVitesse;
	// Relacher le controle directionnel sur les 0.14s finales pour enchainer fluidement sur la marche/course
	if (bBlocageMoveCombat && ActionEcoule >= FMath::Max(0.08f, ActionDuree - 0.14f))
	{
		bBlocageMoveCombat = false;
		SetIgnoreMoveInput(false);
	}
	if (ActionEcoule >= ActionDuree || ActionTemps >= ActionFin)
	{
		ArreterAction(Ch);
		return;
	}
	const float InW = FMath::SmoothStep(0.f, 0.08f, ActionEcoule);
	const float OutW = 1.f - FMath::SmoothStep(FMath::Max(0.08f, ActionDuree - 0.15f), ActionDuree, ActionEcoule);
	if (Anim)
	{
		Anim->ActionSequence = ActionCourante;
		Anim->ActionTemps = ActionTemps;
		Anim->ActionPoids = FMath::Clamp(InW * OutW, 0.f, 1.f);
		Anim->bActionGarderHipsZ = bActionHipsZ;
	}
}

void ACasaControleur::NotifierCoupRecu(const FVector& PosAttaquant)
{
	ACharacter* Ch = Cast<ACharacter>(GetPawn());
	if (!Ch || bVault || Entree != EEntree::Aucune || TempsEsquive > 0.f) return;
	VignetteDegat = 0.85f;
	TempsCombat = 5.f;
	ComboCombat = 0;
	TempsCombo = 0.f;
	bImpactEnAttente = false;
	const FVector Recul = (Ch->GetActorLocation() - PosAttaquant).GetSafeNormal2D();
	if (!Recul.IsNearlyZero())
	{
		DirReculDegat = Recul;
		TempsReculDegat = 0.22f;
		Ch->SetActorRotation(FRotator(0.f, (-Recul).Rotation().Yaw, 0.f));
	}
	if (AnimDegat) DemarrerAction(AnimDegat, 0.02f, 0.58f, 1.15f, false, true);
	if (SonCoupPoing)
		UGameplayStatics::PlaySoundAtLocation(this, SonCoupPoing, Ch->GetActorLocation(), 0.78f, FMath::FRandRange(0.84f, 0.96f));
	UE_LOG(LogTemp, Display, TEXT("[combat] joueur touche par ennemi"));
}

bool ACasaControleur::PasCombat(float Dt)
{
	// Hit-stop fiable base sur temps reel non dilate (garantit retour a 1.0x)
	if (TempsHitStop > 0.f)
	{
		const float Dil = FMath::Max(0.05f, UGameplayStatics::GetGlobalTimeDilation(this));
		TempsHitStop -= FMath::Min(0.05f, Dt / Dil);
		if (TempsHitStop <= 0.f)
		{
			TempsHitStop = 0.f;
			UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
		}
	}
	if (CooldownFrappe > 0.f) CooldownFrappe = FMath::Max(0.f, CooldownFrappe - Dt);
	if (FenetreCombo > 0.f) { FenetreCombo = FMath::Max(0.f, FenetreCombo - Dt); if (FenetreCombo <= 0.f) EtapeCombo = 0; }
	if (CooldownEsquive > 0.f) CooldownEsquive = FMath::Max(0.f, CooldownEsquive - Dt);
	if (TempsCombat > 0.f) TempsCombat = FMath::Max(0.f, TempsCombat - Dt);
	if (TempsCombo > 0.f) { TempsCombo = FMath::Max(0.f, TempsCombo - Dt); if (TempsCombo <= 0.f) ComboCombat = 0; }
	if (FlashContre > 0.f) FlashContre = FMath::Max(0.f, FlashContre - Dt);
	if (VignetteDegat > 0.f) VignetteDegat = FMath::Max(0.f, VignetteDegat - Dt);

	ACharacter* Ch = Cast<ACharacter>(GetPawn());
	if (!Ch || bTest || Tour.Num() > 0 || bVault || Entree != EEntree::Aucune || Banc != EBanc::Aucun)
	{
		if (Ch && !bVault) ArreterAction(Ch);
		bToucheFrappe = bToucheEsquive = false;
		return false;
	}

	// Mise a jour de l'animation d'action mocap en cours
	MajAction(Ch, Dt);

	const FVector PosJ = Ch->GetActorLocation();
	FVector FwdCam = FRotator(0.f, GetControlRotation().Yaw, 0.f).Vector().GetSafeNormal2D();
	if (FwdCam.IsNearlyZero()) FwdCam = Ch->GetActorForwardVector().GetSafeNormal2D();

	// Deplacements au sol fluides et ancres (ZERO LaunchCharacter en l'air !)
	if (TempsEsquive > 0.f)
	{
		TempsEsquive = FMath::Max(0.f, TempsEsquive - Dt);
		const float U = 1.f - (TempsEsquive / FMath::Max(0.05f, DureeEsquive));
		const float Vit = 470.f * FMath::Sin(FMath::Clamp(U, 0.f, 1.f) * PI);
		Ch->AddActorWorldOffset(DirEsquive * (Vit * Dt), true);
		if (!DirEsquive.IsNearlyZero())
			Ch->SetActorRotation(FMath::RInterpTo(Ch->GetActorRotation(), FRotator(0.f, DirEsquive.Rotation().Yaw, 0.f), Dt, 16.f));
	}
	if (TempsReculDegat > 0.f)
	{
		TempsReculDegat = FMath::Max(0.f, TempsReculDegat - Dt);
		Ch->AddActorWorldOffset(DirReculDegat * (185.f * (TempsReculDegat / 0.22f) * Dt), true);
	}
	if (TempsAvanceAttaque > 0.f)
	{
		TempsAvanceAttaque = FMath::Max(0.f, TempsAvanceAttaque - Dt);
		if (CibleAttaque.IsValid() && !CibleAttaque->EstRagdoll())
		{
			const FVector Delta = CibleAttaque->GetActorLocation() - Ch->GetActorLocation();
			const float Dist = Delta.Size2D();
			const FVector D = Delta.GetSafeNormal2D();
			if (!D.IsNearlyZero()) DirAttaque = D;
			// (2026-11-30) aimantation douce : 160 cm/s au plus (420 cm/s faisait glisser le corps, jambes immobiles)
			if (Dist > 88.f)
			{
				const float Pas = FMath::Min(Dist - 84.f, 160.f * Dt);
				Ch->AddActorWorldOffset(DirAttaque * Pas, true);
			}
		}
		else
		{
			Ch->AddActorWorldOffset(DirAttaque * (60.f * Dt), true);
		}
		if (!DirAttaque.IsNearlyZero())
			Ch->SetActorRotation(FMath::RInterpTo(Ch->GetActorRotation(), FRotator(0.f, DirAttaque.Rotation().Yaw, 0.f), Dt, 20.f));
	}

	// Livraison de l'impact exactement a la frame de contact de l'animation
	if (bImpactEnAttente)
	{
		TempsImpactRestant -= Dt;
		if (TempsImpactRestant <= 0.f)
		{
			bImpactEnAttente = false;
			ACasaPieton* Cible = CibleAttaque.IsValid() ? CibleAttaque.Get() : ACasaPietons::TrouverCibleCombat(GetWorld(), Ch->GetActorLocation(), DirAttaque, 195.f);
			if (Cible && !Cible->EstRagdoll() && FVector::Dist2D(Cible->GetActorLocation(), Ch->GetActorLocation()) < 220.f)
			{
				const FVector PtCible = Cible->GetActorLocation() + FVector(0.f, 0.f, 36.f);
				Cible->SubirCoup(Ch, DirAttaque, bAttaqueLourde);
				++ComboCombat;
				TempsCombo = 4.5f;
				if (bAttaqueContre) FlashContre = 1.15f;
				USoundBase* SonImpact = ((bAttaqueLourde || bAttaqueContre) && SonCoupPied) ? SonCoupPied.Get() : SonCoupPoing.Get();
				if (SonImpact)
					UGameplayStatics::PlaySoundAtLocation(this, SonImpact, PtCible, bAttaqueLourde ? 0.92f : 0.74f, FMath::FRandRange(0.92f, 1.08f));
				if (bAttaqueLourde || bAttaqueContre)
				{
					TempsHitStop = bAttaqueContre ? 0.055f : 0.042f;
					UGameplayStatics::SetGlobalTimeDilation(this, 0.25f);
				}
			}
		}
	}

	// 1. Contre-attaque prioritaire [E] pendant telegraphie rouge (annule toute recuperation)
	const bool bE = IsInputKeyDown(EKeys::E) || IsInputKeyDown(EKeys::Gamepad_FaceButton_Right);
	if (bE && !bAppuye)
	{
		if (ACasaPieton* Att = ACasaPietons::AttaquantEnTelegraphie())
		{
			const FVector Vers = (Att->GetActorLocation() - PosJ).GetSafeNormal2D();
			DirAttaque = Vers.IsNearlyZero() ? FwdCam : Vers;
			CibleAttaque = Att;
			bAttaqueLourde = true;
			bAttaqueContre = true;
			bImpactEnAttente = true;
			TempsImpactRestant = 0.17f;
			TempsAvanceAttaque = 0.22f;
			TempsEsquive = 0.f;
			CooldownFrappe = 0.36f;
			TempsCombat = 6.f;
			UAnimSequence* SeqC = AnimContre ? AnimContre.Get() : AnimAttaque[2].Get();
			if (SeqC) DemarrerAction(SeqC, 0.20f, 1.15f, 1.38f, false, true);
			UE_LOG(LogTemp, Display, TEXT("[combat] CONTRE mocap lance sur %s"), *Att->GetName());
			return true;
		}
	}

	// 2. Esquive / Roulade au sol (Clic droit) — annule la fin d'une frappe, ZERO saut en l'air
	const bool bEsq = IsInputKeyDown(EKeys::RightMouseButton) || IsInputKeyDown(EKeys::Gamepad_FaceButton_Left);
	if (bEsq && !bToucheEsquive && CooldownEsquive <= 0.f && !Ch->GetCharacterMovement()->IsFalling())
	{
		const FVector RightCam = FRotationMatrix(FRotator(0.f, GetControlRotation().Yaw, 0.f)).GetUnitAxis(EAxis::Y);
		FVector DirE = FVector::ZeroVector;
		if (IsInputKeyDown(EKeys::Z) || IsInputKeyDown(EKeys::W)) DirE += FwdCam;
		if (IsInputKeyDown(EKeys::S)) DirE -= FwdCam;
		if (IsInputKeyDown(EKeys::D)) DirE += RightCam;
		if (IsInputKeyDown(EKeys::Q) || IsInputKeyDown(EKeys::A)) DirE -= RightCam;
		if (DirE.IsNearlyZero()) DirE = -FwdCam;
		DirEsquive = DirE.GetSafeNormal2D();
		bImpactEnAttente = false;
		TempsAvanceAttaque = 0.f;
		const bool bRoulade = (Ch->GetVelocity().Size2D() > 340.f) && AnimRoulade != nullptr;
		if (bRoulade)
		{
			DureeEsquive = 0.56f;
			TempsEsquive = DureeEsquive;
			CooldownEsquive = 0.72f;
			DemarrerAction(AnimRoulade, 1.28f, 2.22f, 1.50f, true, true);
		}
		else
		{
			DureeEsquive = 0.38f;
			TempsEsquive = DureeEsquive;
			CooldownEsquive = 0.58f;
			if (AnimEsquive) DemarrerAction(AnimEsquive, 0.04f, 0.58f, 1.38f, false, true);
		}
		TempsCombat = FMath::Max(TempsCombat, 4.f);
		if (SonEsquive)
			UGameplayStatics::PlaySoundAtLocation(this, SonEsquive, PosJ - FVector(0, 0, 75.f), 0.70f, FMath::FRandRange(0.92f, 1.10f));
	}
	bToucheEsquive = bEsq;

	// 3. Combo melee 3 coups mocap (Clic gauche) avec avance au sol et impact synchronise
	const bool bFrap = IsInputKeyDown(EKeys::LeftMouseButton) || IsInputKeyDown(EKeys::Gamepad_RightShoulder) || bFrappeTest;
	if (bFrap && !bToucheFrappe && CooldownFrappe <= 0.f && TempsEsquive <= 0.08f && !Ch->GetCharacterMovement()->IsFalling())
	{
		EtapeCombo = (FenetreCombo > 0.f) ? ((EtapeCombo % 3) + 1) : 1;
		const bool bLourd = (EtapeCombo == 3);
		CooldownFrappe = bLourd ? 0.52f : 0.32f;
		FenetreCombo = 1.05f;
		TempsCombat = 6.f;
		TempsEsquive = 0.f;

		ACasaPieton* Cible = ACasaPietons::TrouverCibleCombat(GetWorld(), PosJ, FwdCam, 260.f);
		CibleAttaque = Cible;
		DirAttaque = (Cible && !(Cible->GetActorLocation() - PosJ).GetSafeNormal2D().IsNearlyZero())
			? (Cible->GetActorLocation() - PosJ).GetSafeNormal2D() : FwdCam;
		bAttaqueLourde = bLourd;
		bAttaqueContre = false;
		bImpactEnAttente = true;
		TempsImpactRestant = bLourd ? 0.24f : 0.16f;
		TempsAvanceAttaque = bLourd ? 0.26f : 0.19f;

		UAnimSequence* SeqA = AnimAttaque[FMath::Clamp(EtapeCombo - 1, 0, 2)].Get();
		if (SeqA)
		{
			if (EtapeCombo == 1) DemarrerAction(SeqA, 0.04f, 0.68f, 1.25f, false, true);
			else if (EtapeCombo == 2) DemarrerAction(SeqA, 0.04f, 0.72f, 1.25f, false, true);
			else DemarrerAction(SeqA, 0.06f, 1.12f, 1.25f, false, true);
		}
		if (SonEsquive)
			UGameplayStatics::PlaySoundAtLocation(this, SonEsquive, PosJ + FVector(0, 0, 30.f), 0.42f, FMath::FRandRange(1.06f, 1.22f));
	}
	bToucheFrappe = bFrap;
	return false;
}

void ACasaControleur::MajCameraPied(ACharacter* Ch, float Dt)
{
	if (!Ch || !GetWorld() || bTest || Tour.Num() > 0) return;
	USpringArmComponent* BrasPied = Ch->FindComponentByClass<USpringArmComponent>();
	if (!BrasPied) return;
	if (!bCamPiedInit)
	{
		ArmLengthBasePied = FMath::Clamp(BrasPied->TargetArmLength, 240.f, 420.f);
		SocketYBasePied = BrasPied->SocketOffset.Y;
		bCamPiedInit = true;
	}

	float CibleLong = ArmLengthBasePied;
	float CibleOffY = SocketYBasePied;
	if (TempsCombat > 0.f)
	{
		// Zoom arriere d'arene doux + recentrage leger pour lire les ennemis sur les flancs
		CibleLong = ArmLengthBasePied + 48.f;
		CibleOffY = 0.f;
	}
	else
	{
		// Rapprochement automatique dans les ruelles etroites (double sonde laterale)
		const FVector Orig = Ch->GetActorLocation() + FVector(0.f, 0.f, 50.f);
		const FVector Right = FRotationMatrix(FRotator(0.f, GetControlRotation().Yaw, 0.f)).GetUnitAxis(EAxis::Y);
		FCollisionQueryParams Q(NAME_None, false, Ch);
		FHitResult HG, HD;
		const bool bGauche = GetWorld()->LineTraceSingleByChannel(HG, Orig, Orig - Right * 140.f, ECC_Visibility, Q);
		const bool bDroite = GetWorld()->LineTraceSingleByChannel(HD, Orig, Orig + Right * 140.f, ECC_Visibility, Q);
		if (bGauche && bDroite)
		{
			CibleLong = FMath::Max(185.f, ArmLengthBasePied - 48.f);
			CibleOffY = SocketYBasePied * 0.5f;
		}
	}
	BrasPied->TargetArmLength = FMath::FInterpTo(BrasPied->TargetArmLength, CibleLong, Dt, 4.0f);
	BrasPied->SocketOffset.Y = FMath::FInterpTo(BrasPied->SocketOffset.Y, CibleOffY, Dt, 4.0f);
	CameraPivot(Ch, BrasPied, Dt);   // (2026-12-01) retard de caméra au demi-tour
}

void ACasaControleur::FinEntree(bool bDansVoiture)
{
	ACharacter* Ch = Cast<ACharacter>(Pieton);
	if (!bDansVoiture) LibererCorpsCS(Ch);
	if (Ch)
		if (UCasaAnimPersonnage* A = Cast<UCasaAnimPersonnage>(Corps(Ch)->GetAnimInstance())) A->PoseEntree.bActif = false;
	if (VoitureEntree) { VoitureEntree->OuvrirPorte(0.f); VoitureEntree->bArret = false; }
	if (Ch && !bDansVoiture)
	{
		Ch->SetActorEnableCollision(true);
		Ch->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
	Entree = EEntree::Aucune;
	SetIgnoreMoveInput(false);
}

// src/vehicleEntry.js (VehicleEntry.update / updateExit / exitPose), mêmes durées et mêmes courbes :
// entrée 1,50 s (ouverture, main sur la poignée) + 1,50 s (on se baisse, une jambe puis l'autre passe le seuil, on
// s'assoit, la main droite au volant) + 0,65 s (fermeture) ; sortie 0,80 + 1,55 + 0,65 s.
void ACasaControleur::PasEntree(float Dt)
{
	if (Entree == EEntree::Aucune) return;
	if (PasEntreeCS(Dt)) return;   // animations de City Sample (CasaEntreeCS.cpp)
	ACasaVoiture* V = VoitureEntree;
	ACharacter* Ch = Cast<ACharacter>(Pieton);
	if (!V || !Ch) { Entree = EEntree::Aucune; SetIgnoreMoveInput(false); return; }
	Dt = FMath::Clamp(Dt, 0.f, 0.05f);
	TempsEntree += Dt;
	UCasaAnimPersonnage* Anim = Cast<UCasaAnimPersonnage>(Corps(Ch)->GetAnimInstance());
	const float Demi = Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FCasaRepereVoiture R(V); R.Cote = float(CoteSortie);
	const float LacetVoiture = V->GetActorRotation().Yaw;
	const FVector GaucheVoiture = -V->GetActorRightVector();
	const float VersVoiture = LacetVoiture + 90.f * CoteSortie;    // tourné vers la voiture depuis la portière
	auto SolSous = [&](FVector P) -> float
	{
		FHitResult H; FCollisionQueryParams Q(NAME_None, false, V); Q.AddIgnoredActor(Ch);
		return GetWorld()->LineTraceSingleByChannel(H, P + FVector(0, 0, 150.f), P - FVector(0, 0, 300.f), ECC_Visibility, Q) ? float(H.ImpactPoint.Z) : R.SolZ();
	};
	// portière : points du jeu tournés avec elle (la portière Unreal est posée sur la charnière)
	auto SurPorte = [&](const FVector& QLocal) -> FVector
	{
		if (CoteSortie < 0 || !V->Porte) return R.Point(QLocal);
		const FVector Decalage = R.Caisse.InverseTransformPosition(R.Point(QLocal)) - R.Caisse.InverseTransformPosition(R.Point(R.Charniere()));
		return V->Porte->GetComponentTransform().TransformPosition(Decalage);
	};
	auto PoigneeOuverte = [&]() -> FVector
	{
		FVector Q = R.Poignee() - R.Charniere();
		Q = FVector(FVector2D(Q.X, Q.Z).GetRotated(64.f), 0.f);   // (x, z) tourné de 1,12 rad vers l'extérieur
		const FVector P = R.Charniere() + FVector(Q.X, R.Poignee().Y - R.Charniere().Y, Q.Y);
		return P;
	};
	auto Racine = [&](const FVector& P, float Lacet) { Ch->SetActorLocationAndRotation(P + FVector(0, 0, Demi), FRotator(0.f, Lacet, 0.f)); Lacet_ = Lacet; };
	auto MainRepos = [&](const FVector& Rac, float Lacet, int32 C, float HautHanches) { return Rac + GaucheLacet(Lacet) * (C == 0 ? 28.f : -28.f) + FVector(0, 0, (HautHanches + .02f) * 100.f) + DirLacet(Lacet) * 12.f; };
	auto PiedsDebout = [&](const FVector& Rac, float Lacet, float Sol) { FVector P[2]; for (int32 c = 0; c < 2; ++c) { P[c] = Rac + GaucheLacet(Lacet) * (c == 0 ? 11.f : -11.f); P[c].Z = Sol + 14.f; } return TArray<FVector>{ P[0], P[1] }; };
	auto PiedsAssis = [&]() { const FVector S = R.Siege(); const float Ch_ = FMath::Max(.14f, FMath::Min(float(S.Y) - .28f, R.Bas() * .55f + .02f));
		return TArray<FVector>{ R.Point(FVector(S.X + .11f, Ch_, S.Z + .53f)), R.Point(FVector(S.X - .11f, Ch_, S.Z + .53f)) }; };
	auto Pas = [&](const FVector& A, const FVector& B, float T, float Haut) { FVector P = FMath::Lerp(A, B, T); P.Z += FMath::Sin(PI * T) * Haut * 100.f; return P; };
	auto PasSeuil = [&](const FVector& Aw, const FVector& Bw, float T, float Seuil)
	{
		const FVector A = R.Local(Aw), B = R.Local(Bw); T = FMath::Clamp(T, 0.f, 1.f);
		FVector P = FMath::Lerp(A, B, Doux((T - .24f) / .70f));
		const double Sommet = FMath::Max3(A.Y, B.Y, double(Seuil) + .20);
		P.Z = FMath::Lerp(A.Z, B.Z, Doux(T / .66f));
		P.Y = FMath::Lerp(FMath::Lerp(A.Y, Sommet, Doux(T / .32f)), B.Y, Doux((T - .62f) / .38f));
		return R.Point(P);
	};
	auto Poser = [&](float HautHanches, float Penche, float PencheCote, const TArray<FVector>& Pieds, const FVector& MainG, const FVector& MainD, float Ecoule, const float* LacetPieds = nullptr)
	{
		if (!Anim) return;
		FCasaPoseEntree& P = Anim->PoseEntree;
		P.bActif = true;
		P.Hanches = Ch->GetActorLocation() - FVector(0, 0, Demi); P.Hanches.Z = R.SolZ() + HautHanches * 100.f;
		P.Penche = Penche; P.PencheCote = PencheCote;
		P.Pieds[0] = Pieds[0]; P.Pieds[1] = Pieds[1]; P.Mains[0] = MainG; P.Mains[1] = MainD;
		P.LacetPieds[0] = LacetPieds ? LacetPieds[0] : 0.f; P.LacetPieds[1] = LacetPieds ? LacetPieds[1] : 0.f;
		P.bToit = true; P.ToitZ = R.SolZ() + R.Toit * 100.f; P.ToitBord = R.Point(R.Q(R.W + .25f, 0.f, 0.f)); P.ToitCote = GaucheVoiture * float(CoteSortie);
		P.Ecoule = Ecoule;
	};
	auto Passe = [&](EEntree E) { Entree = E; TempsEntree = 0.f; };
	auto Camera = [&](AActor* Cible)
	{
		if (bCameraFixe && CameraTour) { SetViewTarget(CameraTour); return; }
		SetViewTargetWithBlend(Cible, 0.6f, VTBlend_EaseInOut, 2.f);
	};
	const float T0 = TempsEntree;

	switch (Entree)
	{
	case EEntree::Approche:
	{
		// en marchant (2,6 m/s au plus, comme le jeu), par le chemin qui contourne la voiture
		if (V->GetVelocity().Size() > 200.f) { FinEntree(false); return; }
		const FVector Cible = R.Point(Chemin[IndexChemin]);
		FVector Vers = Cible - (Ch->GetActorLocation() - FVector(0, 0, Demi)); Vers.Z = 0.f;
		const float D = Vers.Size();
		float Reste = D / 100.f; for (int32 i = IndexChemin; i + 1 < Chemin.Num(); ++i) Reste += FVector::Dist(Chemin[i], Chemin[i + 1]);
		Ch->GetCharacterMovement()->MaxWalkSpeed = FMath::Clamp(Reste / .16f, 0.6f, 2.6f) * 100.f;
		if (D > 12.f && TempsEntree < 15.f)
		{
			Ch->AddMovementInput(Vers / D, bGasp ? (Reste > 4.f ? 1.f : FMath::Clamp(Reste / 4.f, 0.35f, 0.6f)) : 1.f, true);   // GASP : on court de loin, on marche les derniers mètres
			if (Reste < .40f) Ch->SetActorRotation(FRotator(0.f, Amortir(Ch->GetActorRotation().Yaw, VersVoiture, 14.f, Dt), 0.f));
			break;
		}
		if (IndexChemin + 1 < Chemin.Num() && TempsEntree < 15.f) { ++IndexChemin; break; }
		if (D > 12.f) { FinEntree(false); return; } // approche bloquée : ne pas téléporter le joueur à travers un obstacle
		// beginOpening : on prend la pose de départ (mains, pieds, hauteur des hanches)
		Ch->GetCharacterMovement()->StopMovementImmediately();
		Ch->GetCharacterMovement()->DisableMovement();
		Ch->SetActorEnableCollision(false);
		Ouvre.Depart = Ch->GetActorLocation() - FVector(0, 0, Demi);
		Ouvre.BaseZ = SolSous(Ouvre.Depart); Ouvre.Depart.Z = Ouvre.BaseZ;
		Lacet_ = Ch->GetActorRotation().Yaw;
		USkeletalMeshComponent* Sk = Corps(Ch);
		Ouvre.Hanches = (Sk->GetSocketLocation(TEXT("Hips")).Z - R.SolZ()) / 100.f;
		if (Ouvre.Hanches < .5f || Ouvre.Hanches > 1.3f) Ouvre.Hanches = .97f;
		Ouvre.Baisse = FMath::Max(0.f, 1.32f - R.Toit) * .55f;
		Ouvre.Mains[0] = Sk->GetSocketLocation(TEXT("LeftHand")); Ouvre.Mains[1] = Sk->GetSocketLocation(TEXT("RightHand"));
		Ouvre.Pieds[0] = Sk->GetSocketLocation(TEXT("LeftFoot")); Ouvre.Pieds[1] = Sk->GetSocketLocation(TEXT("RightFoot"));
		Passe(EEntree::Ouverture);
		if (AnimsCS()) CommencerEntreeCS(Ch, V);
		break;
	}
	case EEntree::Ouverture:
	{
		const float T = TempsEntree;
		const float Ouv = Doux((T - .50f) / .82f); V->OuvrirPorte(Ouv);
		const float Lacet = Amortir(Lacet_, VersVoiture, 18.f, Dt);
		const FVector Poignee = SurPorte(R.Poignee());
		FVector Voulu = Poignee + GaucheVoiture * 22.f * CoteSortie - V->GetActorForwardVector() * 32.f; Voulu.Z = Ouvre.BaseZ;
		FVector Atteinte = R.Point(R.Poignee() + R.Q(.28f, 0.f, -.20f)); Atteinte.Z = Ouvre.BaseZ;
		const FVector Rac = FMath::Lerp(FMath::Lerp(Ouvre.Depart, Atteinte, Doux(T / .43f)), Voulu, Doux((T - .46f) / .96f));
		Racine(Rac, Lacet);
		FVector Fin = R.Point(PoigneeOuverte() + R.Q(.22f, 0.f, -.32f)); Fin.Z = Ouvre.BaseZ;
		const TArray<FVector> Pieds = PiedsDebout(Fin, Lacet, Ouvre.BaseZ), Milieu = PiedsDebout(FMath::Lerp(Ouvre.Depart, Fin, .55f), Lacet, Ouvre.BaseZ);
		TArray<FVector> Etape = { Pas(Ouvre.Pieds[0], Pieds[0], Doux((T - .96f) / .48f), .08f), Pas(Ouvre.Pieds[1], Milieu[1], Doux((T - .54f) / .43f), .07f) };
		Poser(Ouvre.Hanches - Ouvre.Baisse * Doux(T / .43f) - .045f * Doux(Ouv), .12f, 0.f, Etape,
			FMath::Lerp(Ouvre.Mains[0], Poignee, Doux(T / .43f)), MainRepos(Rac, Lacet, 1, Ouvre.Hanches), T);
		if (T >= 1.50f) { Ouvre.Depart = Rac; Ouvre.LacetEntree = Lacet; Ouvre.Pieds[0] = Etape[0]; Ouvre.Pieds[1] = Etape[1]; Ouvre.MainEntree = Poignee; Passe(EEntree::Montee); }
		break;
	}
	case EEntree::Montee:
	{
		const float T = FMath::Min(TempsEntree / 1.50f, 1.f);
		const FVector Dep_ = R.Local(Ouvre.Depart), S_ = R.Siege(); const float W = R.W;
		const FVector3f Dep(Dep_), S(S_);
		// dehors en se baissant, puis assis sur le coussin avant de lever la jambe d'appui
		const float X = Courbe(T, { {0, Dep.X}, {.28f, W + .66f}, {.44f, W + .38f}, {.62f, S.X + .28f}, {.80f, S.X + .18f}, {1, S.X + .18f} });
		const float Z = Courbe(T, { {0, Dep.Z}, {.40f, S.Z - .10f}, {.78f, S.Z}, {1, S.Z} });
		FVector Rac = R.Point(FVector(X, 0.f, Z)); Rac.Z = Ouvre.BaseZ;
		const float Virage = FMath::FindDeltaAngleDegrees(Ouvre.LacetEntree, LacetVoiture);
		const float Lacet = Ouvre.LacetEntree + Virage * Doux((T - .16f) / .53f);
		Racine(Rac, Lacet);
		V->OuvrirPorte(1.f);
		const TArray<FVector> Assis = PiedsAssis();
		auto Dehors = [&](int32 C) { FVector P = R.Point(FVector(W + (C == 0 ? .24f : .32f), .14f, S.Z + (C == 0 ? -.32f : .10f))); P.Z = Ouvre.BaseZ + 14.f; return P; };
		const FVector DehorsD = Dehors(1), DehorsG = Dehors(0); const float Seuil = R.Bas();
		TArray<FVector> Pieds = {
			T < .70f ? Pas(Ouvre.Pieds[0], DehorsG, Doux((T - .13f) / .21f), .07f) : PasSeuil(DehorsG, Assis[0], (T - .70f) / .30f, Seuil),
			T < .24f ? Pas(Ouvre.Pieds[1], DehorsD, Doux(T / .18f), .08f) : PasSeuil(DehorsD, Assis[1], (T - .24f) / .43f, Seuil) };
		const float Debut = Ouvre.Hanches - Ouvre.Baisse - .045f;
		const float HautH = Courbe(T, { {0, Debut}, {.27f, FMath::Min(.80f, Debut)}, {.44f, S.Y + .09f}, {.64f, S.Y}, {1, S.Y} });
		const float Penche = Courbe(T, { {0, .12f}, {.28f, .60f}, {.48f, .98f}, {.64f, .96f}, {.82f, .62f}, {1, .52f} });
		const float Cote_ = -.58f * Doux((T - .70f) / .30f);
		const FVector Volant = R.Point(R.Volant()), Cadre = R.Point(R.Q(W * .84f, R.Toit * .88f, R.Avant() * .65f));
		const FVector Epaule = Rac - GaucheLacet(Lacet) * 19.f + FVector(0, 0, (HautH + .46f) * 100.f) + DirLacet(Lacet) * 12.f;
		const float Appui = (1.f - Doux((FVector::Dist(Epaule, Cadre) / 100.f - .36f) / .18f)) * Doux(T / .24f) * (1.f - Doux((T - .58f) / .22f));
		const FVector Droite = FMath::Lerp(FMath::Lerp(MainRepos(Rac, Lacet, 1, HautH), Cadre, Appui), Volant - GaucheVoiture * 12.f, Doux((T - .63f) / .32f));
		const FVector Gauche = FMath::Lerp(FMath::Lerp(Ouvre.MainEntree, MainRepos(Rac, Lacet, 0, HautH), Doux(T / .22f)), SurPorte(R.Tirette()), Doux((T - .81f) / .19f));
		const float LacetPieds[2] = {
			Ouvre.LacetEntree + Virage * Doux((T - .70f) / .28f) - Lacet,
			Ouvre.LacetEntree + Virage * Doux((T - .24f) / .43f) - Lacet };
		Poser(HautH, Penche, Cote_, Pieds, Gauche, Droite, 1.5f + TempsEntree, LacetPieds);
		if (T >= 1.f) Passe(EEntree::Fermeture);
		break;
	}
	case EEntree::Fermeture:
	{
		const float T = FMath::Min(TempsEntree / .65f, 1.f), Ferme = Doux((TempsEntree - .10f) / .55f);
		V->OuvrirPorte(1.f - Ferme);
		FVector Rac = R.Point(R.Siege()) + GaucheVoiture * 18.f * (1.f - Ferme); Rac.Z = Ouvre.BaseZ;
		Racine(Rac, LacetVoiture);
		const FVector Volant = R.Point(R.Volant()), Tirette = SurPorte(R.Tirette());
		Poser(R.Siege().Y, FMath::Lerp(.52f, .08f, Ferme), -.58f * (1.f - Ferme), PiedsAssis(),
			FMath::Lerp(Tirette, Volant + GaucheVoiture * 12.f, Doux((T - .80f) / .20f)), Volant - GaucheVoiture * 12.f, 3.0f + TempsEntree);
		if (T >= 1.f)
		{
			// au volant : la caméra passe derrière la voiture
			V->OuvrirPorte(0.f);
			Ch->SetActorHiddenInGame(true);
			if (USkeletalMeshComponent* Cp = Corps(Ch)) Cp->SetVisibility(false);   // (le corps morocco restait visible avec GASP)
			if (Anim) Anim->PoseEntree.bActif = false;
			AActor* Avant = GetViewTarget();
			Possess(V);
			SetViewTarget(Avant);
			Camera(V);
			Entree = EEntree::Aucune; SetIgnoreMoveInput(false);
		}
		break;
	}
	case EEntree::Arret:
	{
		// la voiture s'arrête (4 s au plus), côté conducteur, ou passager si la place manque
		if (TempsEntree > 4.f) { V->bArret = false; Entree = EEntree::Aucune; break; }
		if (V->GetVelocity().Size() > 15.f) break;
		auto Libre = [&](int32 C)
		{
			FCasaRepereVoiture R2 = R; R2.Cote = float(C);
			FCollisionQueryParams Q(NAME_None, false, V); Q.AddIgnoredActor(Ch);
			for (int32 i = 0; i <= 8; ++i)
			{
				const FVector P = R2.Point(FVector((R2.W + .44f + .44f * i / 8.f) * C, 0.f, R2.Siege().Z - .18f)) + FVector(0, 0, Demi + 5.f);
				if (GetWorld()->OverlapAnyTestByChannel(P, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(30.f, Demi - 8.f), Q)) return false;
			}
			return true;
		};
		if (Libre(1)) CoteSortie = 1;
		else if (Libre(-1)) CoteSortie = -1;
		else { V->bArret = false; Entree = EEntree::Aucune; Reglages.Annonce(TEXT("Pas de place pour descendre"), 2.f); break; }
		R.Cote = float(CoteSortie);
		Ouvre.Sortie = R.Point(R.Q(R.W + .88f, 0.f, R.Siege().Z - .18f)); Ouvre.Sortie.Z = SolSous(Ouvre.Sortie);
		Ouvre.BaseZ = Ouvre.Sortie.Z;
		// le personnage reparaît assis au volant ; la caméra repasse sur lui
		FVector Rac = R.Point(R.Siege()); Rac.Z = Ouvre.BaseZ;
		Ch->SetActorLocationAndRotation(Rac + FVector(0, 0, Demi), FRotator(0.f, LacetVoiture, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
		Lacet_ = LacetVoiture;
		Ch->SetActorEnableCollision(false);
		Ch->GetCharacterMovement()->DisableMovement();
		Ouvre.Ecoule = 0.f;
		PoseSortie(0.f, 0.f);
		Ch->SetActorHiddenInGame(false);
		AActor* Avant = GetViewTarget();
		Possess(Ch);
		SetControlRotation(FRotator(-12.f, LacetVoiture - 50.f * CoteSortie, 0.f));
		SetIgnoreMoveInput(true);
		SetViewTarget(Avant);
		Camera(Ch);
		Passe(EEntree::SortieOuverture);
		if (USkeletalMeshComponent* Cp = Corps(Ch)) Cp->SetVisibility(true);
		if (CoteSortie > 0 && AnimsCS()) CommencerSortieCS(Ch, V);
		break;
	}
	case EEntree::SortieOuverture:
	{
		Ouvre.Ecoule += Dt;
		const float T = FMath::Min(1.f, TempsEntree / .80f);
		if (CoteSortie > 0) V->OuvrirPorte(Doux((T - .20f) / .80f));
		PoseSortie(0.f, 0.f);
		if (T >= 1.f) Passe(EEntree::Sortie);
		break;
	}
	case EEntree::Sortie:
	{
		Ouvre.Ecoule += Dt;
		const float T = FMath::Min(1.f, TempsEntree / 1.55f);
		if (CoteSortie > 0) V->OuvrirPorte(1.f);
		PoseSortie(T, 0.f);
		if (T >= 1.f) Passe(EEntree::SortieFermeture);
		break;
	}
	case EEntree::SortieFermeture:
	{
		Ouvre.Ecoule += Dt;
		const float T = FMath::Min(1.f, TempsEntree / .65f);
		if (CoteSortie > 0) V->OuvrirPorte(1.f - Doux(T));
		PoseSortie(1.f, T);
		if (T >= 1.f)
		{
			Ch->SetActorLocationAndRotation(Ouvre.Sortie + FVector(0, 0, Demi + 2.f), FRotator(0.f, LacetVoiture, 0.f));
			FinEntree(false);
		}
		break;
	}
	default: break;
	}
	(void)T0;
}

// vehicleEntry.js exitPose : le pied du dehors passe le seuil le premier, puis l'autre ; on ne se redresse qu'une fois
// la tête sortie de sous le toit ; la main du dehors tient la tirette puis la poignée pour refermer.
void ACasaControleur::PoseSortie(float T, float Fermeture)
{
	ACasaVoiture* V = VoitureEntree; ACharacter* Ch = Cast<ACharacter>(Pieton);
	if (!V || !Ch) return;
	UCasaAnimPersonnage* Anim = Cast<UCasaAnimPersonnage>(Corps(Ch)->GetAnimInstance());
	if (!Anim) return;
	const float Demi = Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FCasaRepereVoiture R(V); R.Cote = float(CoteSortie);
	const float LacetVoiture = V->GetActorRotation().Yaw;
	const FVector GaucheVoiture = -V->GetActorRightVector();
	FVector Rac = R.Point(R.Siege()); Rac.Z = Ouvre.BaseZ;
	Rac = FMath::Lerp(Rac, Ouvre.Sortie, Doux((T - .08f) / .78f));
	const float Lacet = LacetVoiture + 90.f * CoteSortie * Doux(T / .60f) * (1.f - Doux(Fermeture));
	Ch->SetActorLocationAndRotation(Rac + FVector(0, 0, Demi), FRotator(0.f, Lacet, 0.f));
	const FVector3f S(R.Siege()); const float Cheville = FMath::Max(.14f, FMath::Min(S.Y - .28f, R.Bas() * .55f + .02f));
	const FVector Assis[2] = { R.Point(FVector(S.X + .11f, Cheville, S.Z + .53f)), R.Point(FVector(S.X - .11f, Cheville, S.Z + .53f)) };
	const float LacetDebout = LacetVoiture + 90.f * CoteSortie;
	FVector Sol[2];
	for (int32 c = 0; c < 2; ++c) { Sol[c] = Ouvre.Sortie + GaucheLacet(LacetDebout) * (c == 0 ? 11.f : -11.f); Sol[c].Z = Ouvre.BaseZ + 14.f; }
	auto PasSeuil = [&](const FVector& Aw, const FVector& Bw, float U, float Seuil)
	{
		const FVector A = R.Local(Aw), B = R.Local(Bw); U = FMath::Clamp(U, 0.f, 1.f);
		FVector P = FMath::Lerp(A, B, Doux((U - .24f) / .70f));
		const double Sommet = FMath::Max3(A.Y, B.Y, double(Seuil) + .20);
		P.Z = FMath::Lerp(A.Z, B.Z, Doux(U / .66f));
		P.Y = FMath::Lerp(FMath::Lerp(A.Y, Sommet, Doux(U / .32f)), B.Y, Doux((U - .62f) / .38f));
		return R.Point(P);
	};
	const int32 Premier = CoteSortie > 0 ? 0 : 1, Second = 1 - Premier;
	FVector Pieds[2];
	Pieds[Premier] = PasSeuil(Assis[Premier], Sol[Premier], T / .56f, R.Bas());
	Pieds[Second] = PasSeuil(Assis[Second], Sol[Second], (T - .35f) / .65f, R.Bas());
	const float HautH = FMath::Lerp(S.Y, .97f, Doux((T - .43f) / .53f));
	const FVector Volant = R.Point(R.Volant());
	auto Porte = [&](const FVector& Q) -> FVector
	{
		if (CoteSortie < 0 || !V->Porte) return R.Point(Q);
		const FVector Dec = R.Caisse.InverseTransformPosition(R.Point(Q)) - R.Caisse.InverseTransformPosition(R.Point(R.Charniere()));
		return V->Porte->GetComponentTransform().TransformPosition(Dec);
	};
	const FVector Tirette = Porte(R.Tirette()), Poignee = Porte(R.Poignee());
	auto Repos = [&](int32 C) { return Rac + GaucheLacet(Lacet) * (C == 0 ? 28.f : -28.f) + FVector(0, 0, (HautH + .02f) * 100.f) + DirLacet(Lacet) * 12.f; };
	FVector Mains[2] = { Repos(0), Repos(1) };
	const int32 Dehors = CoteSortie > 0 ? 0 : 1, Dedans = 1 - Dehors;
	Mains[Dehors] = FMath::Lerp(FMath::Lerp(Mains[Dehors], Tirette, 1.f - Doux((T - .45f) / .35f)), Poignee, Doux((T - .78f) / .22f) * (1.f - Doux((Fermeture - .60f) / .40f)));
	Mains[Dedans] = FMath::Lerp(Mains[Dedans], Volant, 1.f - Doux(T / .45f));
	FCasaPoseEntree& P = Anim->PoseEntree;
	P.bActif = true;
	P.Hanches = Rac; P.Hanches.Z = R.SolZ() + HautH * 100.f;
	P.Penche = (.50f + .36f * FMath::Sin(PI * T)) * (1.f - Doux((T - .58f) / .42f)); P.PencheCote = 0.f;
	P.Pieds[0] = Pieds[0]; P.Pieds[1] = Pieds[1]; P.Mains[0] = Mains[0]; P.Mains[1] = Mains[1];
	P.LacetPieds[0] = P.LacetPieds[1] = 0.f;
	P.bToit = true; P.ToitZ = R.SolZ() + R.Toit * 100.f; P.ToitBord = R.Point(R.Q(R.W + .25f, 0.f, 0.f)); P.ToitCote = GaucheVoiture * float(CoteSortie);
	P.Ecoule = Ouvre.Ecoule + 1.f;
}

void ACasaControleur::Essai()
{
	APawn* P = GetPawn();
	if (!P) return;
	const float T = GetWorld()->GetTimeSeconds();
	auto Note = [&](const TCHAR* Quoi)
	{
		const FVector L = P->GetActorLocation();
		UE_LOG(LogTemp, Display, TEXT("[essai] t=%.1f %s : pion %s, position jeu (%.1f, %.1f, %.1f) m, vitesse %.1f m/s"),
			T, Quoi, *P->GetClass()->GetName(), L.X / 100.f, L.Z / 100.f, L.Y / 100.f, P->GetVelocity().Size() / 100.f);
		if (ACasaVoiture* V = Cast<ACasaVoiture>(P))
		{
			USkeletalMeshComponent* Sk = V->GetMesh();
			UChaosWheeledVehicleMovementComponent* M = Cast<UChaosWheeledVehicleMovementComponent>(V->GetVehicleMovementComponent());
			UE_LOG(LogTemp, Display, TEXT("[essai]   simule=%d corps=%d pa=%s roues=%d rapport=%d tr/min=%.0f gaz=%.2f masse=%.0f collision=%s"),
				Sk->IsSimulatingPhysics(), Sk->Bodies.Num(), *GetNameSafe(Sk->GetPhysicsAsset()), M ? M->Wheels.Num() : -1,
				M ? M->GetCurrentGear() : -99, M ? M->GetEngineRotationSpeed() : 0.f, M ? M->GetThrottleInput() : 0.f,
				Sk->GetMass(), *Sk->GetCollisionProfileName().ToString());
			const FBox Bo = Sk->Bodies.Num() ? Sk->Bodies[0]->GetBodyBounds() : FBox(ForceInit);
			FHitResult Sol; FCollisionQueryParams Q; Q.AddIgnoredActor(V); Q.bTraceComplex = true;
			const FVector A = V->GetActorLocation();
			const bool Touche = GetWorld()->LineTraceSingleByChannel(Sol, A + FVector(0, 0, 200), A - FVector(0, 0, 500), ECC_Visibility, Q);
			FHitResult Sol2; const bool Touche2 = GetWorld()->LineTraceSingleByChannel(Sol2, A + FVector(0, 0, 200), A - FVector(0, 0, 500), ECC_WorldDynamic, FCollisionQueryParams(NAME_None, false, V));
			UE_LOG(LogTemp, Display, TEXT("[essai]   acteur z=%.1f corps z=[%.1f, %.1f] sol(visib)=%s %.1f %s  sol(worlddyn simple)=%s %.1f"),
				A.Z, Bo.Min.Z, Bo.Max.Z, Touche ? TEXT("oui") : TEXT("non"), Sol.ImpactPoint.Z, *GetNameSafe(Sol.GetActor()), Touche2 ? TEXT("oui") : TEXT("non"), Sol2.ImpactPoint.Z);
			for (int32 i = 0; i < 4; ++i)
				UE_LOG(LogTemp, Display, TEXT("[essai]   os %s z=%.1f"), *M->WheelSetups[i].BoneName.ToString(), Sk->GetBoneLocation(M->WheelSetups[i].BoneName).Z);
			if (M) for (int32 i = 0; i < M->Wheels.Num(); ++i) if (M->Wheels[i])
				UE_LOG(LogTemp, Display, TEXT("[essai]   roue %d sol=%d compression=%.2f"), i, M->Wheels[i]->IsInAir() ? 0 : 1, M->Wheels[i]->GetSuspensionOffset());
		}
	};
	if (T > 3.f && T < 40.f && FMath::Fmod(T, 2.f) < GetWorld()->GetDeltaSeconds()) Note(TEXT("suivi"));
	switch (EtapeTest)
	{
	case 0: // portrait : caméra fixe 3,2 m devant le personnage, puis il marche vers elle
		if (T > 8.f)
		{
			const FVector Av = P->GetActorForwardVector();
			const FVector Cam = P->GetActorLocation() + Av * 320.f + FVector(0, 0, 30.f);
			if (!CameraTour) CameraTour = GetWorld()->SpawnActor<ACameraActor>();
			CameraTour->SetActorLocationAndRotation(Cam, (P->GetActorLocation() - Cam).Rotation());
			SetViewTarget(CameraTour);
			Note(TEXT("depart")); ++EtapeTest;
		}
		break;
	case 1: // A : comme en jeu ; B : LOD0 forcé ; C : animation de repos jouée directement (sans AnimBP)
		if (T > 9.f && EtapeTest == 1)
		{
			ConsoleCommand(TEXT("Shot"));
			if (ACharacter* Ch = Cast<ACharacter>(P))
			{
				USkeletalMeshComponent* Sk = Ch->GetMesh();
				UE_LOG(LogTemp, Display, TEXT("[essai] perso : LOD prédit %d, anim %s, AnimBP %s"), Sk->GetPredictedLODLevel(), *GetNameSafe(Sk->GetSkeletalMeshAsset()), *GetNameSafe(Sk->GetAnimClass()));
			}
			EtapeTest = bGasp ? 10 : 20;   // (B, C, D touchent l'AnimBP du maillage : pas avec GASP)
		}
		break;
	case 20:
		if (ACharacter* Ch = Cast<ACharacter>(P)) Ch->GetMesh()->SetForcedLOD(1);
		if (T > 9.6f) { ConsoleCommand(TEXT("Shot")); EtapeTest = 21; }
		break;
	case 21:
		if (ACharacter* Ch = Cast<ACharacter>(P))
		{
			Ch->GetMesh()->SetForcedLOD(0);
			if (UAnimationAsset* Repos = LoadObject<UAnimationAsset>(nullptr, TEXT("/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/moroccoIdle.moroccoIdle")))
				Ch->GetMesh()->PlayAnimation(Repos, true);
		}
		EtapeTest = 22;
		break;
	case 22:
		if (T > 10.4f)
		{
			ConsoleCommand(TEXT("Shot"));
			if (ACharacter* Ch = Cast<ACharacter>(P)) { Ch->GetMesh()->Stop(); Ch->GetMesh()->SetAnimation(nullptr); Ch->GetMesh()->ResetAllBodiesSimulatePhysics(); }
			EtapeTest = 23;
		}
		break;
	case 23: // D : pose de référence (aucune animation)
		if (T > 11.0f)
		{
			ConsoleCommand(TEXT("Shot"));
			if (ACharacter* Ch = Cast<ACharacter>(P)) { Ch->GetMesh()->SetAnimInstanceClass(UCasaAnimPersonnage::StaticClass()); }
			EtapeTest = 10;
		}
		break;
	case 10: // marche vers la caméra, captures en marche
		P->AddMovementInput(P->GetActorForwardVector(), 0.5f);
		if (T > 11.8f) { ConsoleCommand(TEXT("Shot")); EtapeTest = 11; }
		break;
	case 11:
		P->AddMovementInput(P->GetActorForwardVector(), 1.f);
		if (T > 12.0f) { ConsoleCommand(TEXT("Shot")); EtapeTest = 12; }
		break;
	case 12: // de profil, en courant
		if (ACharacter* Ch = Cast<ACharacter>(P)) Ch->GetCharacterMovement()->MaxWalkSpeed = 750.f;
		P->AddMovementInput(P->GetActorRightVector(), 1.f);
		if (T > 13.4f) { ConsoleCommand(TEXT("Shot")); EtapeTest = 13; }
		break;
	case 13:
		if (T > 14.f) { SetViewTarget(P); Note(TEXT("apres marche")); EtapeTest = 2; }
		break;
	case 2: // entrée animée : le personnage à 7 m de la portière, caméra fixe face à la portière
	{
		// -CasaTestTrafic (2026-11-13) : on prend la voiture de la circulation la plus proche (base modulaire)
		ACasaVoiture* Prise = nullptr;
		// (2026-11-30) -CasaTestModele=<fiche> : seulement ce modèle (casabus, bmw_m8, cs_vehCar_vehicle02...) ; s'il
		// n'est pas dans la circulation à ce moment, il remplace la voiture de départ (noté dans le journal)
		FString SeulModele; FParse::Value(FCommandLine::Get(), TEXT("CasaTestModele="), SeulModele);
		if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestTrafic")))
		{
			for (TActorIterator<ACasaCirculation> It(GetWorld()); It && !Prise; ++It)
			{
				It->Recenser(TEXT("essai"));
				FString Modele; FTransform Tr; float SolZ = 0.f; FLinearColor Couleur;
				if (It->Prendre(P->GetActorLocation(), 1e7f, Modele, Tr, SolZ, Couleur, SeulModele))
				{
					Tr.SetLocation(Tr.GetLocation() + FVector(0.f, 0.f, -FCasaFicheVoiture::Charger(Modele).SolCm() + 8.f));
					Prise = ACasaVoiture::Creer(GetWorld(), Modele, Tr, &Couleur);
					Note(*FString::Printf(TEXT("voiture de la circulation : %s"), *Modele));
				}
			}
			if (!Prise && !SeulModele.IsEmpty())
				for (TActorIterator<ACasaVoiture> It(GetWorld()); It; ++It)
				{
					const FTransform Tr = It->GetActorTransform(); It->Destroy();
					Prise = ACasaVoiture::Creer(GetWorld(), SeulModele, Tr);
					Note(*FString::Printf(TEXT("%s absent de la circulation : posé à la place de la voiture de départ"), *SeulModele));
					break;
				}
		}
		for (TActorIterator<ACasaVoiture> It(GetWorld()); It; ++It)
		{
			ACasaVoiture* V = Prise ? Prise : *It;
			const FTransform C = V->GetMesh()->GetComponentTransform();
			// -CasaTestDepart=x,y (repère de la caisse, cm) : autre point de départ ; -CasaTestCamJeu : caméra du jeu
			FVector Dep(-400.f, -650.f, 120.f); FString Txt;
			if (FParse::Value(FCommandLine::Get(), TEXT("CasaTestDepart="), Txt, false)) { FString A_, B_; if (Txt.Split(TEXT(","), &A_, &B_)) Dep = FVector(FCString::Atof(*A_), FCString::Atof(*B_), 120.f); }
			P->SetActorLocation(C.TransformPosition(Dep), false, nullptr, ETeleportType::TeleportPhysics);
			if (!CameraTour) CameraTour = GetWorld()->SpawnActor<ACameraActor>();
			const FVector Cam = C.TransformPosition(FVector(260.f, -520.f, 190.f));
			CameraTour->SetActorLocationAndRotation(Cam, (C.TransformPosition(FVector(-40.f, -100.f, 60.f)) - Cam).Rotation());
			if (!FParse::Param(FCommandLine::Get(), TEXT("CasaTestCamJeu"))) { SetViewTarget(CameraTour); bCameraFixe = true; }
			CommencerEntree(V);
			break;
		}
		Note(TEXT("entree")); DebutPoint = T; ++EtapeTest;
		break;
	}
	case 3: // captures pendant l'entrée, puis on roule 6 s (virage les 2 dernières)
		if (Entree != EEntree::Aucune || T - DebutPoint < 0.5f)
		{
			if (FMath::Fmod(T - DebutPoint, 0.3f) < GetWorld()->GetDeltaSeconds()) ConsoleCommand(TEXT("Shot"));
			break;
		}
		// (2026-11-30) -CasaTestVueVitre : le conducteur vu à travers la vitre conducteur (côté gauche), 2 captures
		if (bCameraFixe && FParse::Param(FCommandLine::Get(), TEXT("CasaTestVueVitre")) && VueVitreTest < 3)
		{
			if (ACasaVoiture* V = Cast<ACasaVoiture>(P))
			{
				const FTransform C = V->GetMesh()->GetComponentTransform();
				const FVector S = V->Fiche.Siege;
				const FVector Cam = C.TransformPosition(S + (VueVitreTest == 0 ? FVector(60.f, -230.f, 75.f) : FVector(-60.f, -160.f, 95.f)));
				CameraTour->SetActorLocationAndRotation(Cam, (C.TransformPosition(S + FVector(15.f, 0.f, 45.f)) - Cam).Rotation());
				SetViewTarget(CameraTour);
				if (DebutVueVitre < 0.f) DebutVueVitre = T;
				if (T - DebutVueVitre > 0.8f + VueVitreTest * 0.8f) { ConsoleCommand(TEXT("Shot")); ++VueVitreTest; }
				if (VueVitreTest < 3) break;
			}
		}
		if (bCameraFixe) { bCameraFixe = false; SetViewTarget(P); Note(TEXT("au volant")); ConsoleCommand(TEXT("Shot")); DebutPoint = T; }
		if (ACasaVoiture* V = Cast<ACasaVoiture>(P)) { V->TestGaz = 1.f; V->TestVolant = T - DebutPoint > 4.f ? 0.6f : 0.f; }
		if (T - DebutPoint > 6.f)
		{
			if (ACasaVoiture* V = Cast<ACasaVoiture>(P))
			{
				V->TestGaz = 0.f; V->TestVolant = 0.f;
				// on freine d'abord (le jeu refuse de descendre au-dessus de 5 m/s), puis sortie animée, caméra fixe
				V->bArret = true;
				EtapeTest = 39; DebutPoint = T;
			}
		}
		break;
	case 39:
		if (ACasaVoiture* V = Cast<ACasaVoiture>(P)) if (V->GetVelocity().Size() < 300.f || T - DebutPoint > 6.f) { CommencerSortie(); bCameraFixe = !FParse::Param(FCommandLine::Get(), TEXT("CasaTestCamJeu")); EtapeTest = 40; DebutPoint = T; }
		break;
	case 40: // la caméra fixe une fois la voiture arrêtée
		if (Entree == EEntree::SortieOuverture || Entree == EEntree::Sortie || Entree == EEntree::SortieFermeture || Entree == EEntree::CSSortie)
		{
			if (ACasaVoiture* V = VoitureEntree)
			{
				const FTransform C = V->GetMesh()->GetComponentTransform();
				const FVector Cam = C.TransformPosition(FVector(260.f, -520.f, 190.f));
				CameraTour->SetActorLocationAndRotation(Cam, (C.TransformPosition(FVector(-40.f, -100.f, 60.f)) - Cam).Rotation());
				if (bCameraFixe) SetViewTarget(CameraTour);
			}
			Note(TEXT("sortie")); DebutPoint = T; EtapeTest = 41;
		}
		else if (T - DebutPoint > 8.f) { Note(TEXT("sortie pas commencée")); EtapeTest = 4; }
		break;
	case 41:
		if (FMath::Fmod(T - DebutPoint, 0.3f) < GetWorld()->GetDeltaSeconds()) ConsoleCommand(TEXT("Shot"));
		if (Entree == EEntree::Aucune && T - DebutPoint > 1.f) { Note(TEXT("descendu")); ConsoleCommand(TEXT("Shot")); bCameraFixe = false; EtapeTest = 4; DebutPoint = T; }
		break;
	case 4: if (T - DebutPoint > 2.f) { Note(TEXT("fin")); ++EtapeTest; DebutPoint = T; } break;
	case 5: if (T - DebutPoint > 1.f) ConsoleCommand(TEXT("quit")); break;
	}
}

void ACasaControleur::PasTour()
{
	UWorld* W = GetWorld();
	const double Maintenant = W->GetRealTimeSeconds();
	if (IndexTour < 0)
	{
		if (Maintenant < 6.0) return;   // laisse le niveau démarrer
		if (APawn* P = GetPawn())
		{
			P->SetActorHiddenInGame(true); P->SetActorEnableCollision(false);
			if (ACharacter* Ch = Cast<ACharacter>(P)) Ch->GetCharacterMovement()->DisableMovement();
		}
		CameraTour = W->SpawnActor<ACameraActor>();
		SetViewTarget(CameraTour);
		IndexTour = 0; DebutPoint = -1;
	}
	if (IndexTour >= Tour.Num()) { if (Maintenant - DebutPoint > 3.0) ConsoleCommand(TEXT("quit")); return; }
	const FPointTour& Pt = Tour[IndexTour];
	if (DebutPoint < 0)
	{
		CameraTour->SetActorLocationAndRotation(Pt.Cam, (Pt.Cible - Pt.Cam).Rotation());
		if (APawn* P = GetPawn()) P->SetActorLocation(Pt.Cam, false, nullptr, ETeleportType::TeleportPhysics);
		DebutPoint = Maintenant;
		return;
	}
	const double Ecoule = Maintenant - DebutPoint;
	// (2026-12-01) temps d'image moyen sur le point (après 8 s de chargement), écrit avec la capture
	static double SommeDt = 0.0; static int32 NbDt = 0; static double MaxDt = 0.0;
	if (Ecoule < 1.0) { SommeDt = 0.0; NbDt = 0; MaxDt = 0.0; }
	if (Ecoule > 8.0) { const double Dt = FApp::GetDeltaTime(); SommeDt += Dt; ++NbDt; MaxDt = FMath::Max(MaxDt, Dt); }
	bool Charge = true;
	if (UWorldPartitionSubsystem* WP = W->GetSubsystem<UWorldPartitionSubsystem>()) Charge = WP->IsStreamingCompleted();
	if ((Charge && Ecoule > AttenteTour) || Ecoule > AttenteTour + 9.0)
	{
		const FString Nom = FString::Printf(TEXT("%s/%03d_%s.png"), *DossierTour, IndexTour, *Pt.Nom);
		FScreenshotRequest::RequestScreenshot(Nom, false, false);
		UE_LOG(LogTemp, Display, TEXT("[tour] %d/%d %s (%.1f s%s) images %.2f ms moy (%.1f i/s), max %.1f ms, %d images"), IndexTour + 1, Tour.Num(), *Pt.Nom, Ecoule, Charge ? TEXT("") : TEXT(", chargement pas fini"),
			NbDt ? SommeDt / NbDt * 1000.0 : 0.0, SommeDt > 0.0 ? NbDt / SommeDt : 0.0, MaxDt * 1000.0, NbDt);
		++IndexTour; DebutPoint = -1;
		if (IndexTour >= Tour.Num()) DebutPoint = Maintenant;
	}
}
