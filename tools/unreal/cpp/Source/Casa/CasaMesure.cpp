#include "CasaMesure.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/PlatformTime.h"
#include "DynamicRHI.h"
#include "RenderTimer.h"
#include "UnrealEngine.h"

ACasaMesure::ACasaMesure()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Racine"));
}

void ACasaMesure::BeginPlay()
{
	Super::BeginPlay();
	FParse::Value(FCommandLine::Get(), TEXT("CasaMesure="), Fichier);
	FParse::Value(FCommandLine::Get(), TEXT("CasaMesureDuree="), Duree);
	FString Marche;
	if (FParse::Value(FCommandLine::Get(), TEXT("CasaMesureMarche="), Marche))
	{
		TArray<FString> L; FFileHelper::LoadFileToStringArray(L, *Marche);
		int32 NbParcours = 0;
		for (const FString& S : L)
		{
			if (S.StartsWith(TEXT("R "))) { if (++NbParcours > 1) break; continue; }
			TArray<FString> C; S.ParseIntoArray(C, TEXT(";"));
			if (C.Num() >= 2) Points.Add(FVector(FCString::Atof(*C[0]), FCString::Atof(*C[1]), 0.f));
		}
	}
	Images.Reserve(20000);
	UE_LOG(LogTemp, Display, TEXT("[mesure] %s, %.0f s, marche : %d points"), *Fichier, Duree, Points.Num());
}

void ACasaMesure::Marcher(float Dt)
{
	if (Points.IsEmpty() || IPoint >= Points.Num()) return;
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	ACharacter* Ch = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
	if (!Ch) return;
	const double T = GetWorld()->GetTimeSeconds();
	const FVector P = Ch->GetActorLocation();
	if (IPoint == 0 && DepuisT == 0.0)
	{
		// départ sur le 1er point (sol trouvé par un rayon)
		FHitResult H; const FVector A(Points[0].X, Points[0].Y, P.Z + 5000.f);
		const float Z = GetWorld()->LineTraceSingleByChannel(H, A, A - FVector(0, 0, 20000.f), ECC_Visibility) ? H.ImpactPoint.Z : P.Z;
		Ch->SetActorLocation(FVector(Points[0].X, Points[0].Y, Z + 100.f), false, nullptr, ETeleportType::TeleportPhysics);
		IPoint = 1; Depuis = Ch->GetActorLocation(); DepuisT = T;
		return;
	}
	while (IPoint < Points.Num() && FVector::Dist2D(P, Points[IPoint]) < 250.f) ++IPoint;
	if (IPoint >= Points.Num()) { IPoint = 0; DepuisT = 0.0; return; }   // reboucle
	const FVector Dir = (Points[IPoint] - P).GetSafeNormal2D();
	Ch->AddMovementInput(Dir, 1.f);
	PC->SetControlRotation(FMath::RInterpTo(PC->GetControlRotation(), FRotator(-10.f, Dir.Rotation().Yaw, 0.f), Dt, 2.f));
	// bloqué 4 s : point suivant, téléporté
	if (T - DepuisT > 4.0)
	{
		if (FVector::Dist2D(P, Depuis) < 100.f && IPoint + 1 < Points.Num())
		{
			++IPoint;
			Ch->SetActorLocation(FVector(Points[IPoint - 1].X, Points[IPoint - 1].Y, P.Z + 50.f), false, nullptr, ETeleportType::TeleportPhysics);
			UE_LOG(LogTemp, Display, TEXT("[mesure] marche bloquée, point %d"), IPoint);
		}
		Depuis = P; DepuisT = T;
	}
}

void ACasaMesure::Tick(float Dt)
{
	Super::Tick(Dt);
	UWorld* W = GetWorld();
	const double Maintenant = W->GetRealTimeSeconds();
	if (Debut < 0.0)
	{
		if (Maintenant < 10.0) return;
		if (UWorldPartitionSubsystem* WP = W->GetSubsystem<UWorldPartitionSubsystem>(); WP && !WP->IsStreamingCompleted() && Maintenant < 40.0) return;
		Debut = DernierBilan = Maintenant;
		UE_LOG(LogTemp, Display, TEXT("[mesure] début"));
	}
	Marcher(Dt);
	if (bFini) return;
	FImage I;
	I.T = float(Maintenant - Debut);
	I.Dt = float(FApp::GetDeltaTime() * 1000.0);
	I.Jeu = FPlatformTime::ToMilliseconds(GGameThreadTime);
	I.Rendu = FPlatformTime::ToMilliseconds(GRenderThreadTime);
	I.Gpu = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0));
	Images.Add(I);
	if (Maintenant - DernierBilan > 10.0) { DernierBilan = Maintenant; Bilan(TEXT("en cours")); }
	if (I.T > Duree)
	{
		bFini = true; Bilan(TEXT("fin"));
		if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->ConsoleCommand(TEXT("quit"));
	}
}

void ACasaMesure::EndPlay(const EEndPlayReason::Type Raison)
{
	if (!bFini && Images.Num()) Bilan(TEXT("sortie"));
	Super::EndPlay(Raison);
}

void ACasaMesure::Bilan(const TCHAR* Quand)
{
	if (Images.Num() < 10) return;
	auto Stats = [&](auto Champ, const TCHAR* Nom) -> FString
	{
		TArray<float> V; V.Reserve(Images.Num());
		double S = 0.0;
		for (const FImage& I : Images) { const float x = Champ(I); V.Add(x); S += x; }
		V.Sort();
		auto Q = [&](double p) { return V[FMath::Clamp(int32(p * (V.Num() - 1)), 0, V.Num() - 1)]; };
		return FString::Printf(TEXT("%-6s moy %6.2f  med %6.2f  p95 %6.2f  p99 %6.2f  p99.9 %6.2f  max %7.2f"), Nom, S / V.Num(), Q(0.5), Q(0.95), Q(0.99), Q(0.999), V.Last());
	};
	int32 N25 = 0, N33 = 0, N50 = 0;
	for (const FImage& I : Images) { N25 += I.Dt > 25.f; N33 += I.Dt > 33.4f; N50 += I.Dt > 50.f; }
	TArray<FImage> Pires = Images;
	Pires.Sort([](const FImage& A, const FImage& B) { return A.Dt > B.Dt; });
	FString Txt = FString::Printf(TEXT("[mesure] bilan %s : %d images en %.1f s (%.1f i/s)\n"), Quand, Images.Num(), Images.Last().T, Images.Num() / FMath::Max(0.1f, Images.Last().T));
	Txt += Stats([](const FImage& I) { return I.Dt; }, TEXT("image")) + TEXT("\n");
	Txt += Stats([](const FImage& I) { return I.Jeu; }, TEXT("jeu")) + TEXT("\n");
	Txt += Stats([](const FImage& I) { return I.Rendu; }, TEXT("rendu")) + TEXT("\n");
	Txt += Stats([](const FImage& I) { return I.Gpu; }, TEXT("gpu")) + TEXT("\n");
	Txt += FString::Printf(TEXT("à-coups : > 25 ms %d, > 33 ms %d, > 50 ms %d\npires :"), N25, N33, N50);
	for (int32 k = 0; k < FMath::Min(15, Pires.Num()); ++k)
		Txt += FString::Printf(TEXT(" %.1fms@%.2fs(j%.1f r%.1f g%.1f)"), Pires[k].Dt, Pires[k].T, Pires[k].Jeu, Pires[k].Rendu, Pires[k].Gpu);
	Txt += TEXT("\n");
	UE_LOG(LogTemp, Display, TEXT("%s"), *Txt);
	if (!Fichier.IsEmpty()) FFileHelper::SaveStringToFile(Txt, *Fichier, FFileHelper::EEncodingOptions::ForceUTF8);
	// détail image par image (pour chercher une périodicité, ex. 0,2 s)
	if (!Fichier.IsEmpty() && FCString::Strcmp(Quand, TEXT("en cours")) != 0)
	{
		FString Csv = TEXT("t;dt;jeu;rendu;gpu\n");
		for (const FImage& I : Images) Csv += FString::Printf(TEXT("%.4f;%.2f;%.2f;%.2f;%.2f\n"), I.T, I.Dt, I.Jeu, I.Rendu, I.Gpu);
		FFileHelper::SaveStringToFile(Csv, *(FPaths::ChangeExtension(Fichier, TEXT("csv"))));
	}
}
