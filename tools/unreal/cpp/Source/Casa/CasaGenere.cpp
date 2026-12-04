#include "CasaGenere.h"
#include "Components/StaticMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

ACasaGenere::ACasaGenere()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Racine"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

void ACasaGenere::BeginPlay()
{
	Super::BeginPlay();
	TArray<FString> Fichiers;
	const FString Dossier = FPaths::ProjectDir() / TEXT("Donnees");
	IFileManager::Get().FindFiles(Fichiers, *(Dossier / TEXT("genere_*.json")), true, false);
	for (const FString& F : Fichiers)
	{
		FString Texte;
		if (!FFileHelper::LoadFileToString(Texte, *(Dossier / F))) continue;
		TSharedPtr<FJsonObject> J;
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Texte), J) || !J.IsValid()) continue;
		int32 N = 0;
		// maillage généré (rez-de-chaussée, volumes marocains, toits), posé à l'origine de la zone, avec collision
		const TArray<TSharedPtr<FJsonValue>>* O = nullptr;
		FVector Origine = FVector::ZeroVector;
		if (J->TryGetArrayField(TEXT("origine"), O) && O->Num() == 3) Origine = FVector((*O)[0]->AsNumber(), (*O)[1]->AsNumber(), (*O)[2]->AsNumber());
		if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *J->GetStringField(TEXT("maillage"))))
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
			C->SetStaticMesh(M); C->SetupAttachment(RootComponent); C->SetWorldLocation(Origine);
			C->SetCollisionProfileName(TEXT("BlockAll"));
			C->RegisterComponent();
		}
		// modules Art déco d'Epic : x, y, z (cm), lacet (degrés), échelle de largeur (axe Y du module)
		const TArray<TSharedPtr<FJsonValue>>* Mods = nullptr;
		if (J->TryGetArrayField(TEXT("modules"), Mods))
			for (const TSharedPtr<FJsonValue>& V : *Mods)
			{
				const TSharedPtr<FJsonObject> Mo = V->AsObject();
				UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *Mo->GetStringField(TEXT("m")));
				if (!M) continue;
				UHierarchicalInstancedStaticMeshComponent* H = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
				H->SetStaticMesh(M); H->SetupAttachment(RootComponent);
				H->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				H->SetCullDistances(0, 120000);
				H->RegisterComponent();
				TArray<FTransform> T;
				for (const TSharedPtr<FJsonValue>& E : Mo->GetArrayField(TEXT("t")))
				{
					const TArray<TSharedPtr<FJsonValue>>& A = E->AsArray();
					if (A.Num() < 5) continue;
					T.Add(FTransform(FRotator(0.f, A[3]->AsNumber(), 0.f), FVector(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber()), FVector(1.f, A[4]->AsNumber(), 1.f)));
				}
				H->AddInstances(T, false, true);
				N += T.Num();
			}
		UE_LOG(LogTemp, Display, TEXT("[casa] généré %s : %d modules Art déco"), *F, N);
	}
}
