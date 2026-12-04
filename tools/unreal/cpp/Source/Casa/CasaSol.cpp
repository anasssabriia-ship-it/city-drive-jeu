#include "CasaSol.h"
#include "Components/BoxComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

ACasaSol::ACasaSol()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Racine"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

void ACasaSol::BeginPlay()
{
	Super::BeginPlay();
	TArray<uint8> D;
	if (!FFileHelper::LoadFileToArray(D, *(FPaths::ProjectDir() / TEXT("Donnees/sol.bin"))) || D.Num() < 8 || FMemory::Memcmp(D.GetData(), "CASS", 4) != 0) return;
	uint32 N; FMemory::Memcpy(&N, D.GetData() + 4, 4);
	if (int64(N) * 16 != D.Num() - 8) { UE_LOG(LogTemp, Error, TEXT("[casa] sol.bin tronque")); return; }
	const float* F = reinterpret_cast<const float*>(D.GetData() + 8);
	constexpr float Dessus = -40.f, Epaisseur = 40.f;   // cm
	for (uint32 i = 0; i < N; ++i, F += 4)
	{
		// repère du jeu (x, z en m) -> Unreal (X, Y en cm)
		const FVector Min(F[0] * 100.f, F[1] * 100.f, Dessus - Epaisseur), Max(F[2] * 100.f, F[3] * 100.f, Dessus);
		UBoxComponent* B = NewObject<UBoxComponent>(this);
		B->SetMobility(EComponentMobility::Static);
		B->SetBoxExtent((Max - Min) * 0.5f, false);
		B->SetWorldLocation((Max + Min) * 0.5f);
		B->SetCollisionProfileName(TEXT("BlockAll"));
		B->SetHiddenInGame(true);
		B->SetupAttachment(RootComponent);
		B->RegisterComponent();
	}
	UE_LOG(LogTemp, Display, TEXT("[casa] plancher de sécurité : %u bandes"), N);
}
