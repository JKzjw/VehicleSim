#include "Verification/VehicleSimS03CollisionRunner.h"

#include "Components/BoxComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/EngineTypes.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Physics/VehicleSimCollisionTestPawn.h"
#include "TimerManager.h"

AVehicleSimS03CollisionRunner::AVehicleSimS03CollisionRunner()
{
	PrimaryActorTick.bCanEverTick = false;
}

void AVehicleSimS03CollisionRunner::BeginPlay()
{
	Super::BeginPlay();

	UWorld* World = GetWorld();
	if (!World)
	{
		FPlatformMisc::RequestExitWithStatus(false, 2);
		return;
	}

	bVisualizationMode = FParse::Param(
		FCommandLine::Get(),
		TEXT("VisualizeS03CollisionAcceptance"));

	FActorSpawnParameters SpawnParameters;
	SpawnParameters.SpawnCollisionHandlingOverride =
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	InitialA = FTransform(
		FRotator(0.0f, 180.0f, 0.0f),
		FVector(680.0f, 0.0f, 122.5f));
	InitialB = FTransform(
		FRotator(0.0f, 180.0f, 0.0f),
		FVector(700.0f, 480.0f, 122.5f));

	VehicleA = World->SpawnActor<AVehicleSimCollisionTestPawn>(
		AVehicleSimCollisionTestPawn::StaticClass(),
		InitialA,
		SpawnParameters);
	VehicleB = World->SpawnActor<AVehicleSimCollisionTestPawn>(
		AVehicleSimCollisionTestPawn::StaticClass(),
		InitialB,
		SpawnParameters);

	if (!VehicleA || !VehicleB)
	{
		FPlatformMisc::RequestExitWithStatus(false, 3);
		return;
	}

	VehicleA->SetInitialTransform(InitialA);
	VehicleB->SetInitialTransform(InitialB);
	if (bVisualizationMode)
	{
		VehicleA->SetVisualizationEnabled(FColor::Green);
		VehicleB->SetVisualizationEnabled(FColor::Red);

		if (APlayerController* PlayerController = World->GetFirstPlayerController())
		{
			const FVector CameraLocation(100.0f, 240.0f, 300.0f);
			const FRotator CameraRotation = (
				FVector(690.0f, 240.0f, 120.0f) - CameraLocation).Rotation();
			ACameraActor* VisualCamera = World->SpawnActor<ACameraActor>(
				ACameraActor::StaticClass(),
				CameraLocation,
				CameraRotation,
				SpawnParameters);
			if (VisualCamera)
			{
				VisualCamera->GetCameraComponent()->SetFieldOfView(95.0f);
				PlayerController->SetViewTargetWithBlend(VisualCamera, 0.0f);
			}
			else
			{
				for (TActorIterator<ACameraActor> It(World); It; ++It)
				{
					if (It->GetActorNameOrLabel() == TEXT("S03_Camera_CollisionTest"))
					{
						PlayerController->SetViewTargetWithBlend(*It, 0.0f);
						break;
					}
				}
			}
		}
	}
	VehicleA->GetPhysicsBody()->OnComponentHit.AddDynamic(
		this, &AVehicleSimS03CollisionRunner::HandleVehicleAHit);
	VehicleB->GetPhysicsBody()->OnComponentHit.AddDynamic(
		this, &AVehicleSimS03CollisionRunner::HandleVehicleBHit);

	VehicleA->SetPhysicsVelocity(FVector(0.0f, 200.0f, 0.0f));
	VehicleB->SetPhysicsVelocity(FVector(0.0f, -200.0f, 0.0f));

	World->GetTimerManager().SetTimer(
		AcceptanceTimer,
		this,
		&AVehicleSimS03CollisionRunner::FinishAcceptance,
		3.0f,
		false);
}

void AVehicleSimS03CollisionRunner::HandleVehicleAHit(
	UPrimitiveComponent* HitComponent,
	AActor* OtherActor,
	UPrimitiveComponent* OtherComponent,
	FVector NormalImpulse,
	const FHitResult& Hit)
{
	if (OtherActor == VehicleB)
	{
		++CollisionEvents;
	}
}

void AVehicleSimS03CollisionRunner::HandleVehicleBHit(
	UPrimitiveComponent* HitComponent,
	AActor* OtherActor,
	UPrimitiveComponent* OtherComponent,
	FVector NormalImpulse,
	const FHitResult& Hit)
{
	if (OtherActor == VehicleA)
	{
		++CollisionEvents;
	}
}

void AVehicleSimS03CollisionRunner::FinishAcceptance()
{
	if (!VehicleA || !VehicleB)
	{
		FPlatformMisc::RequestExitWithStatus(false, 4);
		return;
	}

	const FVector PositionABeforeReset = VehicleA->GetActorLocation();
	const FVector PositionBBeforeReset = VehicleB->GetActorLocation();
	const float SpeedABeforeReset = VehicleA->GetPhysicsVelocity().Size() * 0.036f;
	const float SpeedBBeforeReset = VehicleB->GetPhysicsVelocity().Size() * 0.036f;
	const float VerticalDriftCm = FMath::Max(
		FMath::Abs(PositionABeforeReset.Z - InitialA.GetLocation().Z),
		FMath::Abs(PositionBBeforeReset.Z - InitialB.GetLocation().Z));

	IVehicleControlInterface::Execute_ResetVehicle(VehicleA, InitialA);
	IVehicleControlInterface::Execute_ResetVehicle(VehicleB, InitialB);

	const FVector PositionAAfterReset = VehicleA->GetActorLocation();
	const FVector PositionBAfterReset = VehicleB->GetActorLocation();
	const bool bResetPositionsValid =
		PositionAAfterReset.Equals(InitialA.GetLocation(), 0.5f)
		&& PositionBAfterReset.Equals(InitialB.GetLocation(), 0.5f);
	const bool bResetVelocitiesValid =
		VehicleA->GetPhysicsVelocity().IsNearlyZero(0.5f)
		&& VehicleB->GetPhysicsVelocity().IsNearlyZero(0.5f);
	const bool bVerticalMotionContained = VerticalDriftCm <= 50.0f;
	const bool bPassed =
		CollisionEvents > 0
		&& bVerticalMotionContained
		&& bResetPositionsValid
		&& bResetVelocitiesValid;

	const FString ReportPath = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TEXT("S03"),
		TEXT("DualVehicleCollision.json"));
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(ReportPath), true);

	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"isolated_rigid_body_proxy\",\n")
		TEXT("  \"gravityDisabled\": true,\n")
		TEXT("  \"initialSpeedKmh\": 7.200,\n")
		TEXT("  \"testPawns\": [\"%s\", \"%s\"],\n")
		TEXT("  \"collisionObserved\": %s,\n")
		TEXT("  \"collisionEvents\": %d,\n")
		TEXT("  \"positionABeforeReset\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"positionBBeforeReset\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"speedABeforeResetKmh\": %.3f,\n")
		TEXT("  \"speedBBeforeResetKmh\": %.3f,\n")
		TEXT("  \"verticalDriftCm\": %.3f,\n")
		TEXT("  \"verticalMotionContained\": %s,\n")
		TEXT("  \"resetPositionsValid\": %s,\n")
		TEXT("  \"resetVelocitiesValid\": %s\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*VehicleA->GetName(),
		*VehicleB->GetName(),
		CollisionEvents > 0 ? TEXT("true") : TEXT("false"),
		CollisionEvents,
		PositionABeforeReset.X,
		PositionABeforeReset.Y,
		PositionABeforeReset.Z,
		PositionBBeforeReset.X,
		PositionBBeforeReset.Y,
		PositionBBeforeReset.Z,
		SpeedABeforeReset,
		SpeedBBeforeReset,
		VerticalDriftCm,
		bVerticalMotionContained ? TEXT("true") : TEXT("false"),
		bResetPositionsValid ? TEXT("true") : TEXT("false"),
		bResetVelocitiesValid ? TEXT("true") : TEXT("false"));

	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogTemp, Display, TEXT("S03_DUAL_VEHICLE_ACCEPTANCE=%s"), *ReportPath);

	if (bVisualizationMode)
	{
		CollisionEvents = 0;
		VehicleA->SetPhysicsVelocity(FVector(0.0f, 200.0f, 0.0f));
		VehicleB->SetPhysicsVelocity(FVector(0.0f, -200.0f, 0.0f));
		GetWorld()->GetTimerManager().SetTimer(
			AcceptanceTimer,
			this,
			&AVehicleSimS03CollisionRunner::FinishAcceptance,
			3.0f,
			false);
		return;
	}

	FPlatformMisc::RequestExitWithStatus(false, bPassed ? 0 : 5);
}
