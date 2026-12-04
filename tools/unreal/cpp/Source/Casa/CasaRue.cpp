#include "CasaRue.h"
#include "CasaLumiere.h"
#include "Components/DecalComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"

namespace
{
	// maillages du kit (ordre de Maillages)
	enum EKit { CLIM, APPLIQUE, COMPTEUR, BOITIER, COFFRE, GLISSIERE, RIDEAU, CABLE, DESCENTE, AFFICHE0, PLAQUE0 = AFFICHE0 + 6, BOUTIQUE0 = PLAQUE0 + 4, NB_KIT = BOUTIQUE0 + 8 };
	const TCHAR* NomsKit[] = { TEXT("clim"), TEXT("applique"), TEXT("compteur"), TEXT("boitier"), TEXT("coffre"), TEXT("glissiere"), TEXT("rideau"), TEXT("cable"), TEXT("descente"),
		TEXT("affiche_0"), TEXT("affiche_1"), TEXT("affiche_2"), TEXT("affiche_3"), TEXT("affiche_4"), TEXT("affiche_5"),
		TEXT("plaque_0"), TEXT("plaque_1"), TEXT("plaque_2"), TEXT("plaque_3") };
	const TCHAR* Boutiques[] = { TEXT("a"), TEXT("c"), TEXT("d"), TEXT("e"), TEXT("f"), TEXT("g"), TEXT("j"), TEXT("l") };
	constexpr float CASE_M = 50.f;
	TMap<FString, float>* Ini = nullptr;
}

bool ACasaRue::LireIni(const TCHAR* Cle, float& Valeur)
{
	if (!Ini)
	{
		Ini = new TMap<FString, float>();
		TArray<FString> L;
		if (FFileHelper::LoadFileToStringArray(L, *(FPaths::ProjectDir() / TEXT("Donnees/rue.ini"))))
			for (FString S : L)
			{
				S.TrimStartAndEndInline();
				FString A, B;
				if (S.IsEmpty() || S.StartsWith(TEXT(";")) || S.StartsWith(TEXT("#")) || !S.Split(TEXT("="), &A, &B)) continue;
				Ini->Add(A.TrimStartAndEnd(), FCString::Atof(*B.TrimStartAndEnd()));
			}
	}
	if (const float* V = Ini->Find(Cle)) { Valeur = *V; return true; }
	return false;
}

ACasaRue::ACasaRue()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Racine"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

void ACasaRue::BeginPlay()
{
	Super::BeginPlay();
	Collection = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Casa/Rue/MPC_Casa_Rue.MPC_Casa_Rue"));
	const TCHAR* Cmd = FCommandLine::Get();
	float V = 0.f;
	if (LireIni(TEXT("Rayon"), V)) Rayon = V;
	if (LireIni(TEXT("RayonOubli"), V)) RayonOubli = V;
	if (LireIni(TEXT("ForceUsure"), V)) ForceUsure = V;
	if (LireIni(TEXT("VitrineLum"), V)) VitrineLum = V;
	if (LireIni(TEXT("VitrineLumNuit"), V)) VitrineLumNuit = V;
	if (LireIni(TEXT("Usure"), V)) bUsure = V > 0.f;
	if (LireIni(TEXT("Kit"), V)) bKit = V > 0.f;
	if (LireIni(TEXT("Ouvertures"), V)) bOuvertures = V > 0.f;
	if (FParse::Param(Cmd, TEXT("CasaSansUsure"))) bUsure = false;
	if (FParse::Param(Cmd, TEXT("CasaSansKitRue"))) bKit = false;
	if (FParse::Param(Cmd, TEXT("CasaSansOuvertures"))) bOuvertures = false;
	const bool bRien = FParse::Param(Cmd, TEXT("CasaSansRue"));
	if (FParse::Param(Cmd, TEXT("CasaSansVitrines")) || bRien) VitrineLum = VitrineLumNuit = 0.f;
	if (Collection)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, Collection, TEXT("UsureForce"), bRien ? 0.f : ForceUsure);
		UKismetMaterialLibrary::SetScalarParameterValue(this, Collection, TEXT("VitrineLum"), VitrineLum);
	}
	if (bRien) { SetActorTickEnabled(false); UE_LOG(LogTemp, Display, TEXT("[rue] désactivé (-CasaSansRue)")); return; }
	MatUsure = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Rue/M_Casa_Usure.M_Casa_Usure"));
	Maillages.SetNum(NB_KIT);
	int32 Trouves = 0;
	for (int32 i = 0; i < NB_KIT; ++i)
	{
		const FString N = i < BOUTIQUE0 ? FString(NomsKit[i]) : FString(TEXT("boutique_")) + Boutiques[i - BOUTIQUE0];
		const FString Dossier = i < BOUTIQUE0 ? TEXT("Kit") : TEXT("Interieurs");
		Maillages[i] = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Casa/Rue/%s/SM_%s.SM_%s"), *Dossier, *N, *N));
		if (Maillages[i]) ++Trouves;
	}
	if (!MatUsure) bUsure = false;
	UE_LOG(LogTemp, Display, TEXT("[rue] kit : %d/%d maillages, usure %d, kit %d, ouvertures %d, rayon %.0f m"), Trouves, int32(NB_KIT), bUsure, bKit, bOuvertures, Rayon);
	if (!Charger()) { SetActorTickEnabled(false); UE_LOG(LogTemp, Warning, TEXT("[rue] pas de Donnees/rue_facades.bin")); }
}

bool ACasaRue::Charger()
{
	TArray<uint8> D;
	if (!FFileHelper::LoadFileToArray(D, *(FPaths::ProjectDir() / TEXT("Donnees/rue_facades.bin"))) || D.Num() < 16 || FMemory::Memcmp(D.GetData(), "CASF", 4) != 0) return false;
	uint32 V, ND, NO; FMemory::Memcpy(&V, D.GetData() + 4, 4); FMemory::Memcpy(&ND, D.GetData() + 8, 4); FMemory::Memcpy(&NO, D.GetData() + 12, 4);
	if (int64(16) + int64(ND) * 36 + int64(NO) * 29 != D.Num()) { UE_LOG(LogTemp, Error, TEXT("[rue] rue_facades.bin : taille inattendue")); return false; }
	const uint8* P = D.GetData() + 16;
	auto F = [&]() { float f; FMemory::Memcpy(&f, P, 4); P += 4; return f; };
	for (uint32 i = 0; i < ND; ++i)
	{
		FDecal X; X.C.X = F(); X.C.Y = F(); X.C.Z = F(); X.Lacet = F(); X.DemiL = F(); X.DemiH = F(); X.Sol = F(); X.Haut = F(); X.Graine = F();
		GrilleD.FindOrAdd(Cle(FMath::FloorToInt(X.C.X / 100.f / CASE_M), FMath::FloorToInt(X.C.Y / 100.f / CASE_M))).Add(DecalsData.Add(X));
	}
	for (uint32 i = 0; i < NO; ++i)
	{
		FObjet O; O.Type = *P++; O.P.X = F(); O.P.Y = F(); O.P.Z = F(); O.Lacet = F(); O.Echelle.X = F(); O.Echelle.Y = F(); O.Echelle.Z = F();
		GrilleO.FindOrAdd(Cle(FMath::FloorToInt(O.P.X / 100.f / CASE_M), FMath::FloorToInt(O.P.Y / 100.f / CASE_M))).Add(ObjetsData.Add(O));
	}
	for (auto& KV : GrilleD) Grille.FindOrAdd(KV.Key);
	for (auto& KV : GrilleO) Grille.FindOrAdd(KV.Key);
	UE_LOG(LogTemp, Display, TEXT("[rue] rue_facades.bin : %d décalques d'usure, %d objets, %d cases"), DecalsData.Num(), ObjetsData.Num(), Grille.Num());
	return Grille.Num() > 0;
}

void ACasaRue::Poser(FCase& C, int32 Cellule, int32 Type, const FTransform& T)
{
	if (!Maillages.IsValidIndex(Type) || !Maillages[Type]) return;
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent>* Ex = C.Kit.Find(Type);
	UHierarchicalInstancedStaticMeshComponent* H = Ex ? Ex->Get() : nullptr;
	if (!H)
	{
		H = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
		H->SetStaticMesh(Maillages[Type]);
		H->SetMobility(EComponentMobility::Static);
		H->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		const bool bPetit = Type >= AFFICHE0 && Type < BOUTIQUE0 || Type == CABLE;
		H->SetCastShadow(!bPetit && Type < BOUTIQUE0);
		H->SetCullDistances(0, bPetit ? 6000 : 14000);
		H->bReceivesDecals = false;
		H->SetupAttachment(RootComponent);
		H->RegisterComponent();
		C.Kit.Add(Type, H);
	}
	H->AddInstance(T, true);
	++C.Objets;
}

void ACasaRue::OublierCase(FCase& C)
{
	for (UDecalComponent* D : C.Decals) if (IsValid(D)) D->DestroyComponent();
	for (auto& KV : C.Kit) if (IsValid(KV.Value)) KV.Value->DestroyComponent();
	C.Decals.Reset(); C.Kit.Reset();
}

void ACasaRue::TraiterCase(int64 K, FCase& C)
{
	C.Etat = 2;
	if (bUsure && MatUsure)
		if (const TArray<int32>* L = GrilleD.Find(K))
			for (int32 i : *L)
			{
				const FDecal& X = DecalsData[i];
				UDecalComponent* D = NewObject<UDecalComponent>(this);
				D->SetDecalMaterial(MatUsure);
				D->DecalSize = FVector(45.f, X.DemiL, X.DemiH);
				D->SetFadeScreenSize(0.0015f);
				D->SetDecalColor(FLinearColor(X.Sol, X.Graine, X.Haut, 1.f));   // (sol m, graine, haut m : DecalColor ne rend que RGB)
				D->SetupAttachment(RootComponent);
				D->RegisterComponent();
				D->SetWorldLocationAndRotation(X.C, FRotator(0.f, X.Lacet, 0.f));
				C.Decals.Add(D); ++C.Pans;
			}
	if (const TArray<int32>* L = GrilleO.Find(K))
		for (int32 i : *L)
		{
			const FObjet& O = ObjetsData[i];
			const bool bOuverture = O.Type == COFFRE || O.Type == GLISSIERE || O.Type == RIDEAU || O.Type >= BOUTIQUE0;
			if (bOuverture ? !bOuvertures : !bKit) continue;
			Poser(C, 0, O.Type, FTransform(FRotator(0.f, O.Lacet, 0.f), O.P, O.Echelle));
			if (O.Type >= BOUTIQUE0) ++C.Ouvertures;
		}
	++TotalCases; TotalPans += C.Pans; TotalObjets += C.Objets; TotalOuvertures += C.Ouvertures;
}

void ACasaRue::Tick(float Dt)
{
	Super::Tick(Dt);
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC) return;
	FVector Vue; FRotator Cap; PC->GetPlayerViewPoint(Vue, Cap);
	const double Maintenant = GetWorld()->GetTimeSeconds();
	// vitrines plus lumineuses la nuit
	if (Collection)
	{
		static TWeakObjectPtr<ACasaLumiere> Lum;
		if (!Lum.IsValid()) for (TActorIterator<ACasaLumiere> It(GetWorld()); It; ++It) { Lum = *It; break; }
		const bool bNuit = Lum.IsValid() && Lum->EstNuit();
		if (bNuit != bNuitApplique)
		{
			bNuitApplique = bNuit;
			UKismetMaterialLibrary::SetScalarParameterValue(this, Collection, TEXT("VitrineLum"), bNuit ? VitrineLumNuit : VitrineLum);
		}
	}
	// oubli des cases lointaines
	for (auto It = Cases.CreateIterator(); It; ++It)
	{
		const int32 X = int32(It.Key() >> 32), Y = int32(It.Key() & 0xffffffff);
		const FVector2D Centre((X + 0.5f) * CASE_M * 100.f, (Y + 0.5f) * CASE_M * 100.f);
		if (FVector2D::Distance(Centre, FVector2D(Vue)) > RayonOubli * 100.f) { OublierCase(It.Value()); It.RemoveCurrent(); }
	}
	// une case à traiter par image : la plus proche
	const int32 CX = FMath::FloorToInt(Vue.X / 100.f / CASE_M), CY = FMath::FloorToInt(Vue.Y / 100.f / CASE_M);
	const int32 R = FMath::CeilToInt(Rayon / CASE_M);
	int64 Meilleure = 0; float Dmin = TNumericLimits<float>::Max(); bool Trouve = false;
	for (int32 dx = -R; dx <= R; ++dx)
		for (int32 dy = -R; dy <= R; ++dy)
		{
			const int64 K = Cle(CX + dx, CY + dy);
			if (!Grille.Contains(K)) continue;
			const FVector2D Centre((CX + dx + 0.5f) * CASE_M * 100.f, (CY + dy + 0.5f) * CASE_M * 100.f);
			const float D = FVector2D::Distance(Centre, FVector2D(Vue));
			if (D > Rayon * 100.f) continue;
			const FCase* C = Cases.Find(K);
			if (C && (C->Etat == 2 || C->Reessai > Maintenant)) continue;
			if (D < Dmin) { Dmin = D; Meilleure = K; Trouve = true; }
		}
	if (Trouve) TraiterCase(Meilleure, Cases.FindOrAdd(Meilleure));
	if (Maintenant - DernierBilan > 15.0)
	{
		DernierBilan = Maintenant;
		UE_LOG(LogTemp, Display, TEXT("[rue] cases posées %d (en mémoire %d) : %d décalques, %d objets, %d boutiques"), TotalCases, Cases.Num(), TotalPans, TotalObjets, TotalOuvertures);
	}
}
