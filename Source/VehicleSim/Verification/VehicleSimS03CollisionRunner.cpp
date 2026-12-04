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
#include "UnrealClient.h"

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
		FRotator(0.0f, 0.0f, 0.0f),
		FVector(-250.0f, 0.0f, 122.5f));
	InitialB = FTransform(
		FRotator(0.0f, 180.0f, 0.0f),
		FVector(750.0f, 0.0f, 122.5f));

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
			const FVector CameraLocation(250.0f, -1500.0f, 340.0f);
			const FRotator CameraRotation = (
				FVector(250.0f, 0.0f, 115.0f) - CameraLocation).Rotation();
			ACameraActor* VisualCamera = World->SpawnActor<ACameraActor>(
				ACameraActor::StaticClass(),
				CameraLocation,
				CameraRotation,
				SpawnParameters);
			if (VisualCamera)
			{
				VisualCamera->GetCameraComponent()->SetFieldOfView(68.0f);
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

	VehicleA->SetPhysicsVelocity(FVector(700.0f, 0.0f, 0.0f));
	VehicleB->SetPhysicsVelocity(FVector(-700.0f, 0.0f, 0.0f));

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
		if (bVisualizationMode && !bImpactScreenshotRequested)
		{
			bImpactScreenshotRequested = true;
			FScreenshotRequest::RequestScreenshot(
				TEXT("S03_CollisionImpact"),
				false,
				false);
		}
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
		if (bVisualizationMode && !bImpactScreenshotRequested)
		{
			bImpactScreenshotRequested = true;
			FScreenshotRequest::RequestScreenshot(
				TEXT("S03_CollisionImpact"),
				false,
				false);
		}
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
	const float FrontExtentX = VehicleA->GetPhysicsBody()
		->GetScaledBoxExtent().X;
	const float FrontContactThreshold = FrontExtentX * 0.75f;
	const float AFirstImpactLocalX = VehicleA->GetFirstImpactLocalX();
	const float BFirstImpactLocalX = VehicleB->GetFirstImpactLocalX();
	const FVector AFirstImpactPoint = VehicleA->GetFirstImpactPoint();
	const FVector BFirstImpactPoint = VehicleB->GetFirstImpactPoint();
	const FVector AFirstFrontCenterPoint =
		VehicleA->GetFirstFrontCenterPoint();
	const FVector BFirstFrontCenterPoint =
		VehicleB->GetFirstFrontCenterPoint();
	const float FrontPlaneSeparationCm = FMath::Abs(
		AFirstFrontCenterPoint.X - BFirstFrontCenterPoint.X);
	const float AFirstImpactImpulse = VehicleA->GetFirstImpactImpulse();
	const float BFirstImpactImpulse = VehicleB->GetFirstImpactImpulse();
	const float ACrashDeformationAlpha =
		VehicleA->GetCrashDeformationAlpha();
	const float BCrashDeformationAlpha =
		VehicleB->GetCrashDeformationAlpha();
	const bool bCosmeticDeformationAppliedA =
		VehicleA->IsCosmeticDeformationApplied();
	const bool bCosmeticDeformationAppliedB =
		VehicleB->IsCosmeticDeformationApplied();
	const bool bAHeadOnContact =
		VehicleA->HasVehicleImpact()
		&& AFirstImpactLocalX >= FrontContactThreshold
		&& FrontPlaneSeparationCm <= 10.0f;
	const bool bBHeadOnContact =
		VehicleB->HasVehicleImpact()
		&& BFirstImpactLocalX >= FrontContactThreshold
		&& FrontPlaneSeparationCm <= 10.0f;
	const bool bHeadToHeadContact = bAHeadOnContact && bBHeadOnContact;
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
		&& bHeadToHeadContact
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
		TEXT("  \"collisionMode\": \"head_to_head_longitudinal\",\n")
		TEXT("  \"physicsBackend\": \"Chaos\",\n")
		TEXT("  \"substepHz\": 240,\n")
		TEXT("  \"contactGeometry\": \"full_vehicle_box\",\n")
		TEXT("  \"staticWorldIgnoredForIsolatedVehicleContact\": true,\n")
		TEXT("  \"massKg\": 2700.000,\n")
		TEXT("  \"restitution\": 0.050,\n")
		TEXT("  \"initialSpeedPerVehicleKmh\": 25.200,\n")
		TEXT("  \"initialClosingSpeedKmh\": 50.400,\n")
		TEXT("  \"testPawns\": [\"%s\", \"%s\"],\n")
		TEXT("  \"collisionObserved\": %s,\n")
		TEXT("  \"collisionEvents\": %d,\n")
		TEXT("  \"headToHeadContact\": %s,\n")
		TEXT("  \"aFirstImpactLocalX\": %.3f,\n")
		TEXT("  \"bFirstImpactLocalX\": %.3f,\n")
		TEXT("  \"frontContactThresholdCm\": %.3f,\n")
		TEXT("  \"aFirstImpactPoint\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"bFirstImpactPoint\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"aFirstImpactImpulse\": %.3f,\n")
		TEXT("  \"bFirstImpactImpulse\": %.3f,\n")
		TEXT("  \"aFirstFrontCenterPoint\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"bFirstFrontCenterPoint\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"frontPlaneSeparationCm\": %.3f,\n")
		TEXT("  \"aCrashDeformationAlpha\": %.3f,\n")
		TEXT("  \"bCrashDeformationAlpha\": %.3f,\n")
		TEXT("  \"cosmeticDeformationAppliedA\": %s,\n")
		TEXT("  \"cosmeticDeformationAppliedB\": %s,\n")
		TEXT("  \"deformationMode\": \"cosmetic_part_transform_prototype\",\n")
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
		bHeadToHeadContact ? TEXT("true") : TEXT("false"),
		AFirstImpactLocalX,
		BFirstImpactLocalX,
		FrontContactThreshold,
		AFirstImpactPoint.X,
		AFirstImpactPoint.Y,
		AFirstImpactPoint.Z,
		BFirstImpactPoint.X,
		BFirstImpactPoint.Y,
		BFirstImpactPoint.Z,
		AFirstImpactImpulse,
		BFirstImpactImpulse,
		AFirstFrontCenterPoint.X,
		AFirstFrontCenterPoint.Y,
		AFirstFrontCenterPoint.Z,
		BFirstFrontCenterPoint.X,
		BFirstFrontCenterPoint.Y,
		BFirstFrontCenterPoint.Z,
		FrontPlaneSeparationCm,
		ACrashDeformationAlpha,
		BCrashDeformationAlpha,
		bCosmeticDeformationAppliedA ? TEXT("true") : TEXT("false"),
		bCosmeticDeformationAppliedB ? TEXT("true") : TEXT("false"),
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
		VehicleA->SetPhysicsVelocity(FVector(700.0f, 0.0f, 0.0f));
		VehicleB->SetPhysicsVelocity(FVector(-700.0f, 0.0f, 0.0f));
		GetWorld()->GetTimerManager().SetTimer(
			AcceptanceTimer,
			this,
			&AVehicleSimS03CollisionRunner::FinishAcceptance,
			3.0f,
			false);
		return;
	}

	if (!FParse::Param(
		FCommandLine::Get(),
		TEXT("ExitAfterS03CollisionAcceptance")))
	{
		UE_LOG(LogTemp, Display,
			TEXT("S03_DUAL_VEHICLE_ACCEPTANCE_READY_FOR_EXTERNAL_EXIT"));
		return;
	}

	PendingExitStatus = bPassed ? 0 : 5;
	GetWorld()->GetTimerManager().SetTimer(
		ExitTimer,
		this,
		&AVehicleSimS03CollisionRunner::RequestAcceptanceExit,
		1.0f,
		false);
}

void AVehicleSimS03CollisionRunner::RequestAcceptanceExit()
{
	if (VehicleA)
	{
		VehicleA->GetPhysicsBody()->SetSimulatePhysics(false);
		VehicleA->SetActorTickEnabled(false);
	}
	if (VehicleB)
	{
		VehicleB->GetPhysicsBody()->SetSimulatePhysics(false);
		VehicleB->SetActorTickEnabled(false);
	}

	UE_LOG(LogTemp, Display,
		TEXT("S03_DUAL_VEHICLE_ACCEPTANCE_EXIT status=%d"),
		PendingExitStatus);
	FPlatformMisc::RequestExitWithStatus(false, PendingExitStatus);
}
