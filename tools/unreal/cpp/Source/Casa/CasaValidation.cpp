#include "CasaValidation.h"
#include "HAL/PlatformTime.h"
#include "HAL/PlatformMemory.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "UnrealClient.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "InputKeyEventArgs.h"

ACasaValidation::ACasaValidation() { PrimaryActorTick.bCanEverTick = true; }
void ACasaValidation::BeginPlay()
{
	Super::BeginPlay(); Debut = Precedent = FPlatformTime::Seconds();
	FParse::Value(FCommandLine::Get(), TEXT("CasaValidation="), Duree);
	Duree = FMath::Max(Duree, 20.f);
	Dossier = FPaths::ProjectSavedDir() / TEXT("Validation");
	FParse::Value(FCommandLine::Get(), TEXT("CasaValidationSortie="), Dossier);
	IFileManager::Get().MakeDirectory(*Dossier, true);
}
void ACasaValidation::Tick(float Dt)
{
	Super::Tick(Dt);
	const double Maintenant = FPlatformTime::Seconds(), Ecoule = Maintenant - Debut;
    // Opt-in integration check: inject actual G key events into the player's input state.
    if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestModes")))
    {
        const double TempsTouches[] = {10., 10.2, 20., 20.2};
        if (EtapeTestG < 4 && Ecoule >= TempsTouches[EtapeTestG])
        {
            if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0); PC && PC->PlayerInput)
            {
                const bool AppuiG = (EtapeTestG % 2) == 0;
                PC->PlayerInput->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::G, AppuiG ? IE_Pressed : IE_Released, AppuiG ? 1.f : 0.f));
                ++EtapeTestG;
            }
        }
        const double TempsCaptures[] = {12., 22.};
        if (CaptureTestG < 2 && Ecoule >= TempsCaptures[CaptureTestG])
        {
            FScreenshotRequest::RequestScreenshot(Dossier / (CaptureTestG == 0 ? TEXT("g_performance.png") : TEXT("g_qualite.png")), false, false);
            ++CaptureTestG;
        }
    }
	if (Ecoule >= 15.0) Images.Add((Maintenant - Precedent) * 1000.0);
	Precedent = Maintenant;
	if (Ecoule >= 25.0 && !bCapture)
	{
		bCapture = true;
		FScreenshotRequest::RequestScreenshot(Dossier / TEXT("jeu.png"), false, false);
	}
	if (Ecoule >= Duree)
	{
		Ecrire();
		if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->ConsoleCommand(TEXT("quit"));
	}
}
void ACasaValidation::EndPlay(const EEndPlayReason::Type Raison) { Ecrire(); Super::EndPlay(Raison); }
void ACasaValidation::Ecrire()
{
	if (bEcrit) return; bEcrit = true;
	FString Csv(TEXT("image,ms\n"));
	for (int32 i = 0; i < Images.Num(); ++i) Csv += FString::Printf(TEXT("%d,%.4f\n"), i, Images[i]);
	FFileHelper::SaveStringToFile(Csv, *(Dossier / TEXT("images.csv")));
	if (Images.IsEmpty()) return;
	TArray<double> Trie = Images; Trie.Sort();
	auto P = [&](double Quantile) { return Trie[FMath::Clamp(FMath::CeilToInt(Quantile * Trie.Num()) - 1, 0, Trie.Num() - 1)]; };
	double Somme = 0; int32 Longues = 0, TresLongues = 0;
	for (double Ms : Images) { Somme += Ms; if (Ms > 50) ++Longues; if (Ms > 100) ++TresLongues; }
	const FString Json = FString::Printf(TEXT("{\"images\":%d,\"fps_moyen\":%.2f,\"p50_ms\":%.3f,\"p95_ms\":%.3f,\"p99_ms\":%.3f,\"max_ms\":%.3f,\"images_plus_50ms\":%d,\"images_plus_100ms\":%d,\"ram_processus_mio\":%.1f,\"chauffe_exclue_s\":15}"),
		Images.Num(), 1000.0 * Images.Num() / Somme, P(.5), P(.95), P(.99), Trie.Last(), Longues, TresLongues, double(FPlatformMemory::GetStats().UsedPhysical) / (1024.0 * 1024.0));
	FFileHelper::SaveStringToFile(Json, *(Dossier / TEXT("mesures.json")));
	UE_LOG(LogTemp, Display, TEXT("[validation] %s"), *Json);
}
