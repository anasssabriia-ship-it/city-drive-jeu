#include "CasaInstances.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "CasaLecture.h"
#include "CasaReglesRoute.h"
#include "CasaLumiere.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"

namespace
{
	// distance d'affichage par sorte (m) et ombre portée
	void Reglage(const FString& Sorte, float& Rayon, bool& bOmbre, bool& bCollision)
	{
		Rayon = 250.f; bOmbre = true; bCollision = false;
		// systèmes du jeu (export --systemes) : bâtiments détaillés, école, garde-corps : on ne les traverse pas
		if (Sorte == TEXT("batiment")) { Rayon = 1500.f; bCollision = true; return; }
		if (Sorte.StartsWith(TEXT("kit_"))) { Rayon = 600.f; bCollision = true; return; }
		if (Sorte == TEXT("garde_corps")) { Rayon = 300.f; bCollision = true; return; }
		if (Sorte.StartsWith(TEXT("median_palm"))) { Rayon = 420.f; return; }
		if (Sorte == TEXT("gazon_brins")) { Rayon = 45.f; bOmbre = false; return; }   // touffes d'herbe des terre-pleins (boulevards.py)
		if (Sorte.StartsWith(TEXT("median_agave"))) { Rayon = 180.f; bOmbre = false; return; }
		if (Sorte.StartsWith(TEXT("median_"))) { Rayon = 340.f; return; }
		if (Sorte.StartsWith(TEXT("tree_pit"))) { Rayon = 140.f; bOmbre = false; }
		else if (Sorte.StartsWith(TEXT("tree"))) Rayon = 450.f;                      // arbres de rue, palmiers
		else if (Sorte.StartsWith(TEXT("streetlight"))) { Rayon = 360.f; bOmbre = false; }
		else if (Sorte.StartsWith(TEXT("trafficlight"))) { Rayon = 280.f; bOmbre = false; }
		else if (Sorte == TEXT("bin") || Sorte == TEXT("bench")) { Rayon = 150.f; bOmbre = (Sorte == TEXT("bench")); }
		else if (Sorte.StartsWith(TEXT("sign"))) { Rayon = 180.f; bOmbre = false; }
	}
}

ACasaInstances::ACasaInstances()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Racine"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

bool ACasaInstances::Charger(const FString& Fichier)
{
	TArray<uint8> D;
	if (!FFileHelper::LoadFileToArray(D, *Fichier)) { UE_LOG(LogTemp, Warning, TEXT("[casa] instances : %s introuvable"), *Fichier); return false; }
	if (D.Num() < 12 || FMemory::Memcmp(D.GetData(), "CASI", 4) != 0) return false;
	FCasaLecture Lecture(D); Lecture.Position = 4;
	auto Lire = [&](void* Dest, int64 N) { Lecture.Lire(Dest, N); };
	auto Chaine = [&]() { return Lecture.Chaine(); };
	uint32 Version = 0, N = 0; Lire(&Version, 4); Lire(&N, 4);
	if (!Lecture.Exiger(Version == 1 && N <= 10000)) return false;
	int64 Total = 0;
	for (uint32 m = 0; m < N; ++m)
	{
		FModele& Mo = Modeles.AddDefaulted_GetRef();
		Mo.Nom = Chaine(); Mo.Sorte = Chaine();
		uint32 Nb = 0; Lire(&Nb, 4);
		if (!Lecture.Exiger(int64(Nb) * 48 <= Lecture.Reste())) { Modeles.Reset(); Maillages.Reset(); return false; }
		Reglage(Mo.Sorte, Mo.Rayon, Mo.bOmbre, Mo.bCollision);
		Mo.Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Casa/Modeles/%s.%s"), *Mo.Nom, *Mo.Nom));
		if (Mo.Mesh) { Maillages.Add(Mo.Mesh); ModelesRemplaces.Add(Mo.Mesh); }
        if (Mo.Mesh && (Mo.Sorte == TEXT("trafficlight_A") || Mo.Sorte == TEXT("trafficlight_B")))
        {
            Mo.GroupeA = Mo.Sorte.EndsWith(TEXT("_A"));
            UMaterialInterface* Base = Mo.Mesh->GetMaterial(0);
            FLinearColor Teinte = FLinearColor::White;
            if (Base && Base->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Tint")), Teinte))
                Mo.Couleur = int32(CasaRoute::CouleurLampe(Teinte));
            else { const float Haut = Mo.Mesh->GetBoundingBox().Max.Z; Mo.Couleur = Haut > 555 ? 2 : Haut > 525 ? 1 : 0; }
            Mo.TeinteLampe = Teinte;
            Mo.Lampe = UMaterialInstanceDynamic::Create(Base, this);
            if (Mo.Lampe) Lampes.Add(Mo.Lampe);
        }
        // (2026-11-29) Lampadaires de rue : la tete lumineuse (Min.Z > 260 cm) s'allume automatiquement la nuit (0 lumiere dynamique)
        if (Mo.Mesh && (Mo.Sorte.StartsWith(TEXT("streetlight")) || Mo.Sorte == TEXT("median_lamp")))
        {
            const FBox B = Mo.Mesh->GetBoundingBox();
            if (B.Min.Z > 260.f || Mo.Sorte == TEXT("median_lamp"))
            {
                if (UMaterialInterface* Base = Mo.Mesh->GetMaterial(0))
                {
                    Mo.bLampadaire = true;
                    if (Mo.Sorte == TEXT("median_lamp"))
                    {
                        // (2026-12-01, bugs nuit) un seul matériau pour tout le lampadaire colonne : l'allumer rendait tout le fût
                        // émissif (« sabre laser »). M_Casa_LampeTete = M_Casa_Maitre dont l'émission est masquée par la hauteur
                        // locale : seule la tête (au-dessus de ~91 % de la hauteur, profil du maillage) s'allume.
                        UMaterialInterface* Tete = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Lumiere/M_Casa_LampeTete.M_Casa_LampeTete"));
                        UMaterialInstance* BaseMI = Cast<UMaterialInstance>(Base);
                        if (Tete && BaseMI)
                        {
                            Mo.Lampe = UMaterialInstanceDynamic::Create(Tete, this);
                            if (Mo.Lampe)
                            {
                                Mo.Lampe->CopyParameterOverrides(BaseMI);
                                Mo.Lampe->SetScalarParameterValue(TEXT("MasqueZ"), B.Min.Z + 0.905f * (B.Max.Z - B.Min.Z));
                                Mo.Lampe->SetScalarParameterValue(TEXT("MasqueFondu"), FMath::Max(1.f, 0.012f * (B.Max.Z - B.Min.Z)));
                            }
                        }
                        else
                        {
                            // sans le matériau masqué : on n'allume pas plutôt que d'allumer tout le fût
                            Mo.bLampadaire = false;
                            UE_LOG(LogTemp, Warning, TEXT("[casa] median_lamp : M_Casa_LampeTete absent, lampadaire colonne laissé éteint"));
                        }
                    }
                    else Mo.Lampe = UMaterialInstanceDynamic::Create(Base, this);
                    if (Mo.Lampe) Lampes.Add(Mo.Lampe);
                }
            }
        }
		Mo.Transforms.SetNum(Nb);
		for (uint32 i = 0; i < Nb; ++i)
		{
			float F[12]; Lire(F, sizeof(F));
			const FMatrix M(FPlane(F[0], F[1], F[2], 0), FPlane(F[3], F[4], F[5], 0), FPlane(F[6], F[7], F[8], 0), FPlane(F[9], F[10], F[11], 1));
			Mo.Transforms[i] = FTransform(M);
			Mo.Cases.FindOrAdd(Cle(FMath::FloorToInt(F[9] / Case), FMath::FloorToInt(F[10] / Case))).Add(i);
		}
		Total += Nb;
		if (!Mo.Mesh) UE_LOG(LogTemp, Warning, TEXT("[casa] instances : modèle %s absent"), *Mo.Nom);
	}
	UE_LOG(LogTemp, Display, TEXT("[casa] instances : %d modèles, %lld objets"), Modeles.Num(), Total);
	return true;
}

void ACasaInstances::TetesLampadaires(TArray<FVector>& Sortie) const
{
	for (const FModele& Mo : Modeles)
	{
		if (!Mo.Mesh || !Mo.bLampadaire) continue;
		const FBox B = Mo.Mesh->GetBoundingBox();
		// streetlight* : maillage de la tête seule -> sous la tête ; median_lamp (colonne de 9 m, lanterne au sommet) : ~93 % de la hauteur
		const FVector Local(B.GetCenter().X, B.GetCenter().Y, Mo.Sorte == TEXT("median_lamp") ? B.Min.Z + 0.93f * (B.Max.Z - B.Min.Z) : B.Min.Z);
		for (const FTransform& T : Mo.Transforms) Sortie.Add(T.TransformPosition(Local));
	}
}

void ACasaInstances::BeginPlay()
{
	Super::BeginPlay();
	FString Fichier = FPaths::ProjectDir() / TEXT("Donnees/instances.bin");
	FParse::Value(FCommandLine::Get(), TEXT("CasaInstances="), Fichier);
	Charger(Fichier);
}

void ACasaInstances::EndPlay(const EEndPlayReason::Type Raison)
{
    SetActorTickEnabled(false);
    // Release runtime instances and their CPU grids while the world and allocator are alive.
    for (UHierarchicalInstancedStaticMeshComponent* C : Composants)
        if (IsValid(C)) C->DestroyComponent();
    Composants.Reset();
    for (FModele& Mo : Modeles)
    {
        Mo.Poses.Empty(); Mo.Cases.Empty(); Mo.Transforms.Empty();
    }
    Modeles.Empty();
    ModelesRemplaces.Empty(); AnciensDesactives.Empty(); Lampes.Reset(); Maillages.Reset();
    Super::EndPlay(Raison);
}

void ACasaInstances::DesactiverAnciens()
{
    // (2026-11-28) Evite un scan complet de tous les StaticMeshActors 4x/s : ne scanne que si le
    // nombre d'acteurs du monde a change (ex. chargement d'une cellule World Partition).
    const int32 NbActeurs = GetWorld() ? GetWorld()->GetActorCount() : -1;
    if (NbActeurs == DernierNbActeurs) return;
    DernierNbActeurs = NbActeurs;
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
    {
        TInlineComponentArray<UStaticMeshComponent*> Elements(*It);
        for (UStaticMeshComponent* C : Elements)
        {
            if (!C || !ModelesRemplaces.Contains(C->GetStaticMesh()) || AnciensDesactives.Contains(C)) continue;
            C->SetVisibility(false, true); C->SetHiddenInGame(true, true);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false);
            AnciensDesactives.Add(C);
        }
    }
    if (AnciensDesactives.Num() != DernierCompteAnciens)
    {
        DernierCompteAnciens = AnciensDesactives.Num();
        UE_LOG(LogTemp, Display, TEXT("[instances] %d anciens composants remplaces sans doublons"), DernierCompteAnciens);
    }
}

void ACasaInstances::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Attente -= DeltaSeconds;
	AttenteAnciens -= DeltaSeconds;
	if (Attente > 0.f || Modeles.Num() == 0) return;
	Attente = 0.25f;
	if (AttenteAnciens <= 0.f) { AttenteAnciens = 3.0f; DesactiverAnciens(); }
	if (!Lumiere.IsValid())
		for (TActorIterator<ACasaLumiere> It(GetWorld()); It; ++It) { Lumiere = *It; break; }
	const bool bNuit = Lumiere.IsValid() && Lumiere->EstNuit();
	const bool bChangeNuit = !bNuitInit || (bNuit != bNuitLampes);
	if (bChangeNuit) { bNuitInit = true; bNuitLampes = bNuit; }
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC) return;
	FVector Vue; FRotator Rot; PC->GetPlayerViewPoint(Vue, Rot);
	int32 Budget = 40;   // composants créés par passage (pas d à-coups)
	for (FModele& Mo : Modeles)
	{
		if (!Mo.Mesh) continue;
        if (Mo.Lampe && !Mo.bLampadaire)
        {
            const int32 Etat = int32(CasaRoute::Feu(Mo.GroupeA, GetWorld()->GetTimeSeconds()));
            if (Etat != Mo.EtatFeu)
            {
                Mo.EtatFeu = Etat;
                Mo.Lampe->SetScalarParameterValue(TEXT("EmissiveIntensity"), Etat == Mo.Couleur ? 2.5f : 0.f);
                Mo.Lampe->SetVectorParameterValue(TEXT("Tint"), Etat == Mo.Couleur ? Mo.TeinteLampe : Mo.TeinteLampe * .08f);
            }
        }
        else if (Mo.Lampe && Mo.bLampadaire && bChangeNuit)
        {
            Mo.Lampe->SetVectorParameterValue(TEXT("Emissive"), bNuit ? FLinearColor(1.0f, 0.72f, 0.28f) : FLinearColor::Black);
            Mo.Lampe->SetScalarParameterValue(TEXT("EmissiveIntensity"), bNuit ? 26.f : 0.f);
        }
		const float R = Mo.Rayon * 100.f;
		// retirer les cases trop loin
		for (auto It = Mo.Poses.CreateIterator(); It; ++It)
		{
			const int32 X = int32(It->Key >> 32), Y = int32(uint32(It->Key));
			const FVector2D C((X + 0.5f) * Case, (Y + 0.5f) * Case);
			if (FVector2D::Distance(C, FVector2D(Vue)) > R + Case * 1.5f)
			{
				Composants.Remove(It->Value); It->Value->DestroyComponent(); It.RemoveCurrent();
			}
		}
		// poser les cases proches
		const int32 N = FMath::CeilToInt(R / Case);
		const int32 X0 = FMath::FloorToInt(Vue.X / Case), Y0 = FMath::FloorToInt(Vue.Y / Case);
		for (int32 dx = -N; dx <= N && Budget > 0; ++dx)
			for (int32 dy = -N; dy <= N && Budget > 0; ++dy)
			{
				const int64 K = Cle(X0 + dx, Y0 + dy);
				if (Mo.Poses.Contains(K)) continue;
				const TArray<int32>* Indices = Mo.Cases.Find(K);
				if (!Indices) continue;
				const FVector2D C((X0 + dx + 0.5f) * Case, (Y0 + dy + 0.5f) * Case);
				if (FVector2D::Distance(C, FVector2D(Vue)) > R + Case * 0.75f) continue;
				UHierarchicalInstancedStaticMeshComponent* H = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
				H->SetStaticMesh(Mo.Mesh);
                if (Mo.Lampe) H->SetMaterial(0, Mo.Lampe);
				H->SetMobility(EComponentMobility::Static);
				if (Mo.bCollision) { H->SetCollisionProfileName(TEXT("BlockAll")); H->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics); }
				else H->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				H->SetCastShadow(Mo.bOmbre);
				H->SetCullDistances(0, int32(R));
				H->SetupAttachment(RootComponent);
				H->RegisterComponent();
				TArray<FTransform> T; T.Reserve(Indices->Num());
				for (int32 i : *Indices) T.Add(Mo.Transforms[i]);
				H->AddInstances(T, false, true);
				Mo.Poses.Add(K, H); Composants.Add(H);
				--Budget;
			}
	}
}
