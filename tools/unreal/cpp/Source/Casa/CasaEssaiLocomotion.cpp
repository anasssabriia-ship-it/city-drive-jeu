#include "CasaEssaiLocomotion.h"
#include "CasaControleur.h"
#include "CasaAnimPersonnage.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputMappingContext.h"
#include "InputAction.h"
#include "Components/SkeletalMeshComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "UnrealClient.h"
#include "Serialization/JsonWriter.h"
#include "Serialization/JsonSerializer.h"

ACasaEssaiLocomotion::ACasaEssaiLocomotion()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
}
void ACasaEssaiLocomotion::BeginPlay()
{
	Super::BeginPlay();
	FParse::Value(FCommandLine::Get(), TEXT("CasaLocomotionSortie="), Dossier);
	if (Dossier.IsEmpty()) Dossier = FPaths::ProjectSavedDir() / TEXT("Locomotion");
	IFileManager::Get().MakeDirectory(*Dossier, true);
	Csv = TEXT("t_s,phase,speed_cm_s,look_yaw_deg,look_pitch_deg,head_yaw_deg,falling,x_cm,y_cm,z_cm\n");
}
void ACasaEssaiLocomotion::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bTermine) return;
	ACasaControleur* PC = Cast<ACasaControleur>(UGameplayStatics::GetPlayerController(this, 0));
	ACharacter* Ch = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
	if (!Ch || GetWorld()->GetRealTimeSeconds() < 12.f) return;
	USkeletalMeshComponent* Sk = Ch->FindComponentByTag<USkeletalMeshComponent>(TEXT("casa_corps"));
	if (!Sk) Sk = Ch->GetMesh();
	UCasaAnimPersonnage* Anim = Cast<UCasaAnimPersonnage>(Sk->GetAnimInstance());
	if (!Anim || Sk->GetBoneIndex(TEXT("Head")) == INDEX_NONE) return;
	const double Now = GetWorld()->GetRealTimeSeconds();
	if (Debut < 0.)
	{
		Debut = Now;
		Camera = GetWorld()->SpawnActor<ACameraActor>();
		Camera->GetCameraComponent()->SetFieldOfView(55.f);
		PC->SetViewTarget(Camera);
	}
	const float T = Now - Debut;
	const int32 NewPhase = T < 2 ? 0 : T < 4 ? 1 : T < 6 ? 2 : T < 8 ? 3 : T < 11 ? 4 : T < 14 ? 5 : T < 17 ? 6 : T < 19 ? 7 : T < 21 ? 8 : 9;
	const TCHAR* Names[] = { TEXT("neutre"), TEXT("regard_gauche"), TEXT("regard_droite"), TEXT("regard_derriere"), TEXT("marche"), TEXT("course"), TEXT("arret"), TEXT("virage"), TEXT("saut"), TEXT("reception") };
	if (NewPhase != Phase)
	{
		Phase = NewPhase;
		if (Phase == 4) { DebutMarche = Ch->GetActorLocation(); }
		if (Phase == 5) { DistanceMarche = FVector::Dist2D(DebutMarche, Ch->GetActorLocation()); }
		if (Phase == 8) Ch->Jump();
		if (Phase == 9) Ch->StopJumping();
		UE_LOG(LogTemp, Display, TEXT("[locomotion] phase %s"), Names[Phase]);
	}
	// Offscreen viewports flush physical key states; inject the real mapped actions continuously instead.
	static const UInputMappingContext* Context = LoadObject<UInputMappingContext>(nullptr, TEXT("/Game/Input/IMC_Sandbox.IMC_Sandbox"));
	if (Context && PC->GetLocalPlayer())
		if (auto* Inputs = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
			for (const FEnhancedActionKeyMapping& Mapping : Context->GetMappings())
			{
				const bool Active = ((Phase == 4 || Phase == 5) && Mapping.Key == EKeys::W) || (Phase == 5 && Mapping.Key == EKeys::LeftShift) || (Phase == 7 && Mapping.Key == EKeys::D);
				if (Active && Mapping.Action) Inputs->InjectInputForAction(Mapping.Action, FInputActionValue(Mapping.Action->ValueType, FVector(1., 0., 0.)), Mapping.Modifiers, Mapping.Triggers);
			}
	const float CameraYaw = Phase == 1 ? -45.f : Phase == 2 ? 45.f : Phase == 3 ? 170.f : 0.f;
	PC->SetControlRotation(FRotator(Phase == 2 ? 15.f : 0.f, Ch->GetActorRotation().Yaw + CameraYaw, 0.f));
	const FVector Cam = Ch->GetActorLocation() + Ch->GetActorForwardVector() * 350.f + Ch->GetActorRightVector() * 250.f + FVector(0, 0, 80.f);
	Camera->SetActorLocationAndRotation(Cam, (Ch->GetActorLocation() + FVector(0, 0, 25.f) - Cam).Rotation());
	const FQuat Head = Sk->GetSocketQuaternion(TEXT("Head"));
	if (!bCalibre && T > 1.f) { DirectionTeteLocale = Head.UnrotateVector(Ch->GetActorForwardVector()); bCalibre = true; }
	const FVector Facing = Head.RotateVector(DirectionTeteLocale);
	const float HeadYaw = FMath::FindDeltaAngleDegrees(Ch->GetActorRotation().Yaw, Facing.Rotation().Yaw);
	const FVector2D Look = Anim->RegardLocomotion();
	const float Speed = Ch->GetVelocity().Size2D();
	RegardMax = FMath::Max(RegardMax, FMath::Abs(float(Look.X))); PitchMax = FMath::Max(PitchMax, FMath::Abs(float(Look.Y)));
	if (Phase == 1) RegardGauche = HeadYaw;
	if (Phase == 2) RegardDroite = HeadYaw;
	if (Phase == 5) VitesseCourse = FMath::Max(VitesseCourse, Speed);
	if (Phase == 6) VitesseArret = Speed;
	if (Phase >= 8 && Ch->GetCharacterMovement()->IsFalling()) bSautVu = true;
	if (Now - DerniereMesure > .1)
	{
		DerniereMesure = Now;
		const FVector P = Ch->GetActorLocation();
		Csv += FString::Printf(TEXT("%.3f,%s,%.3f,%.3f,%.3f,%.3f,%d,%.3f,%.3f,%.3f\n"), T, Names[Phase], Speed, Look.X, Look.Y, HeadYaw, Ch->GetCharacterMovement()->IsFalling(), P.X, P.Y, P.Z);
	}
	const float StartTimes[] = { 0,2,4,6,8,11,14,17,19,21 };
	if (Photo != Phase && T - StartTimes[Phase] > 1.2f)
	{
		Photo = Phase;
		FScreenshotRequest::RequestScreenshot(Dossier / FString::Printf(TEXT("%02d_%s.png"), Phase, Names[Phase]), false, false);
	}
	if (T > 23.f)
	{
		bTermine = true;
		const bool Passed = RegardGauche < -8.f && RegardDroite > 8.f && RegardMax <= 55.1f && PitchMax <= 30.1f && DistanceMarche > 50.f && VitesseCourse > 50.f && VitesseArret < 15.f && bSautVu && Ch->GetCharacterMovement()->IsMovingOnGround();
		TSharedRef<FJsonObject> Report = MakeShared<FJsonObject>();
		Report->SetBoolField(TEXT("passed"), Passed); Report->SetNumberField(TEXT("left_head_yaw_deg"), RegardGauche); Report->SetNumberField(TEXT("right_head_yaw_deg"), RegardDroite); Report->SetNumberField(TEXT("max_look_yaw_deg"), RegardMax); Report->SetNumberField(TEXT("max_look_pitch_deg"), PitchMax); Report->SetNumberField(TEXT("walk_distance_cm"), DistanceMarche); Report->SetNumberField(TEXT("sprint_speed_cm_s"), VitesseCourse); Report->SetNumberField(TEXT("stopped_speed_cm_s"), VitesseArret); Report->SetBoolField(TEXT("jump_observed"), bSautVu); Report->SetBoolField(TEXT("landed"), Ch->GetCharacterMovement()->IsMovingOnGround());
		FString Json; FJsonSerializer::Serialize(Report, TJsonWriterFactory<>::Create(&Json)); FFileHelper::SaveStringToFile(Json, *(Dossier / TEXT("validation.json"))); FFileHelper::SaveStringToFile(Csv, *(Dossier / TEXT("mesures.csv"))); UE_LOG(LogTemp, Display, TEXT("[locomotion] %s %s"), Passed ? TEXT("PASS") : TEXT("FAIL"), *Json); PC->ConsoleCommand(TEXT("quit"));
	}
}
