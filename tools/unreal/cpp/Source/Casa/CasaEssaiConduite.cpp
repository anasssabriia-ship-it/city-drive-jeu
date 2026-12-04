#include "CasaEssaiConduite.h"
#include "CasaVoiture.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Misc/FileHelper.h"
#include "UnrealClient.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

ACasaEssaiConduite::ACasaEssaiConduite() { PrimaryActorTick.bCanEverTick = true; }

bool ACasaEssaiConduite::Charger(const FString& Fichier, const FString& Sortie)
{
	TArray<FString> Lignes;
	if (!FFileHelper::LoadFileToStringArray(Lignes, *Fichier)) return false;
	for (const FString& L : Lignes)
	{
		if (L.StartsWith(TEXT("R "))) { Parcours.AddDefaulted_GetRef().Nom = L.Mid(2); continue; }
		TArray<FString> C; L.ParseIntoArray(C, TEXT(";"));
		if (C.Num() >= 2 && Parcours.Num()) Parcours.Last().Points.Add(FVector(FCString::Atof(*C[0]), FCString::Atof(*C[1]), 0));
	}
	Parcours.RemoveAll([](const FParcours& P) { return P.Points.Num() < 2; });
	DossierSortie = Sortie;
	UE_LOG(LogTemp, Display, TEXT("[conduite] %d parcours"), Parcours.Num());
	return Parcours.Num() > 0;
}

bool ACasaEssaiConduite::SolSous(const FVector& P, float& Z) const
{
	FHitResult H; FCollisionQueryParams Q(NAME_None, true); if (Voiture) Q.AddIgnoredActor(Voiture);
	if (!GetWorld()->LineTraceSingleByChannel(H, FVector(P.X, P.Y, 3000.f), FVector(P.X, P.Y, -2000.f), ECC_Visibility, Q))
	{
		// Les primitives du plancher de sécurité n'ont pas de géométrie complexe : vérifier aussi le support physique réel.
		Q.bTraceComplex = false;
		if (!GetWorld()->LineTraceSingleByChannel(H, FVector(P.X, P.Y, 3000.f), FVector(P.X, P.Y, -2000.f), ECC_Visibility, Q)) return false;
		UE_LOG(LogTemp, Display, TEXT("[conduite] support simple : (%.1f, %.1f) m, %s"), P.X / 100.f, P.Y / 100.f, *GetNameSafe(H.GetActor()));
	}
	Z = H.ImpactPoint.Z;
	return true;
}

void ACasaEssaiConduite::Placer(int32 Index)
{
	const TArray<FVector>& Pts = Parcours[IParcours].Points;
	Index = FMath::Clamp(Index, 0, Pts.Num() - 2);
	IPoint = Index + 1;
	float Z = 0.f; SolSous(Pts[Index], Z);
	const FVector Dir = (Pts[Index + 1] - Pts[Index]).GetSafeNormal2D();
	Voiture->GetMesh()->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Voiture->GetMesh()->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	Voiture->SetActorLocationAndRotation(FVector(Pts[Index].X, Pts[Index].Y, Z + 80.f), Dir.Rotation(), false, nullptr, ETeleportType::TeleportPhysics);
	ArretDepuis = -1; Avant = Voiture->GetActorLocation();
}

void ACasaEssaiConduite::Incident(const TCHAR* Quoi, const FVector& Ou)
{
	++NIncidents;
	UE_LOG(LogTemp, Warning, TEXT("[conduite] %s : parcours %s point %d, position jeu (%.1f, %.1f) m, hauteur %.1f m"),
		Quoi, *Parcours[IParcours].Nom, IPoint, Ou.X / 100.f, Ou.Y / 100.f, Ou.Z / 100.f);
	FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("%s/%02d_%s_%s_%d.png"), *DossierSortie, NIncidents, Quoi, *Parcours[IParcours].Nom, IPoint), false, false);
}

void ACasaEssaiConduite::Tick(float Dt)
{
	Super::Tick(Dt);
	UWorld* W = GetWorld();
	const double T = W->GetTimeSeconds();
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC) return;
	if (IParcours < 0)
	{
		if (T < 8.0) return;
		for (TActorIterator<ACasaVoiture> It(W); It; ++It) { Voiture = *It; break; }
		if (!Voiture) return;
		if (APawn* Pied = PC->GetPawn()) { Pied->SetActorHiddenInGame(true); Pied->SetActorEnableCollision(false); }
		PC->Possess(Voiture);
		Voiture->GetMesh()->SetNotifyRigidBodyCollision(true);
		Voiture->GetMesh()->OnComponentHit.AddDynamic(this, &ACasaEssaiConduite::Choc);
		IParcours = 0; Placer(0); Debut = DebutParcours = T;
		return;
	}
	if (IParcours >= Parcours.Num()) return;
	const TArray<FVector>& Pts = Parcours[IParcours].Points;
	if (T - DebutParcours > 120.0) // un parcours en échec ne doit pas faire tourner la validation indéfiniment
	{
		++NBlocages; Incident(TEXT("delai_depasse"), Voiture->GetActorLocation());
		if (++IParcours >= Parcours.Num())
		{
			UE_LOG(LogTemp, Warning, TEXT("[conduite] fin : %d incidents (trous %d, chutes %d, blocages %d)"), NIncidents, NTrous, NChutes, NBlocages);
			Bilan(); PC->ConsoleCommand(TEXT("quit")); return;
		}
		Placer(0); Debut = DebutParcours = T; return;
	}
	if (T - Debut < 3.0) { Voiture->TestGaz = 0.f; return; }   // laisse le quartier se charger
	if (UWorldPartitionSubsystem* WP = W->GetSubsystem<UWorldPartitionSubsystem>(); WP && !WP->IsStreamingCompleted()) { Voiture->TestGaz = 0.f; return; }

	const FVector P = Voiture->GetActorLocation();
	Distance += FVector::Dist2D(P, Avant); Avant = P;
	// prochain point visé : à plus de 8 m devant
	while (IPoint < Pts.Num() && FVector::Dist2D(P, Pts[IPoint]) < 800.f) ++IPoint;
	if (IPoint >= Pts.Num())
	{
		UE_LOG(LogTemp, Display, TEXT("[conduite] parcours %s fini (%.0f m roulés)"), *Parcours[IParcours].Nom, Distance / 100.f);
		Distance = 0;
		if (++IParcours >= Parcours.Num())
		{
			UE_LOG(LogTemp, Display, TEXT("[conduite] fin : %d incidents (trous %d, chutes %d, blocages %d)"), NIncidents, NTrous, NChutes, NBlocages);
			Bilan(); PC->ConsoleCommand(TEXT("quit")); return;
		}
		Placer(0); Debut = DebutParcours = T; return;
	}
	// sol sous chaque point quand on en approche (le quartier est chargé)
	for (int32 k = IPoint; k < FMath::Min(IPoint + 3, Pts.Num()); ++k)
	{
		const int32 Cle = IParcours * 100000 + k;
		if (SolsVerifies.Contains(Cle)) continue;
		SolsVerifies.Add(Cle);
		float Z = -2000.f;
		if (!SolSous(Pts[k], Z) || Z < -400.f) { ++NTrous; Incident(TEXT("trou"), FVector(Pts[k].X, Pts[k].Y, Z)); }
	}
	// conduite : volant vers le point visé, ~45 km/h, freine dans les virages serrés
	UChaosWheeledVehicleMovementComponent* M = Cast<UChaosWheeledVehicleMovementComponent>(Voiture->GetVehicleMovementComponent());
	const FVector Vers = (Pts[IPoint] - P).GetSafeNormal2D();
	const float Angle = FMath::RadiansToDegrees(FMath::Atan2(FVector::CrossProduct(Voiture->GetActorForwardVector().GetSafeNormal2D(), Vers).Z,
		FVector::DotProduct(Voiture->GetActorForwardVector().GetSafeNormal2D(), Vers)));
	const float Kmh = M ? M->GetForwardSpeed() * 0.036f : 0.f;
	const float Cible = FMath::Abs(Angle) > 35.f ? 20.f : 45.f;
	Voiture->TestVolant = FMath::Clamp(Angle / 30.f, -1.f, 1.f);
	Voiture->TestGaz = Kmh < Cible ? 1.f : 0.f;
	// chute (trou dans la route ou bord) et blocage
	if (Voiture->GetVelocity().Z < -900.f || P.Z < -800.f) { ++NChutes; Incident(TEXT("chute"), P); Placer(IPoint + 3); return; }
	if (FMath::Abs(Kmh) < 3.f) { if (ArretDepuis < 0) ArretDepuis = T; }
	else ArretDepuis = -1;
	if (ArretDepuis > 0 && T - ArretDepuis > 4.0) { ++NBlocages; Incident(TEXT("blocage"), P); Placer(IPoint + 2); return; }
	if (T - DernierLog > 5.0)
	{
		DernierLog = T;
		UE_LOG(LogTemp, Display, TEXT("[conduite] %s point %d/%d, %.0f km/h, (%.0f, %.0f, %.1f) m"), *Parcours[IParcours].Nom, IPoint, Pts.Num(), Kmh, P.X / 100.f, P.Y / 100.f, P.Z / 100.f);
	}
}

// (2026-11-15) murs invisibles : chaque choc latéral (normale peu verticale) est relevé une fois par case de 4 m,
// avec l'acteur, le composant, le mesh et s'il est visible ; bilan par objet à la fin.
void ACasaEssaiConduite::Choc(UPrimitiveComponent*, AActor* Autre, UPrimitiveComponent* Comp, FVector, const FHitResult& Hit)
{
	if (!Comp || FMath::Abs(Hit.ImpactNormal.Z) > 0.6f) return;
	const FVector P = Hit.ImpactPoint;
	const FIntVector Case(FMath::FloorToInt(P.X / 400.f), FMath::FloorToInt(P.Y / 400.f), 0);
	if (ChocsVus.Contains(Case)) return;
	ChocsVus.Add(Case);
	FString Mesh = TEXT("-");
	if (const UStaticMeshComponent* S = Cast<UStaticMeshComponent>(Comp)) Mesh = GetNameSafe(S->GetStaticMesh());
	const bool bVisible = Comp->IsVisible() && !Comp->bHiddenInGame && !(Autre && Autre->IsHidden());
	const FString Cle = FString::Printf(TEXT("%s | %s | %s | %s"), *GetNameSafe(Autre), *Comp->GetName(), *Mesh, bVisible ? TEXT("visible") : TEXT("INVISIBLE"));
	ChocsParObjet.FindOrAdd(Cle)++;
	UE_LOG(LogTemp, Warning, TEXT("[choc] %s : (%.1f, %.1f, %.1f) m, item %d, parcours %s"), *Cle, P.X / 100.f, P.Y / 100.f, P.Z / 100.f, Hit.Item,
		IParcours >= 0 && IParcours < Parcours.Num() ? *Parcours[IParcours].Nom : TEXT("?"));
}

void ACasaEssaiConduite::Bilan()
{
	ChocsParObjet.ValueSort([](int32 A, int32 B) { return A > B; });
	for (const TPair<FString, int32>& K : ChocsParObjet) UE_LOG(LogTemp, Warning, TEXT("[choc-bilan] %d x %s"), K.Value, *K.Key);
}
