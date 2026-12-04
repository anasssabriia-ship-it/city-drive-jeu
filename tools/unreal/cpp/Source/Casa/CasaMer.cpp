#include "CasaMer.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"

ACasaMer::ACasaMer()
{
	Eau = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Eau"));
	RootComponent = Eau;
	Eau->SetMobility(EComponentMobility::Movable);
	Eau->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Eau->SetCastShadow(false);
	Eau->bAffectDistanceFieldLighting = false;
}

void ACasaMer::BeginPlay()
{
	Super::BeginPlay();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		if (It->ActorHasTag(TEXT("casa_mer")) && *It != this) It->Destroy();
	if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Casa/Ambiance/SM_Casa_Mer.SM_Casa_Mer")))
	{
		Eau->SetStaticMesh(M);
	}
	UE_LOG(LogTemp, Display, TEXT("[casa] mer : %s"), *GetNameSafe(Eau->GetStaticMesh()));
}
