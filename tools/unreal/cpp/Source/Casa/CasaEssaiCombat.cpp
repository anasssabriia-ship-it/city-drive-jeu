// (2026-11-30) essai du combat (-CasaTestCombat) : le joueur face au piéton le plus proche, combo de 3 coups (x2),
// caméra fixe de côté puis de face, une capture toutes les 0,1 s ; dans le journal, la hauteur des pieds au-dessus du
// sol (« il vole ») et le déplacement du pion (glissement).
#include "CasaControleur.h"
#include "CasaPietons.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"

void ACasaControleur::EssaiCombat(float Dt)
{
	static float T = 0.f; static int32 Etape = 0; static float Prochaine = 0.f; static int32 Coups = 0; static float ProchainCoup = 0.f;
	static TWeakObjectPtr<ACameraActor> Cam; static FVector Depart;
	T += Dt;
	ACharacter* Ch = Cast<ACharacter>(GetPawn());
	if (!Ch) return;
	bFrappeTest = false;
	if (Etape == 0 && T > 12.f)
	{
		ACasaPieton* Cible = nullptr; float Mieux = 1e12f;
		for (TActorIterator<ACasaPieton> It(GetWorld()); It; ++It)
		{
			const float D = FVector::DistSquared(It->GetActorLocation(), Ch->GetActorLocation());
			if (D < Mieux && !It->EstRagdoll()) { Mieux = D; Cible = *It; }
		}
		if (!Cible) { if (T > 40.f) { UE_LOG(LogTemp, Display, TEXT("[combat-essai] aucun piéton")); ConsoleCommand(TEXT("quit")); } return; }
		const FVector C = Cible->GetActorLocation();
		const FVector Av = Cible->GetActorForwardVector().GetSafeNormal2D();
		Depart = C + Av * 170.f;
		Ch->SetActorLocation(Depart, false, nullptr, ETeleportType::TeleportPhysics);
		Ch->SetActorRotation(FRotator(0.f, (-Av).Rotation().Yaw, 0.f));
		SetControlRotation(FRotator(0.f, (-Av).Rotation().Yaw, 0.f));
		Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->SetConstraintAspectRatio(false);
		UE_LOG(LogTemp, Display, TEXT("[combat-essai] cible %s à %.0f cm"), *Cible->GetName(), FMath::Sqrt(Mieux));
		Etape = 1; T = 0.f; Coups = 0; ProchainCoup = 1.0f; Prochaine = 0.8f;
	}
	if (Etape < 1) return;
	// caméra : de côté (essai 1) puis de face, trois-quarts (essai 2)
	const FVector P = Ch->GetActorLocation();
	const FVector Av = Ch->GetActorForwardVector().GetSafeNormal2D(), Dr = Ch->GetActorRightVector().GetSafeNormal2D();
	const FVector Pos = Etape == 1 ? P + Dr * 380.f + Av * 60.f + FVector(0, 0, 10.f) : P + Av * 300.f + Dr * 150.f + FVector(0, 0, 40.f);
	if (Cam.IsValid()) { Cam->SetActorLocationAndRotation(Pos, (P + Av * 60.f - FVector(0, 0, 10.f) - Pos).Rotation()); SetViewTarget(Cam.Get()); }
	if (T >= ProchainCoup && Coups < 6) { bFrappeTest = true; ++Coups; ProchainCoup = T + (Coups % 3 == 0 ? 1.3f : 0.45f); }
	if (T >= Prochaine) { ConsoleCommand(TEXT("Shot")); Prochaine = T + 0.1f; }
	// pieds : os du corps visible
	if (USkeletalMeshComponent* M = Corps(Ch))
	{
		const float Sol = P.Z - Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const float G = M->GetBoneLocation(TEXT("LeftFoot")).Z - Sol, D = M->GetBoneLocation(TEXT("RightFoot")).Z - Sol;
		const float H = M->GetBoneLocation(TEXT("Hips")).Z - Sol;
		static float Journal = 0.f;
		if (T >= Journal) { UE_LOG(LogTemp, Display, TEXT("[combat-essai] t=%.2f coups=%d pieds %.1f / %.1f cm, hanches %.1f cm, glissé %.0f cm, en l'air=%d"), T, Coups, G, D, H, FVector::Dist2D(P, Depart), Ch->GetCharacterMovement()->IsFalling()); Journal = T + 0.1f; }
	}
	if (Etape == 1 && T > 5.5f) { Etape = 2; T = 0.f; Coups = 0; ProchainCoup = 0.6f; Prochaine = 0.4f; Depart = P; }
	static double SommeDt = 0.0; static int32 NbDt = 0; SommeDt += Dt; ++NbDt;
	if (Etape == 2 && T > 5.5f)
	{
		UE_LOG(LogTemp, Display, TEXT("[combat-essai] image moyenne %.2f ms (%.0f i/s) sur %d images, tissu=%d"), 1000.0 * SommeDt / FMath::Max(1, NbDt), NbDt / FMath::Max(1e-3, SommeDt), NbDt,
			Corps(Ch) && Corps(Ch)->GetSkeletalMeshAsset() && Corps(Ch)->GetSkeletalMeshAsset()->GetMeshClothingAssets().Num() > 0);
		ConsoleCommand(TEXT("quit"));
	}
}
