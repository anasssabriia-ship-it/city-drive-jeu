#include "CasaPietons.h"
#include "CasaVoiture.h"
#include "CasaControleur.h"
#include "AIController.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimInstance.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "CasaLecture.h"
#include "CasaReglesRoute.h"
#include "CasaCirculation.h"
#include "CasaAmbiance.h"
#include "CasaLumiere.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "CasaRue.h"

namespace
{
	int32 NOMBRE = 30;   // (2026-11-28) revenu a 30 pietons fluides ; -CasaPietons=N pour ajuster
	constexpr float APPARITION_MIN = 22.f, APPARITION_MAX = 115.f, DISPARITION = 145.f, CASE = 100.f;   // m (crowd.js)
}

ACasaPieton::ACasaPieton()
{
	AutoPossessAI = EAutoPossessAI::Spawned;
	AIControllerClass = AAIController::StaticClass();
	bUseControllerRotationYaw = false;
	GetCharacterMovement()->bOrientRotationToMovement = true;
	GetCharacterMovement()->RotationRate = FRotator(0.f, 300.f, 0.f);
	GetCharacterMovement()->MaxWalkSpeed = 140.f;
	GetCharacterMovement()->bUseRVOAvoidance = true;
	GetCharacterMovement()->AvoidanceConsiderationRadius = 250.f;
	GetCapsuleComponent()->InitCapsuleSize(34.f, 90.f);
	GetMesh()->SetRelativeLocationAndRotation(FVector(0, 0, -90.f), FRotator(0, -90.f, 0));
	GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
}

// (2026-11-20, tutoriels CodeLikeMe « Characters Getting Hit by Vehicles » I et II)
// Les vidéos appellent l'interface du piéton depuis une boîte d'overlap un peu plus grande que la
// voiture, afin que la réaction commence AVANT que la capsule immovable du personnage ne bloque
// la caisse. La source peut être ACasaVoiture (joueur) ou ACasaCirculation (trafic) : on lui passe
// la position et la vitesse de la voiture, pas seulement un acteur.
void ACasaPieton::OnVehicleHit(AActor* Source, const FVector& PositionVehicule, const FVector& VitesseVehicule)
{
	if (!IsValid(Source)) return;
	const float Vitesse = VitesseVehicule.Size();
	// Vidéo 1 : un nouveau choc pendant le ragdoll réinitialise le délai (re-triggerable delay).
	if (bRagdoll)
	{
		RagdollRestant = 5.f;
		return;
	}
	// Vidéo 2 : sous 500 unités/s (~18 km/h) le piéton n'est pas projeté, seulement poussé.
	if (Vitesse <= 500.f)
	{
		SourcePoussante = Source;
		PositionPoussante = PositionVehicule;
		VitessePoussante = VitesseVehicule;
		return;
	}

	SourcePoussante = nullptr;
	UCharacterMovementComponent* Mouvement = GetCharacterMovement();
	Mouvement->StopMovementImmediately();
	Mouvement->DisableMovement();
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	USkeletalMeshComponent* Squelette = GetMesh();
	if (UAnimInstance* Anim = Squelette->GetAnimInstance()) ClasseAnimAvantRagdoll = Anim->GetClass();
	Squelette->SetAnimInstanceClass(nullptr);   // l'animation de marche ne doit plus écrire dans les os pendant la chute
	Squelette->SetCollisionProfileName(TEXT("Ragdoll"));
	Squelette->SetSimulatePhysics(true);
	Squelette->WakeAllRigidBodies();
	// Impulsion reprise du tutoriel : la voiture entraîne le piéton, avec une composante vers le haut.
	const FVector Dir = (GetActorLocation() - PositionVehicule).GetSafeNormal2D();
	Squelette->SetPhysicsLinearVelocity(VitesseVehicule * .65f + Dir * 250.f + FVector(0.f, 0.f, 220.f), false);
	bRagdoll = true;
	RagdollRestant = 5.f;
	MajProps(false, false);
	UE_LOG(LogTemp, Display, TEXT("[heurt-pieton] ragdoll %s vitesse=%.0fcm/s source=%s"), *GetName(), Vitesse, *Source->GetName());
}

// Vidéo 1 : le ragdoll se termine après un délai réinitialisable (5 s), puis le piéton se relève.
void ACasaPieton::TerminerRagdoll()
{
	USkeletalMeshComponent* Squelette = GetMesh();
	Squelette->SetSimulatePhysics(false);
	Squelette->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Squelette->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	const FVector Pos = Squelette->GetComponentLocation();
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	SetActorLocation(Pos + FVector(0.f, 0.f, 90.f), false, nullptr, ETeleportType::TeleportPhysics);
	Squelette->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -90.f), FRotator(0.f, -90.f, 0.f));
	Squelette->SetCollisionProfileName(TEXT("CharacterMesh"));
	if (ClasseAnimAvantRagdoll) Squelette->SetAnimInstanceClass(ClasseAnimAvantRagdoll);
	ClasseAnimAvantRagdoll = nullptr;
	UCharacterMovementComponent* Mouvement = GetCharacterMovement();
	Mouvement->MaxWalkSpeed = VitesseMarche;
	Mouvement->SetMovementMode(MOVE_Walking);
	bRagdoll = false;
	RagdollRestant = 0.f;
	bHostile = false;
	SanteCombat = 3;
	TempsTelegraphie = 0.f;
	TempsFrappeEnnemi = 0.f;
	CooldownAttaque = 1.2f;
	UE_LOG(LogTemp, Display, TEXT("[heurt-pieton] relevé %s en %s"), *GetName(), *GetActorLocation().ToString());
}

void ACasaPieton::SubirCoup(AActor* Attaquant, const FVector& DirCoup, bool bLourd)
{
	if (bRagdoll || !IsValid(Attaquant)) return;
	const FVector Dir2D = DirCoup.GetSafeNormal2D();
	SanteCombat -= bLourd ? 3 : 1;
	TempsTelegraphie = 0.f;
	Pause = 0.f;
	if (bLourd || SanteCombat <= 0)
	{
		bHostile = false;
		OnVehicleHit(Attaquant, GetActorLocation() - Dir2D * 100.f, Dir2D * (bLourd ? 820.f : 680.f));
		UE_LOG(LogTemp, Display, TEXT("[combat] KO %s (lourd=%d)"), *GetName(), bLourd ? 1 : 0);
		return;
	}
	bHostile = true;
	Peur = 0.f;
	Bouscule = 0.40f;
	DirBouscule = Dir2D;
	CooldownAttaque = FMath::FRandRange(0.75f, 1.25f);
	MajProps(false, false);
	if (!Dir2D.IsNearlyZero()) SetActorRotation((-Dir2D).Rotation());
	UE_LOG(LogTemp, Display, TEXT("[combat] touche %s sante=%d"), *GetName(), SanteCombat);
}

// Vidéo 2 : la fin d'overlap de la boîte libère la référence véhicule, donc la poussée.
void ACasaPieton::OnVehicleHitEnd(AActor* Source)
{
	if (SourcePoussante.Get() == Source) SourcePoussante = nullptr;
}

void ACasaPieton::EquiperProps(UStaticMesh* Sphere, UStaticMesh* Cylindre, UStaticMesh* Cube,
	UMaterialInterface* MatParapluie, UMaterialInterface* MatManche, UMaterialInterface* MatTel,
	const FLinearColor& TeinteParapluie, bool bPluie, bool bNuit)
{
	if (bAParapluie && Sphere && Cylindre && MatParapluie)
	{
		ParapluieToile = NewObject<UStaticMeshComponent>(this, TEXT("ParapluieToile"));
		ParapluieToile->SetupAttachment(GetCapsuleComponent());
		ParapluieToile->SetStaticMesh(Sphere);
		ParapluieToile->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ParapluieToile->SetCastShadow(false);
		ParapluieToile->SetRelativeLocation(FVector(8.f, 16.f, 118.f));
		ParapluieToile->SetRelativeRotation(FRotator(-8.f, 0.f, 4.f));
		ParapluieToile->SetRelativeScale3D(FVector(0.95f, 0.95f, 0.24f));
		if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(MatParapluie, this))
		{
			MID->SetVectorParameterValue(TEXT("Couleur"), TeinteParapluie);
			ParapluieToile->SetMaterial(0, MID);
		}
		ParapluieToile->RegisterComponent();

		ParapluieManche = NewObject<UStaticMeshComponent>(this, TEXT("ParapluieManche"));
		ParapluieManche->SetupAttachment(GetCapsuleComponent());
		ParapluieManche->SetStaticMesh(Cylindre);
		ParapluieManche->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ParapluieManche->SetCastShadow(false);
		ParapluieManche->SetRelativeLocation(FVector(10.f, 16.f, 80.f));
		ParapluieManche->SetRelativeRotation(FRotator(-8.f, 0.f, 4.f));
		ParapluieManche->SetRelativeScale3D(FVector(0.025f, 0.025f, 0.72f));
		if (MatManche) ParapluieManche->SetMaterial(0, MatManche);
		ParapluieManche->RegisterComponent();
	}
	if (bATelephone && Cube && MatTel)
	{
		TelephoneEcran = NewObject<UStaticMeshComponent>(this, TEXT("TelephoneEcran"));
		TelephoneEcran->SetupAttachment(GetCapsuleComponent());
		TelephoneEcran->SetStaticMesh(Cube);
		TelephoneEcran->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		TelephoneEcran->SetCastShadow(false);
		TelephoneEcran->SetRelativeLocation(FVector(30.f, 12.f, 22.f));
		TelephoneEcran->SetRelativeRotation(FRotator(38.f, 0.f, -8.f));
		TelephoneEcran->SetRelativeScale3D(FVector(0.075f, 0.014f, 0.14f));
		TelephoneEcran->SetMaterial(0, MatTel);
		TelephoneEcran->RegisterComponent();
	}
	MajProps(bPluie, bNuit);
}

void ACasaPieton::MajProps(bool bPluie, bool bNuit)
{
	const bool bVoirParapluie = bAParapluie && bPluie && !bRagdoll && !bHostile;
	const bool bVoirTel = bATelephone && bNuit && !bPluie && !bRagdoll && !bHostile && Peur <= 0.f;
	if (ParapluieToile) ParapluieToile->SetVisibility(bVoirParapluie);
	if (ParapluieManche) ParapluieManche->SetVisibility(bVoirParapluie);
	if (TelephoneEcran) TelephoneEcran->SetVisibility(bVoirTel);
}

// (2026-12-01, rues et façades) Sorte 0-2 : sac à la main gauche ou droite (pend sous la main, rotation monde fixe :
// le sac reste vertical pendant le balancement du bras) ; 3 : sac à dos, posé sur la capsule derrière le buste.
void ACasaPieton::EquiperAccessoire(UStaticMesh* Maillage, int32 Sorte)
{
	if (!Maillage) return;
	Accessoire = NewObject<UStaticMeshComponent>(this, TEXT("Accessoire"));
	Accessoire->SetStaticMesh(Maillage);
	Accessoire->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Accessoire->SetCastShadow(true);
	Accessoire->bReceivesDecals = false;
	if (Sorte == 3)
	{
		Accessoire->SetupAttachment(GetCapsuleComponent());
		Accessoire->SetRelativeLocation(FVector(-15.f, 0.f, 42.f));
	}
	else
	{
		USkeletalMeshComponent* M = GetMesh();
		const FName Main = (Sorte == 1) ? FName(TEXT("hand_r")) : FName(TEXT("hand_l"));
		if (!M || M->GetBoneIndex(Main) == INDEX_NONE) { Accessoire = nullptr; return; }
		Accessoire->SetupAttachment(M, Main);
		Accessoire->SetUsingAbsoluteRotation(true);
		Accessoire->SetWorldRotation(FRotator(0.f, GetActorRotation().Yaw, 0.f));
	}
	Accessoire->SetCachedMaxDrawDistance(6000.f);
	Accessoire->RegisterComponent();
	AddInstanceComponent(Accessoire);
}

void ACasaPieton::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (CooldownBouscule > 0.f) CooldownBouscule = FMath::Max(0.f, CooldownBouscule - DeltaSeconds);
	if (TempsFrappeEnnemi > 0.f) TempsFrappeEnnemi = FMath::Max(0.f, TempsFrappeEnnemi - DeltaSeconds);
	// (2026-11-30, V10.1) Synchroniser gestuelle combat MetaHuman (arme -> frappe -> recul)
	if (UCasaAnimPieton* AP = Cast<UCasaAnimPieton>(GetMesh()->GetAnimInstance()))
	{
		const float ArmeCible = (!bRagdoll && TempsTelegraphie > 0.f) ? FMath::Clamp(1.f - (TempsTelegraphie / 0.68f), 0.25f, 1.f) : 0.f;
		const float FrappeCible = (!bRagdoll && TempsFrappeEnnemi > 0.f) ? FMath::Sin((TempsFrappeEnnemi / 0.34f) * PI) : 0.f;
		const float ReculCible = (!bRagdoll && Bouscule > 0.f) ? FMath::Sin(FMath::Clamp(Bouscule / 0.40f, 0.f, 1.f) * PI) : 0.f;
		AP->ArmeCombat = FMath::FInterpTo(AP->ArmeCombat, ArmeCible, DeltaSeconds, 14.f);
		AP->FrappeCombat = FMath::FInterpTo(AP->FrappeCombat, FrappeCible, DeltaSeconds, 22.f);
		AP->ReculCombat = FMath::FInterpTo(AP->ReculCombat, ReculCible, DeltaSeconds, 18.f);
	}
	if (bRagdoll)
	{
		RagdollRestant -= DeltaSeconds;
		if (RagdollRestant <= 0.f) TerminerRagdoll();
		return;
	}
	if (Bouscule > 0.f)
	{
		Bouscule = FMath::Max(0.f, Bouscule - DeltaSeconds);
		GetCharacterMovement()->Velocity = DirBouscule * (230.f * FMath::Clamp(Bouscule / 0.55f, 0.f, 1.f));
		return;
	}
	if (!IsValid(SourcePoussante.Get()))
	{
		SourcePoussante = nullptr;
		return;
	}
	// Vidéo 2 : direction véhicule -> piéton, amplitude = vitesse du véhicule × 1,5.
	const FVector Dir = (GetActorLocation() - PositionPoussante).GetSafeNormal2D();
	GetCharacterMovement()->Velocity = Dir * (VitessePoussante.Size() * 1.5f);
}

ACasaPietons::ACasaPietons()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Racine"));
	Hasard.Initialize(7);
}

void ACasaPietons::BeginPlay()
{
	Super::BeginPlay();
	FParse::Value(FCommandLine::Get(), TEXT("CasaPietons="), NOMBRE);
	int32 Variantes = 16; FParse::Value(FCommandLine::Get(), TEXT("CasaVariantesPietons="), Variantes);
	bAnciens = FParse::Param(FCommandLine::Get(), TEXT("CasaAnciensPietons"));   // mannequins d'avant (sans MetaHumans)
	NbVariantesPrechargees = FMath::Max(1, Variantes);
	bRue = !FParse::Param(FCommandLine::Get(), TEXT("CasaSansRue")) && !FParse::Param(FCommandLine::Get(), TEXT("CasaSansFouleRue"));
	NombreCible = NOMBRE;
	if (bRue)
	{
		// zones denses : lignes « ZoneDense = x0, y0, x1, y1, N » de Donnees/rue.ini (m, repère Unreal / 100)
		TArray<FString> L;
		if (FFileHelper::LoadFileToStringArray(L, *(FPaths::ProjectDir() / TEXT("Donnees/rue.ini"))))
			for (FString Ligne : L)
			{
				Ligne.TrimStartAndEndInline();
				if (!Ligne.StartsWith(TEXT("ZoneDense"))) continue;
				FString A, B; if (!Ligne.Split(TEXT("="), &A, &B)) continue;
				TArray<FString> V; B.ParseIntoArray(V, TEXT(","));
				if (V.Num() < 5) continue;
				ZonesDenses.Add(FVector4(FCString::Atof(*V[0]), FCString::Atof(*V[1]), FCString::Atof(*V[2]), FCString::Atof(*V[3])));
				NombresZones.Add(FCString::Atoi(*V[4]));
			}
		for (const TCHAR* C : { TEXT("sac_plastique"), TEXT("sac_noir"), TEXT("cabas"), TEXT("sac_dos") })
			Sacs.Add(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Casa/Rue/Kit/SM_%s.SM_%s"), C, C)));
		UE_LOG(LogTemp, Display, TEXT("[pietons] rues : %d zones denses, accessoires %d/4"), ZonesDenses.Num(), Sacs.FilterByPredicate([](const TObjectPtr<UStaticMesh>& M) { return M != nullptr; }).Num());
	}
	if (NOMBRE > 0 && !bAnciens) Foule.Precharger(NbVariantesPrechargees, Gardes);
	for (const TCHAR* C : { TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"), TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple.SKM_Quinn_Simple") })
		if (USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, C)) Corps.Add(M);
	Anim = LoadClass<UAnimInstance>(nullptr, TEXT("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed.ABP_Unarmed_C"));
	// (2026-11-30, Sleeping Dogs V8 Lot P1) Prechargement unique des props pietons (parapluies + smartphones + bousculade)
	MeshSphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	MeshCylindre = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	MeshCube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	MatParapluie = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Effets/M_Casa_Parapluie.M_Casa_Parapluie"));
	MatManche = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Effets/M_Casa_MancheParapluie.M_Casa_MancheParapluie"));
	MatTel = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Effets/M_Casa_EcranTel.M_Casa_EcranTel"));
	SonBousculade = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/Foley/MetaSounds/Presets/MSS_FoleySound_Scuff.MSS_FoleySound_Scuff"));
	if (ChargerReseau()) return;
	// secours : réseau routier (même fichier que la circulation), trottoir supposé à largeur/2 + 2 m
	TArray<uint8> D;
	if (!FFileHelper::LoadFileToArray(D, *(FPaths::ProjectDir() / TEXT("Donnees/routes.bin"))) || D.Num() < 12 || FMemory::Memcmp(D.GetData(), "CASR", 4) != 0) return;
	FCasaLecture Lecture(D); Lecture.Position = 4;
	auto Lire = [&](void* Dest, int64 N) { Lecture.Lire(Dest, N); };
	uint32 NN, NT; Lire(&NN, 4); Lire(&NT, 4);
	if (!Lecture.Exiger(NN <= 1000000 && NT <= 1000000 && int64(NN) * 8 + int64(NT) * 16 <= Lecture.Reste())) return;
	Lecture.Position += int64(NN) * 8;
	ParNoeud.SetNum(NN);
	for (uint32 i = 0; i < NT; ++i)
	{
		FTroncon T; uint32 A, B; float L; uint8 Pr, SU; uint16 N;
		Lire(&A, 4); Lire(&B, 4); Lire(&L, 4); Lire(&Pr, 1); Lire(&SU, 1); Lire(&N, 2);
		if (!Lecture.Exiger(A < NN && B < NN && int64(N) * 8 <= Lecture.Reste())) { Troncons.Reset(); ParNoeud.Reset(); Grille.Reset(); return; }
		T.A = A; T.B = B; T.Largeur = L; T.Pts.SetNum(N); T.Cumul.SetNum(N);
		for (uint16 k = 0; k < N; ++k) { float XZ[2]; Lire(XZ, 8); T.Pts[k] = FVector2D(XZ[0], XZ[1]); }
		for (uint16 k = 1; k < N; ++k) T.Cumul[k] = T.Cumul[k - 1] + FVector2D::Distance(T.Pts[k], T.Pts[k - 1]);
		if (N) T.Cumul[0] = 0;
		T.Longueur = N ? T.Cumul.Last() : 0;
		const int32 Id = Troncons.Add(MoveTemp(T));
		const FTroncon& R = Troncons[Id];
		if (R.Pts.Num() < 2 || R.Longueur < 2.f || R.Largeur <= 0.f) continue;
		ParNoeud[R.A].Add(Id); if (R.B != R.A) ParNoeud[R.B].Add(Id);
		TSet<int64> Vus;
		for (const FVector2D& Q : R.Pts) { const int64 K = Cle(FMath::FloorToInt(Q.X / CASE), FMath::FloorToInt(Q.Y / CASE)); if (!Vus.Contains(K)) { Vus.Add(K); Grille.FindOrAdd(K).Add(Id); } }
	}
}

bool ACasaPietons::ChargerReseau()
{
	TArray<uint8> D;
	if (!FFileHelper::LoadFileToArray(D, *(FPaths::ProjectDir() / TEXT("Donnees/pietons_reseau.bin"))) || D.Num() < 12 || FMemory::Memcmp(D.GetData(), "CASP", 4) != 0) return false;
	FCasaLecture Lecture(D); Lecture.Position = 4;
	auto Lire = [&](void* Dest, int64 N) { Lecture.Lire(Dest, N); };
	uint32 NT, NL; Lire(&NT, 4); Lire(&NL, 4);
	if (!Lecture.Exiger(NT <= 2000000 && NL <= 8000000)) return false;
	int32 MaxNoeud = 0;
	for (uint32 i = 0; i < NT; ++i)
	{
		FTroncon T; uint32 A, B; uint16 N;
		Lire(&A, 4); Lire(&B, 4); Lire(&N, 2);
		if (!Lecture.Exiger(int64(N) * 8 <= Lecture.Reste() && A < 10000000 && B < 10000000)) { Troncons.Reset(); Grille.Reset(); return false; }
		T.A = A; T.B = B; T.Largeur = 0; T.Pts.SetNum(N); T.Cumul.SetNum(N);
		for (uint16 k = 0; k < N; ++k) { float XZ[2]; Lire(XZ, 8); T.Pts[k] = FVector2D(XZ[0], XZ[1]); }
		for (uint16 k = 1; k < N; ++k) T.Cumul[k] = T.Cumul[k - 1] + FVector2D::Distance(T.Pts[k], T.Pts[k - 1]);
		if (N) T.Cumul[0] = 0;
		T.Longueur = N ? T.Cumul.Last() : 0;
		const int32 Id = Troncons.Add(MoveTemp(T));
		const FTroncon& R = Troncons[Id];
		if (R.Pts.Num() < 2 || R.Longueur < 2.f) continue;
		TSet<int64> Vus;
		for (const FVector2D& Q : R.Pts) { const int64 K = Cle(FMath::FloorToInt(Q.X / CASE), FMath::FloorToInt(Q.Y / CASE)); if (!Vus.Contains(K)) { Vus.Add(K); Grille.FindOrAdd(K).Add(Id); } }
	}
	for (uint32 i = 0; i < NL; ++i)
	{
		uint32 TA, TB; uint8 BA, BB, X;
		Lire(&TA, 4); Lire(&BA, 1); Lire(&TB, 4); Lire(&BB, 1); Lire(&X, 1);
		if (!Lecture.Exiger(TA < NT && TB < NT)) break;
		Liens.FindOrAdd(int32(TA) * 2 + BA).Add({ int32(TB) * 2 + BB, X != 0 });
		Liens.FindOrAdd(int32(TB) * 2 + BB).Add({ int32(TA) * 2 + BA, X != 0 });
	}
	bReseau = Troncons.Num() > 0;
	UE_LOG(LogTemp, Display, TEXT("[pietons] réseau des trottoirs : %d trottoirs, %d liens"), Troncons.Num(), NL);
	return bReseau;
}

void ACasaPietons::Point(const FTroncon& T, float S, int32 Sens, int32 Cote, FVector2D& P, FVector2D& Dir) const
{
	const float Dist = Sens > 0 ? S : T.Longueur - S;
	int32 k = 1;
	while (k < T.Pts.Num() - 1 && T.Cumul[k] < Dist) ++k;
	const float L = FMath::Max(T.Cumul[k] - T.Cumul[k - 1], 0.001f);
	P = FMath::Lerp(T.Pts[k - 1], T.Pts[k], FMath::Clamp((Dist - T.Cumul[k - 1]) / L, 0.f, 1.f));
	Dir = (T.Pts[k] - T.Pts[k - 1]).GetSafeNormal() * float(Sens);
	const FVector2D Droite(-Dir.Y, Dir.X);
	if (!bReseau) P += Droite * float(Cote * Sens) * (T.Largeur / 2.f + 2.f);   // secours : bord de la chaussée + 2 m
}

void ACasaPietons::Apparaitre(const FVector2D& Joueur)
{
	if (Corps.Num() == 0) return;
	for (int32 essai = 0; essai < 10; ++essai)
	{
		const float Ang = Hasard.FRand() * 2.f * PI, R = bZoneDense ? Hasard.FRandRange(14.f, 70.f) : Hasard.FRandRange(APPARITION_MIN, APPARITION_MAX);
		const FVector2D C = Joueur + FVector2D(FMath::Cos(Ang), FMath::Sin(Ang)) * R;
		const TArray<int32>* Liste = Grille.Find(Cle(FMath::FloorToInt(C.X / CASE), FMath::FloorToInt(C.Y / CASE)));
		if (!Liste || !Liste->Num()) continue;
		const int32 Id = (*Liste)[Hasard.RandRange(0, Liste->Num() - 1)];
		const FTroncon& T = Troncons[Id];
		if (T.Longueur < 8.f) continue;
		const int32 Sens = Hasard.FRand() < 0.5f ? 1 : -1, Cote = Hasard.FRand() < 0.5f ? 1 : -1;
		const float S = Hasard.FRandRange(0.f, T.Longueur);
		FVector2D P, Dir; Point(T, S, Sens, Cote, P, Dir);
		// sol sous le point (trottoir), pas dans un bâtiment
		FHitResult H;
		const FVector X(P.X * 100.f, P.Y * 100.f, 0.f);
		if (!GetWorld()->LineTraceSingleByChannel(H, X + FVector(0, 0, 1500.f), X - FVector(0, 0, 1500.f), ECC_Visibility)) continue;
		if (H.ImpactPoint.Z > 200.f || H.ImpactNormal.Z < 0.75f) continue;   // toit, pente ou bord non praticable
		// Ne pas laisser SpawnActor pousser le piéton dans une jardinière ou sur un muret voisin.
		FCollisionQueryParams LibreQ;
		const FVector Centre = H.ImpactPoint + FVector(0, 0, 80.f);
		FHitResult Avant, Arriere;
		const FVector D(Dir, 0.f);
		const bool FermeAvant = GetWorld()->SweepSingleByObjectType(Avant, Centre, Centre + D * 200.f, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(35.f), LibreQ);
		const bool FermeArriere = GetWorld()->SweepSingleByObjectType(Arriere, Centre, Centre - D * 200.f, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(35.f), LibreQ);
		if (FermeAvant && FermeArriere) continue;
		if (bZoneDense && R < 40.f)
		{
			// (2026-12-01) près du joueur : pas d'apparition sous ses yeux
			if (APlayerController* PCv = UGameplayStatics::GetPlayerController(this, 0))
			{
				FVector Vue; FRotator Cap; PCv->GetPlayerViewPoint(Vue, Cap);
				if (FVector::DotProduct((H.ImpactPoint - Vue).GetSafeNormal2D(), Cap.Vector().GetSafeNormal2D()) > 0.15f) continue;
			}
		}
		FActorSpawnParameters SP; SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::DontSpawnIfColliding;
		ACasaPieton* G = GetWorld()->SpawnActor<ACasaPieton>(ACasaPieton::StaticClass(), H.ImpactPoint + FVector(0, 0, 95.f), FRotator(0, FMath::RadiansToDegrees(FMath::Atan2(Dir.Y, Dir.X)), 0), SP);
		if (!G) continue;
		if (!bAnciens && Foule.Charger())
		{
			// N'utiliser que les variantes deja prechargees : evite les FlushAsyncLoading qui faisaient laguer en roulant vite !
			const int32 MaxVar = FMath::Max(1, FMath::Min(NbVariantesPrechargees, Foule.Nombre()));
			Foule.Habiller(G, Hasard.RandRange(0, MaxVar - 1), Hasard.FRand());
		}
		else
		{
			G->GetMesh()->SetSkeletalMeshAsset(Corps[Hasard.RandRange(0, Corps.Num() - 1)]);
			if (Anim) G->GetMesh()->SetAnimInstanceClass(Anim);
		}
		G->GetCharacterMovement()->MaxWalkSpeed = Hasard.FRandRange(110.f, 160.f); G->VitesseMarche = G->GetCharacterMovement()->MaxWalkSpeed;
		if (bPluiePietons) G->GetCharacterMovement()->MaxWalkSpeed = G->VitesseMarche * 1.32f;
		// (2026-11-30, Sleeping Dogs V8 Lot P1) Attribution parapluie (pluie) ou smartphone (nuit)
		G->bAParapluie = (Hasard.FRand() < 0.48f);
		G->bATelephone = !G->bAParapluie && (Hasard.FRand() < 0.36f);
		static const FLinearColor TeintesParapluie[] = {
			FLinearColor(0.06f, 0.08f, 0.14f, 1.f), // bleu nuit
			FLinearColor(0.42f, 0.06f, 0.09f, 1.f), // bordeaux
			FLinearColor(0.10f, 0.10f, 0.11f, 1.f), // noir mat
			FLinearColor(0.07f, 0.28f, 0.22f, 1.f), // vert emeraude
			FLinearColor(0.76f, 0.68f, 0.52f, 1.f), // ecru
			FLinearColor(0.14f, 0.30f, 0.56f, 1.f)  // bleu roi
		};
		G->EquiperProps(MeshSphere, MeshCylindre, MeshCube, MatParapluie, MatManche, MatTel,
			TeintesParapluie[Hasard.RandRange(0, UE_ARRAY_COUNT(TeintesParapluie) - 1)], bPluiePietons, bNuitPietons);
		if (bRue)
		{
			// (2026-12-01) accessoires : sac plastique blanc / noir, cabas, sac à dos ; flâneurs arrêtés un moment
			const float Tirage = Hasard.FRand();
			if (!G->bAParapluie || !bPluiePietons)
			{
				if (Tirage < 0.16f && Sacs.IsValidIndex(0)) G->EquiperAccessoire(Sacs[0], Hasard.RandRange(0, 1));
				else if (Tirage < 0.30f && Sacs.IsValidIndex(1)) G->EquiperAccessoire(Sacs[1], Hasard.RandRange(0, 1));
				else if (Tirage < 0.42f && Sacs.IsValidIndex(2)) G->EquiperAccessoire(Sacs[2], 0);
				else if (Tirage < 0.56f && Sacs.IsValidIndex(3)) G->EquiperAccessoire(Sacs[3], 3);
			}
			if (Hasard.FRand() < (bZoneDense ? 0.22f : 0.12f)) G->Pause = Hasard.FRandRange(6.f, 22.f);
		}
		G->Troncon = Id; G->Sens = Sens; G->Cote = Cote; G->S = S;
		if (FermeAvant) { G->Sens = -Sens; G->S = T.Longueur - S; }
		G->DernierProgres = G->GetActorLocation();
        G->DernierePosition = G->GetActorLocation();
		Gens.Add(G);
		return;
	}
}

bool ACasaPietons::Suivant(ACasaPieton* G)
{
    if (bReseau)
    {
        const FVector2D Ici = FVector2D(G->GetActorLocation()) / 100.f;
        if (G->Prochain < 0)
        {
            const TArray<TPair<int32, bool>>* L = Liens.Find(G->Troncon * 2 + (G->Sens > 0 ? 1 : 0));
            if (!L || L->IsEmpty()) { G->Sens = -G->Sens; G->S = 0; return true; }   // bout de trottoir : demi-tour
            // coins plus souvent que traversées (on reste sur son trottoir), au hasard
            float Total = 0; for (const auto& C : *L) Total += C.Value ? 1.f : 2.5f;
            float Tirage = Hasard.FRand() * Total; int32 K = 0;
            for (; K < L->Num() - 1; ++K) { const float W = (*L)[K].Value ? 1.f : 2.5f; if (Tirage < W) break; Tirage -= W; }
            G->Prochain = (*L)[K].Key / 2; G->ProchainSens = ((*L)[K].Key & 1) ? -1 : 1; G->ProchainCote = (*L)[K].Value ? 1 : 0;
        }
        FVector2D Cible, D; Point(Troncons[G->Prochain], 0, G->ProchainSens, 0, Cible, D);
        if (G->ProchainCote && Circulation && !Circulation->PassageLibre(Ici, Cible))   // passage piéton : attendre un trou
        {
            G->Pause = .25f; G->SansProgres = 0; ++AttentesTraversee; return false;
        }
        G->Troncon = G->Prochain; G->Sens = G->ProchainSens; G->S = 0; G->Prochain = -1;
        ++Raccords; return true;
    }
    const FTroncon& T = Troncons[G->Troncon];
    const int32 N = G->Sens > 0 ? T.B : T.A;
    const FVector2D Ici = FVector2D(G->GetActorLocation()) / 100.f;
    if (G->Prochain < 0)
    {
        FVector2D Fin, Direction; Point(T, T.Longueur, G->Sens, G->Cote, Fin, Direction);
        double Meilleur = TNumericLimits<double>::Max();
        for (int32 Id : ParNoeud[N])
        {
            if (Id == G->Troncon) continue;
            const FTroncon& U = Troncons[Id];
            const int32 Sens = U.A == N ? 1 : -1;
            for (int32 Cote : {1, -1})
            {
                FVector2D P, D; Point(U, 0, Sens, Cote, P, D);
                const double Score = FVector2D::Distance(P, Ici) + 2 * (1 - FVector2D::DotProduct(Direction, D));
                if (Score < Meilleur) { Meilleur = Score; G->Prochain = Id; G->ProchainSens = Sens; G->ProchainCote = Cote; }
            }
        }
        if (G->Prochain < 0) { G->Sens = -G->Sens; G->S = 0; return true; }
    }
    FVector2D Cible, D; Point(Troncons[G->Prochain], 0, G->ProchainSens, G->ProchainCote, Cible, D);
    if (Circulation && !Circulation->PassageLibre(Ici, Cible))
    {
        G->Pause = .25f; G->SansProgres = 0; ++AttentesTraversee; return false;
    }
    G->Troncon = G->Prochain; G->Sens = G->ProchainSens; G->Cote = G->ProchainCote; G->S = 0; G->Prochain = -1;
    ++Raccords; return true;
}

FVector ACasaPietons::KlaxonPos = FVector::ZeroVector;
double ACasaPietons::KlaxonTemps = -100.0;
TWeakObjectPtr<ACasaPieton> ACasaPietons::TelegraphieCourante;

ACasaPieton* ACasaPietons::TrouverCibleCombat(UWorld* Monde, const FVector& Pos, const FVector& Dir, float Rayon)
{
	if (!Monde) return nullptr;
	const FVector Dir2D = Dir.GetSafeNormal2D();
	ACasaPieton* Meilleur = nullptr;
	float MeilleurScore = 1e9f;
	for (TActorIterator<ACasaPieton> It(Monde); It; ++It)
	{
		ACasaPieton* P = *It;
		if (!IsValid(P) || P->EstRagdoll()) continue;
		const FVector Delta = P->GetActorLocation() - Pos;
		const float Dist = Delta.Size2D();
		if (Dist > Rayon || FMath::Abs(Delta.Z) > 140.f) continue;
		const float Dot = Dir2D.IsNearlyZero() ? 1.f : FVector::DotProduct(Delta.GetSafeNormal2D(), Dir2D);
		if (Dot < -0.25f && Dist > 120.f) continue;
		const float Score = (Dist / FMath::Max(1.f, Rayon)) - Dot * 0.65f - (P->bHostile ? 0.35f : 0.f);
		if (Score < MeilleurScore) { MeilleurScore = Score; Meilleur = P; }
	}
	return Meilleur;
}

ACasaPieton* ACasaPietons::AttaquantEnTelegraphie()
{
	return (TelegraphieCourante.IsValid() && TelegraphieCourante->EstEnTelegraphie()) ? TelegraphieCourante.Get() : nullptr;
}

void ACasaPietons::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Troncons.Num() == 0) return;
    if (!Circulation) for (TActorIterator<ACasaCirculation> It(GetWorld()); It; ++It) { Circulation = *It; break; }
	if (!Ambiance.IsValid()) for (TActorIterator<ACasaAmbiance> It(GetWorld()); It; ++It) { Ambiance = *It; break; }
	if (!Lumiere.IsValid()) for (TActorIterator<ACasaLumiere> It(GetWorld()); It; ++It) { Lumiere = *It; break; }
	const bool bPluie = Ambiance.IsValid() && Ambiance->EstPluieActive();
	const bool bNuit = Lumiere.IsValid() && Lumiere->EstNuit();
	if (bPluie != bPluiePietons || bNuit != bNuitPietons)
	{
		bPluiePietons = bPluie;
		bNuitPietons = bNuit;
		for (ACasaPieton* G : Gens)
			if (IsValid(G))
			{
				if (!G->EstRagdoll() && G->Peur <= 0.f)
					G->GetCharacterMovement()->MaxWalkSpeed = G->VitesseMarche * (bPluiePietons ? 1.32f : 1.f);
				G->MajProps(bPluiePietons, bNuitPietons);
			}
	}
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	APawn* Joueur = PC ? PC->GetPawn() : nullptr;
	if (!Joueur) return;
	const FVector PJ3 = Joueur->GetActorLocation();
	const FVector2D PJ(PJ3.X / 100.f, PJ3.Y / 100.f);
	// (2026-12-01, rues et façades) zone dense : plus de monde, plus près
	NombreCible = NOMBRE; bZoneDense = false;
	for (int32 z = 0; z < ZonesDenses.Num(); ++z)
	{
		const FVector4& Zo = ZonesDenses[z];
		if (PJ.X >= Zo.X && PJ.X <= Zo.Z && PJ.Y >= Zo.Y && PJ.Y <= Zo.W) { NombreCible = FMath::Max(NombreCible, NombresZones[z]); bZoneDense = true; }
	}
	const float Disparition = bZoneDense ? 105.f : DISPARITION;
	for (int32 i = Gens.Num() - 1; i >= 0; --i)
	{
		ACasaPieton* G = Gens[i];
		bool PiegeLoin = false;
		if (IsValid(G) && G->Reprises >= 4 && FVector::Dist2D(G->GetActorLocation(), PJ3) > 2000.f)
		{
			FVector Vue; FRotator Cap; PC->GetPlayerViewPoint(Vue, Cap);
			PiegeLoin = FVector::DotProduct((G->GetActorLocation() - Vue).GetSafeNormal(), Cap.Vector()) < 0.f || !PC->LineOfSightTo(G);
		}
		if (!IsValid(G) || FVector2D::Distance(FVector2D(G->GetActorLocation()) / 100.f, PJ) > Disparition || G->GetActorLocation().Z < -2000.f || PiegeLoin)
		{
			if (IsValid(G)) { if (AController* C = G->GetController()) C->Destroy(); G->Destroy(); }
			Gens.RemoveAtSwap(i);
		}
	}
	const double Maintenant = GetWorld()->GetTimeSeconds();
	if (Gens.Num() < NombreCible && Maintenant >= ProchainSpawn)
	{
		ProchainSpawn = Maintenant + (bZoneDense ? 0.07 : 0.15);
		Apparaitre(PJ);
	}
	if (bRue)
	{
		// (2026-12-01, rues et façades) regard : à moins de 3,5 m, le joueur à pied devant eux -> ils tournent la tête
		const FVector TeteJ = PJ3 + FVector(0.f, 0.f, 65.f);
		const bool bAPied = !Joueur->GetClass()->ImplementsInterface(UCasaVehicule::StaticClass());
		const bool bQualite = Maintenant >= ProchaineQualite;
		if (bQualite) ProchaineQualite = Maintenant + 0.4;
		FVector Vue = PJ3; FRotator CapV;
		if (bQualite && PC) PC->GetPlayerViewPoint(Vue, CapV);
		for (ACasaPieton* G : Gens)
		{
			if (!IsValid(G)) continue;
			if (UCasaAnimPieton* A = Cast<UCasaAnimPieton>(G->GetMesh()->GetAnimInstance()))
			{
				const FVector D = TeteJ - G->GetActorLocation();
				const bool bVoit = bAPied && !G->EstRagdoll() && !G->bHostile && G->Peur <= 0.f && D.SizeSquared2D() < FMath::Square(350.f)
					&& FVector::DotProduct(D.GetSafeNormal2D(), G->GetActorForwardVector()) > -0.15f;
				A->Regard = TeteJ; A->RegardActif = bVoit ? 1.f : 0.f;
			}
			// pleine qualité (LOD automatique, LOD0 de près) jusqu'à 25 m de la caméra, LOD1 forcé au-delà (2026-11-28)
			if (bQualite)
			{
				const bool bPleine = FVector::DistSquared(Vue, G->GetActorLocation()) < FMath::Square(2500.f);
				if (bPleine != G->bPleineQualite)
				{
					G->bPleineQualite = bPleine;
					TArray<USkeletalMeshComponent*> Sk; G->GetComponents<USkeletalMeshComponent>(Sk);
					for (USkeletalMeshComponent* C : Sk) C->SetForcedLOD(bPleine ? 0 : 2);
				}
			}
		}
	}
	// (2026-11-16) dangers pour les passants : klaxon à moins de 18 m (2 s), voiture du joueur qui arrive vite (> 20 km/h,
	// à moins de 10 m devant elle) ou qui les frôle (< 3,5 m, > 8 km/h) : ils fuient en courant, à l'écart de sa trajectoire
	const bool bKlaxon = Maintenant - KlaxonTemps < 0.25;
	const FVector VJ = Joueur->GetVelocity();
	// (2026-11-21) interface au lieu de IsA<ACasaVoiture> : le gestionnaire de foule ne depend plus de la classe du vehicule.
	const bool bVoiture = Joueur->GetClass()->ImplementsInterface(UCasaVehicule::StaticClass());
	TelegraphieCourante.Reset();
	if (AttaquantActif.IsValid() && (AttaquantActif->EstRagdoll() || !AttaquantActif->bHostile))
		AttaquantActif.Reset();
	for (ACasaPieton* G : Gens)
	{
		if (G->EstRagdoll()) continue;   // plus d'IA ni de fuite pendant la chute (vidéos CodeLikeMe)
		const FVector Pos = G->GetActorLocation();
		// (2026-11-30, Sleeping Dogs V10 Lot P3) IA combat melee avec jeton d'attaque unique + telegraphie rouge
		if (G->bHostile)
		{
			const float DistJ = FVector::Dist2D(Pos, PJ3);
			if (bVoiture || DistJ > 2200.f)
			{
				G->bHostile = false;
				G->TempsTelegraphie = 0.f;
				G->GetCharacterMovement()->MaxWalkSpeed = G->VitesseMarche * (bPluiePietons ? 1.32f : 1.f);
				if (AttaquantActif.Get() == G) AttaquantActif.Reset();
				G->MajProps(bPluiePietons, bNuitPietons);
			}
			else
			{
				if (!AttaquantActif.IsValid()) AttaquantActif = G;
				const FVector VersJ = (PJ3 - Pos).GetSafeNormal2D();
				if (!VersJ.IsNearlyZero() && G->Bouscule <= 0.f)
					G->SetActorRotation(FMath::RInterpTo(G->GetActorRotation(), VersJ.Rotation(), Dt, 9.f));
				if (AttaquantActif.Get() == G)
				{
					if (G->TempsTelegraphie > 0.f)
					{
						G->TempsTelegraphie -= Dt;
						if (DistJ > 105.f)
						{
							G->GetCharacterMovement()->MaxWalkSpeed = 300.f;
							G->AddMovementInput(VersJ, 1.f);
						}
						if (G->TempsTelegraphie > 0.f)
						{
							TelegraphieCourante = G;
						}
						else
						{
							G->TempsFrappeEnnemi = 0.34f;
							if (DistJ < 185.f)
								if (ACasaControleur* CasaPC = Cast<ACasaControleur>(PC)) CasaPC->NotifierCoupRecu(Pos);
							G->CooldownAttaque = FMath::FRandRange(1.25f, 1.85f);
							AttaquantActif.Reset();
						}
					}
					else
					{
						G->CooldownAttaque -= Dt;
						G->GetCharacterMovement()->MaxWalkSpeed = 320.f;
						if (DistJ > 145.f) G->AddMovementInput(VersJ, 1.f);
						else if (G->CooldownAttaque <= 0.f && G->Bouscule <= 0.f)
						{
							G->TempsTelegraphie = 0.68f;
							TelegraphieCourante = G;
							UE_LOG(LogTemp, Display, TEXT("[combat] telegraphie rouge %s"), *G->GetName());
						}
					}
				}
				else
				{
					G->GetCharacterMovement()->MaxWalkSpeed = 230.f;
					const FVector Tang(-VersJ.Y, VersJ.X, 0.f);
					if (DistJ > 260.f) G->AddMovementInput((VersJ + Tang * 0.45f).GetSafeNormal2D(), 1.f);
					else if (DistJ < 175.f) G->AddMovementInput((-VersJ + Tang * 0.60f).GetSafeNormal2D(), 1.f);
					else G->AddMovementInput(Tang, 0.7f);
				}
				continue;
			}
		}
		FVector Menace = FVector::ZeroVector;
		if (bKlaxon && FVector::Dist2D(Pos, KlaxonPos) < 1800.f && G->Peur <= 0.f) { Menace = Pos - KlaxonPos; G->Peur = FMath::FRandRange(1.6f, 2.6f); }
		// (2026-11-30, Sleeping Dogs V8 Lot P1) Bousculade directionnelle a pied au contact du joueur
		if (!bVoiture && VJ.Size2D() > 110.f && G->CooldownBouscule <= 0.f && G->Peur <= 0.f)
		{
			const FVector EcartJ = Pos - PJ3;
			if (EcartJ.SizeSquared2D() < FMath::Square(92.f) && FMath::Abs(EcartJ.Z) < 120.f)
			{
				G->DirBouscule = EcartJ.GetSafeNormal2D();
				if (G->DirBouscule.IsNearlyZero()) G->DirBouscule = VJ.GetSafeNormal2D();
				G->Bouscule = 0.55f;
				G->CooldownBouscule = 2.6f;
				G->Pause = 0.45f;
				if (SonBousculade)
					UGameplayStatics::PlaySoundAtLocation(this, SonBousculade, Pos, 0.48f, FMath::FRandRange(0.90f, 1.12f));
			}
		}
		if (bVoiture && VJ.Size2D() > 220.f)
		{
			const FVector D = Pos - PJ3; const float Dist = D.Size2D();
			const float Devant = FVector::DotProduct(D.GetSafeNormal2D(), VJ.GetSafeNormal2D());
			if ((Dist < 1000.f && Devant > .55f) || (Dist < 350.f && VJ.Size2D() > 220.f))
			{
				// s'écarter perpendiculairement à la trajectoire, du côté où l'on est déjà
				const FVector N = FVector(-VJ.Y, VJ.X, 0).GetSafeNormal();
				Menace = N * FMath::Sign(FVector::DotProduct(D, N) + .01f) + D.GetSafeNormal2D() * .3f;
				G->Peur = FMath::Max(G->Peur, FMath::FRandRange(2.2f, 3.2f));
			}
		}
		if (!Menace.IsNearlyZero()) G->FuirDir = Menace.GetSafeNormal2D();
		if (G->Peur > 0.f)
		{
			G->Peur -= Dt; G->Pause = 0.f;
			G->GetCharacterMovement()->MaxWalkSpeed = G->Peur > 0.f ? 430.f : G->VitesseMarche;
			if (G->Peur > 0.f)
			{
				FVector Fuite = G->FuirDir;
				if (bReseau && Troncons.IsValidIndex(G->Troncon))   // fuir le long du trottoir, pas sur la chaussée
				{
					FVector2D P, Dir; Point(Troncons[G->Troncon], G->S, G->Sens, 0, P, Dir);
					const FVector T3(Dir, 0.f); const float Sg = FMath::Sign(FVector::DotProduct(T3, G->FuirDir) + .01f);
					const FVector2D Ecart = P - FVector2D(Pos) / 100.f;
					Fuite = (T3 * Sg + FVector(Ecart, 0.f) * .5f).GetSafeNormal2D();
				}
				G->AddMovementInput(Fuite, 1.f);
			}
		}
	}
	for (ACasaPieton* G : Gens)
	{
		if (G->EstRagdoll() || G->Peur > 0.f || G->bHostile) continue;
		const FVector Position = G->GetActorLocation();
        DistanceMarchee += FMath::Min(100.f, float(FVector::Dist2D(Position, G->DernierePosition))) / 100.f;
        G->DernierePosition = Position;
        if (G->Pause > 0.f) { G->Pause -= Dt; continue; }
		const FTroncon& Avant = Troncons[G->Troncon];
        const float Projection = CasaRoute::Projection(Avant.Pts, Avant.Cumul, FVector2D(Position) / 100.f, bReseau ? 0.f : G->Cote * (Avant.Largeur / 2 + 2));
        G->S = FMath::Max(G->S, G->Sens > 0 ? Projection : Avant.Longueur - Projection);
        FVector2D Fin, DF; Point(Avant, Avant.Longueur, G->Sens, G->Cote, Fin, DF);
        if (G->S > Avant.Longueur - .8f && FVector2D::Distance(Fin, FVector2D(Position) / 100) < 1.2f)
        {
            if (!Suivant(G)) continue;
            if (Hasard.FRand() < .08f) { G->Pause = Hasard.FRandRange(2.f, 5.f); continue; }
        }
        const FTroncon& T = Troncons[G->Troncon];
        const FVector Ici = G->GetActorLocation();
		if (FVector::DistSquared2D(Ici, G->DernierProgres) > FMath::Square(35.f))
		{
			G->DernierProgres = Ici; G->SansProgres = 0.f; G->Reprises = 0;
		}
		else G->SansProgres += FMath::Min(Dt, 0.1f);
		if (G->SansProgres > 3.f)
		{
			// Repartir sur le même trottoir sans déplacer artificiellement le personnage.
			G->Sens = -G->Sens; G->S = FMath::Clamp(T.Longueur - G->S, 0.f, T.Longueur);
			G->SansProgres = 0.f; G->DernierProgres = Ici; ++G->Reprises; ++TotalReprises; G->Prochain = -1;
			UE_LOG(LogTemp, Display, TEXT("[pietons] reprise %s sans teleportation, troncon %d s=%.1f/%.1f position=%s"), *G->GetName(), G->Troncon, G->S, T.Longueur, *Ici.ToString());
		}
        FVector2D Cible, Dir; Point(T, FMath::Min(G->S + 3.f, T.Longueur), G->Sens, G->Cote, Cible, Dir);
        FVector2D Vers = Cible - FVector2D(Ici) / 100.f;
		// s'écarte du joueur (et de sa voiture)
		const FVector2D Loin = FVector2D(Ici) / 100.f - PJ;
		if (Loin.Size() < 4.f) Vers += Loin.GetSafeNormal() * 3.f;
		// Anticiper les murs et le mobilier au-dessus de la hauteur de marche ; CharacterMovement garde les collisions.
		FVector Direction(Vers.GetSafeNormal(), 0.f);
        G->DetourRestant = FMath::Max(0.f, G->DetourRestant - Dt);
        if (G->DetourRestant > 0) Direction = G->Detour;
		// (2026-11-21, tutoriel Unreal University, point 2) huit sweeps par pieton et par image etaient le
		// plus gros cout du gestionnaire. On sonde desormais a 5 Hz et on reutilise le detour entre deux passes.
		FVector Choisie = Direction;
		if (G->DetourRestant <= 0.f && Maintenant >= G->ProchainEvitement)
		{
			G->ProchainEvitement = Maintenant + 0.2;
			FCollisionQueryParams Q(NAME_None, false, G);
			const FVector Origine = Ici + FVector(0, 0, -G->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 80.f);
			float Meilleur = -1.f;
			for (float Angle : { 0.f, 40.f, -40.f, 75.f, -75.f, 120.f, -120.f, 180.f })
			{
				const FVector D = Direction.RotateAngleAxis(Angle, FVector::UpVector);
				FHitResult Obstacle;
				bool Bloque = GetWorld()->SweepSingleByChannel(Obstacle, Origine, Origine + D * 150.f, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(32.f), Q);
				if (Cast<ICasaCibleHeurt>(Obstacle.GetActor())) Bloque = false; // RVO et les capsules règlent l'évitement mutuel
				if (Angle == 0.f && !Bloque) { Choisie = D; break; } // score maximal : inutile de lancer les sept autres sondes
				const float Libre = Bloque ? Obstacle.Time : 1.f;
				const float Score = Libre - FMath::Abs(Angle) / 180.f;
				if (Libre > 0.35f && Score > Meilleur) { Meilleur = Score; Choisie = D; }
			}
			if (!Choisie.IsNearlyZero() && FVector::DotProduct(Choisie, Direction) < .95f)
			{ G->Detour = Choisie; G->DetourRestant = 1.5f; }
		}
		G->AddMovementInput(Choisie, 1.f);
	}
}

void ACasaPietons::EndPlay(const EEndPlayReason::Type Raison)
{
    FString Dossier;
    if (FParse::Value(FCommandLine::Get(), TEXT("CasaValidationSortie="), Dossier))
    {
        const FString Json = FString::Printf(TEXT("{\"distance_marchee_m\":%.2f,\"reprises\":%d,\"raccords\":%d,\"attentes_traversee\":%d,\"pietons\":%d}"), DistanceMarchee, TotalReprises, Raccords, AttentesTraversee, Gens.Num());
        FFileHelper::SaveStringToFile(Json, *(Dossier / TEXT("pietons.json")));
    }
    Super::EndPlay(Raison);
}
