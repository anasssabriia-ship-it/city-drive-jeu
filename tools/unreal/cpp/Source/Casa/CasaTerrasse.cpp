#include "CasaTerrasse.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Animation/AnimSequence.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

ACasaClientTerrasse::ACasaClientTerrasse()
{
	PrimaryActorTick.bCanEverTick = false;
	AutoPossessAI = EAutoPossessAI::Disabled;
	GetCapsuleComponent()->InitCapsuleSize(28.f, 62.f);
	GetMesh()->SetRelativeLocationAndRotation(FVector(0, 0, -62.f), FRotator(0, -90.f, 0));   // SK_Base : +Y = avant
	GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetCharacterMovement()->bAutoActivate = false;
	GetCharacterMovement()->PrimaryComponentTick.bStartWithTickEnabled = false;
	GetCharacterMovement()->GravityScale = 0.f;
}

ACasaTerrasse::ACasaTerrasse()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("TerrasseAria"));
	RootComponent->SetMobility(EComponentMobility::Static);
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.5f;
}

void ACasaTerrasse::BeginPlay()
{
	Super::BeginPlay();
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaSansTerrasse"))) { SetActorTickEnabled(false); return; }
	FString Texte; TSharedPtr<FJsonObject> J;
	if (!FFileHelper::LoadFileToString(Texte, *(FPaths::ProjectDir() / TEXT("Donnees/terrasse_aria.json"))) ||
		!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Texte), J) || !J.IsValid())
	{
		UE_LOG(LogTemp, Warning, TEXT("[terrasse] Donnees/terrasse_aria.json absent ou invalide")); SetActorTickEnabled(false); return;
	}
	auto Vec = [](const TArray<TSharedPtr<FJsonValue>>& A, int32 i) { return FVector(A[i]->AsNumber(), A[i + 1]->AsNumber(), A[i + 2]->AsNumber()); };
	const TArray<TSharedPtr<FJsonValue>>* C = nullptr;
	if (J->TryGetArrayField(TEXT("centre"), C) && C->Num() == 3) Centre = Vec(*C, 0);
	double Dist = DistanceClients; if (J->TryGetNumberField(TEXT("distance_clients"), Dist)) DistanceClients = float(Dist);
	// ---- mobilier : un composant d'instances par maillage
	int32 NbObjets = 0;
	for (const TSharedPtr<FJsonValue>& V : J->GetArrayField(TEXT("groupes")))
	{
		const TSharedPtr<FJsonObject> G = V->AsObject();
		UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *G->GetStringField(TEXT("maillage")));
		if (!M) { UE_LOG(LogTemp, Warning, TEXT("[terrasse] maillage absent : %s"), *G->GetStringField(TEXT("maillage"))); continue; }
		UInstancedStaticMeshComponent* I = NewObject<UInstancedStaticMeshComponent>(this);
		AddInstanceComponent(I); I->SetMobility(EComponentMobility::Static); I->SetupAttachment(RootComponent); I->SetStaticMesh(M);
		const bool bCollision = G->GetBoolField(TEXT("collision"));
		I->SetCollisionProfileName(bCollision ? TEXT("BlockAll") : TEXT("NoCollision"));
		I->SetGenerateOverlapEvents(false); I->SetCanEverAffectNavigation(false);
		I->SetCastShadow(true); I->bCastDynamicShadow = true;
		double Cull = 0; G->TryGetNumberField(TEXT("cull"), Cull);
		if (Cull > 0) I->SetCullDistances(0, int32(Cull));
		I->RegisterComponent();
		TArray<FTransform> T;
		for (const TSharedPtr<FJsonValue>& X : G->GetArrayField(TEXT("instances")))
		{
			const TArray<TSharedPtr<FJsonValue>>& A = X->AsArray();   // x, y, z, lacet, sx, sy, sz (cm, degrés)
			if (A.Num() < 7) continue;
			T.Emplace(FRotator(0, A[3]->AsNumber(), 0), Vec(A, 0), Vec(A, 4));
		}
		I->AddInstances(T, false, true);
		Groupes.Add(I); NbObjets += T.Num();
	}
	// ---- clients assis (pièces City Sample + Bench_Loop) : racine de l'animation au bord avant de l'assise
	int32 NbClients = 0;
	if (!FParse::Param(FCommandLine::Get(), TEXT("CasaTerrasseSansClients")) && Foule.Charger())
	{
		const TSharedPtr<FJsonObject> P = J->GetObjectField(TEXT("client"));
		const int32 NbVar = FMath::Max(1, int32(P->GetNumberField(TEXT("variantes"))));
		Foule.Precharger(NbVar, Gardes);   // les mêmes que les piétons (déjà en mémoire s'ils sont là)
		UAnimSequence* Assis = LoadObject<UAnimSequence>(nullptr, *P->GetStringField(TEXT("anim")));
		if (Assis) Gardes.Add(Assis);
		const float Demi = 62.f;
		for (const TSharedPtr<FJsonValue>& X : J->GetArrayField(TEXT("clients")))
		{
			const TArray<TSharedPtr<FJsonValue>>& A = X->AsArray();   // x, y, z (racine), lacet, variante, phase
			if (A.Num() < 6) continue;
			FActorSpawnParameters SP; SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ACasaClientTerrasse* Cl = GetWorld()->SpawnActor<ACasaClientTerrasse>(ACasaClientTerrasse::StaticClass(), Vec(A, 0) + FVector(0, 0, Demi), FRotator(0, A[3]->AsNumber(), 0), SP);
			if (!Cl) continue;
			const float Phase = A[5]->AsNumber();
			Foule.Habiller(Cl, int32(A[4]->AsNumber()) % FMath::Max(1, Foule.Nombre()), Phase);
			USkeletalMeshComponent* Base = Cl->GetMesh();
			if (Assis)
			{
				Base->SetAnimationMode(EAnimationMode::AnimationSingleNode);
				Base->PlayAnimation(Assis, true);
				Base->SetPosition(Phase * Assis->GetPlayLength(), false);
				Base->SetPlayRate(0.85f + 0.3f * FMath::Frac(Phase * 7.13f));
			}
			// LOD forcé de la foule gardé (Habiller : LOD1) : en LOD0 libre, la tête MetaHuman sans son AnimBP de visage
			// déformait les oreilles en grandes « palettes » (essai du 2026-12-01)
			Clients.Add(Cl); ++NbClients;
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[terrasse] café Aria : %d objets (%d maillages), %d clients assis"), NbObjets, Groupes.Num(), NbClients);
}

void ACasaTerrasse::MontrerClients(bool bOui)
{
	bClientsVisibles = bOui;
	for (ACasaClientTerrasse* Cl : Clients)
	{
		if (!Cl) continue;
		Cl->SetActorHiddenInGame(!bOui);
		TArray<USkeletalMeshComponent*> Sk; Cl->GetComponents(Sk);
		for (USkeletalMeshComponent* S : Sk) S->SetComponentTickEnabled(bOui);
	}
}

void ACasaTerrasse::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Clients.IsEmpty()) return;
	FVector Vue = Centre;
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
	{
		FRotator R; PC->GetPlayerViewPoint(Vue, R);
	}
	const bool bProche = FVector::Dist2D(Vue, Centre) < DistanceClients;
	if (bProche != bClientsVisibles) MontrerClients(bProche);
}
