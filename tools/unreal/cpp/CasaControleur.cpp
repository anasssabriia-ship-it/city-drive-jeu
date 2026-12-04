#include "CasaControleur.h"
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
#include "Misc/Paths.h"
#include "Camera/CameraActor.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
#include "UnrealClient.h"
#include "Animation/AnimationAsset.h"
#include "CasaAnimPersonnage.h"
#include "CasaEssaiConduite.h"
#include "CasaTestBoite.h"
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
	SetInputMode(FInputModeGameOnly());
	GetWorld()->SpawnActor<ACasaAmbiance>();   // ambiance sonore de City Sample (CasaAmbiance.cpp)
	GetWorld()->SpawnActor<ACasaGenere>();     // bâtiments générés (tools/generateur, Donnees/genere_*.json)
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
			C->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/morocco.morocco")));
			C->SetupAttachment(Ch->GetMesh());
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
	return Entree == EEntree::Aucune && Banc == EBanc::Aucun;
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
			if (!bGasp) Ch->GetCharacterMovement()->MaxWalkSpeed = (IsInputKeyDown(EKeys::LeftShift) || IsInputKeyDown(EKeys::Gamepad_LeftThumbstick)) ? 750.f : 300.f;
			// clavier AZERTY comme dans le jeu : Z avance, Q à gauche (S et D sont déjà dans IMC_Default)
			const FRotator Cap(0.f, GetControlRotation().Yaw, 0.f);
			if (bAliasAvantAzerty && IsInputKeyDown(EKeys::Z)) Ch->AddMovementInput(FRotationMatrix(Cap).GetUnitAxis(EAxis::X), 1.f);
			if (bAliasGaucheAzerty && IsInputKeyDown(EKeys::Q)) Ch->AddMovementInput(FRotationMatrix(Cap).GetUnitAxis(EAxis::Y), -1.f);
		}
	if (bTest) Essai();
	if (Tour.Num()) PasTour();
	Reglages.Touches(this);
	PasEntree(DeltaTime);
    if (Entree == EEntree::Aucune)
        if (ACasaVoiture* V = Cast<ACasaVoiture>(GetPawn())) ConducteurCS(V, true, DeltaTime);
	PasBanc(DeltaTime);
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestBanc"))) EssaiBanc(DeltaTime);
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestPietons"))) EssaiPietons(DeltaTime);
	{ FTransform B; if (Banc == EBanc::Aucun && Entree == EEntree::Aucune && bGasp && GEngine && !Tour.Num() && BancProche(B, 200.f))
		GEngine->AddOnScreenDebugMessage(4244, 0.05f, FColor(255, 240, 200), TEXT("E : s'asseoir"), true, FVector2D(1.3f, 1.3f)); }
	// « F : conduire » près de la voiture (comme « Press E to drive » de la vidéo)
	if (Entree == EEntree::Aucune && Cast<ACharacter>(GetPawn()) && GEngine && !Tour.Num() && VoitureProche(600.f))
		GEngine->AddOnScreenDebugMessage(4243, 0.05f, FColor(255, 240, 200), TEXT("F : conduire"), true, FVector2D(1.3f, 1.3f));
	// (2026-11-16) klaxon : H (manette : gâchette gauche du haut) ; les passants proches s'écartent (ACasaPietons)
	if (ACasaVoiture* VK = Cast<ACasaVoiture>(GetPawn()); VK && Entree == EEntree::Aucune && (IsInputKeyDown(EKeys::H) || IsInputKeyDown(EKeys::Gamepad_LeftShoulder)))
	{
		if (!Klaxon || !Klaxon->IsPlaying())
			if (USoundBase* S = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SoundWaves/Ambient/Horns/VEH_SEDAN_Horn_A_001.VEH_SEDAN_Horn_A_001")))
				Klaxon = UGameplayStatics::SpawnSoundAttached(S, VK->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, 1.f);
		ACasaPietons::KlaxonPos = VK->GetActorLocation(); ACasaPietons::KlaxonTemps = GetWorld()->GetTimeSeconds();
	}
	else if (Klaxon && Klaxon->IsPlaying()) Klaxon->FadeOut(0.08f, 0.f);
	const bool Appui = IsInputKeyDown(EKeys::F) || IsInputKeyDown(EKeys::E) || IsInputKeyDown(EKeys::Gamepad_FaceButton_Top);
	if (Appui && !bAppuye) Basculer();
	bAppuye = Appui;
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
	// City Sample : on marche jusqu'au début de l'animation d'Epic ; côté passager, on entre par la droite et on glisse
	if (AnimsCS())
	{
		const bool bPassager = false;   // la S600 n'a pas de portière passager qui s'ouvre : on fait le tour jusqu'au volant
		if (bPassager) { Chemin.Reset(); CoteSortie = -1; }
		const FVector D = R.Local(DepartCS(V, bPassager));
		if (bPassager) Chemin.Add(D); else Chemin.Last() = D;
	}
	SetIgnoreMoveInput(true);
}

void ACasaControleur::CommencerSortie()
{
	ACasaVoiture* V = Cast<ACasaVoiture>(GetPawn());
	if (!V || !Pieton || FMath::Abs(V->GetVelocity().Size()) > 500.f) return;
	VoitureEntree = V;
	V->bArret = true;
	Entree = EEntree::Arret; TempsEntree = 0.f;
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
		if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestTrafic")))
			for (TActorIterator<ACasaCirculation> It(GetWorld()); It && !Prise; ++It)
			{
				FString Modele; FTransform Tr; float SolZ = 0.f; FLinearColor Couleur;
				if (It->Prendre(P->GetActorLocation(), 1e7f, Modele, Tr, SolZ, Couleur))
				{
					Tr.SetLocation(Tr.GetLocation() + FVector(0.f, 0.f, -FCasaFicheVoiture::Charger(Modele).SolCm() + 8.f));
					Prise = ACasaVoiture::Creer(GetWorld(), Modele, Tr, &Couleur);
					Note(*FString::Printf(TEXT("voiture de la circulation : %s"), *Modele));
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
	bool Charge = true;
	if (UWorldPartitionSubsystem* WP = W->GetSubsystem<UWorldPartitionSubsystem>()) Charge = WP->IsStreamingCompleted();
	if ((Charge && Ecoule > AttenteTour) || Ecoule > AttenteTour + 9.0)
	{
		const FString Nom = FString::Printf(TEXT("%s/%03d_%s.png"), *DossierTour, IndexTour, *Pt.Nom);
		FScreenshotRequest::RequestScreenshot(Nom, false, false);
		UE_LOG(LogTemp, Display, TEXT("[tour] %d/%d %s (%.1f s%s)"), IndexTour + 1, Tour.Num(), *Pt.Nom, Ecoule, Charge ? TEXT("") : TEXT(", chargement pas fini"));
		++IndexTour; DebutPoint = -1;
		if (IndexTour >= Tour.Num()) DebutPoint = Maintenant;
	}
}
