#include "Verification/VehicleV04HeadOnRunner.h"

#include "Components/PrimitiveComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Core/Interfaces/VehicleControlInterface.h"
#include "Data/VehicleSceneRegistryDataAsset.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/PointLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PhysicsEngine/BodyInstance.h"
#include "PhysicsEngine/BodySetup.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "Vehicles/VehicleActor.h"

DEFINE_LOG_CATEGORY_STATIC(LogCV04HeadOn, Log, All);

namespace
{
	constexpr float HeadOnLaneY = -600.0f;

	AStaticMeshActor* FindS03CollisionProxyHeadOn(UWorld* World)
	{
		if (!World)
		{
			return nullptr;
		}

		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			const UStaticMesh* Mesh = It->GetStaticMeshComponent()
				? It->GetStaticMeshComponent()->GetStaticMesh()
				: nullptr;
			if (Mesh && Mesh->GetPathName().Contains(TEXT("SM_S03_Collision")))
			{
				return *It;
			}
		}
		return nullptr;
	}

	void EnsureHeadOnS03CollisionProxyRuntimeShape(UWorld* World)
	{
		AStaticMeshActor* CollisionProxy = FindS03CollisionProxyHeadOn(World);
		UStaticMeshComponent* Component = CollisionProxy
			? CollisionProxy->GetStaticMeshComponent()
			: nullptr;
		UStaticMesh* Mesh = Component ? Component->GetStaticMesh() : nullptr;
		UBodySetup* BodySetup = Mesh ? Mesh->GetBodySetup() : nullptr;
		if (!BodySetup)
		{
			return;
		}

		if (BodySetup->AggGeom.GetElementCount() == 0
			&& BodySetup->GetCollisionTraceFlag()
				!= ECollisionTraceFlag::CTF_UseComplexAsSimple)
		{
			BodySetup->CollisionTraceFlag =
				ECollisionTraceFlag::CTF_UseComplexAsSimple;
			BodySetup->InvalidatePhysicsData();
			BodySetup->CreatePhysicsMeshes();
			Component->RecreatePhysicsState();
			UE_LOG(LogCV04HeadOn, Warning,
				TEXT("C_V04_HEAD_ON: enabled temporary complex-as-simple collision for the saved S03 proxy."));
		}
	}

	void StopHeadOnVehicle(AVehicleActor* Vehicle)
	{
		if (!Vehicle)
		{
			return;
		}

		if (UPrimitiveComponent* Root = Cast<UPrimitiveComponent>(
			Vehicle->GetRootComponent()))
		{
			Root->SetPhysicsLinearVelocity(FVector::ZeroVector);
			Root->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
			Root->WakeAllRigidBodies();
		}
	}

	float ComputeHeadOnForwardExtent(
		AVehicleActor* Vehicle,
		const FVector& Direction)
	{
		UPrimitiveComponent* Root = Vehicle
			? Cast<UPrimitiveComponent>(Vehicle->GetRootComponent())
			: nullptr;
		if (!Root)
		{
			return 180.0f;
		}

		FBox LocalBounds(ForceInit);
		if (const FBodyInstance* BodyInstance = Root->GetBodyInstance())
		{
			if (const UBodySetup* BodySetup = BodyInstance->GetBodySetup())
			{
				LocalBounds = BodySetup->AggGeom.CalcAABB(FTransform::Identity);
			}
		}
		if (!LocalBounds.IsValid)
		{
			LocalBounds = Root->Bounds.GetBox();
		}

		const FBox WorldBounds = LocalBounds.TransformBy(
			Root->GetComponentTransform());
		const FVector Origin = Vehicle->GetActorLocation();
		float ForwardExtent = 0.0f;
		for (int32 X = 0; X < 2; ++X)
		{
			for (int32 Y = 0; Y < 2; ++Y)
			{
				for (int32 Z = 0; Z < 2; ++Z)
				{
					const FVector Corner(
						X ? WorldBounds.Max.X : WorldBounds.Min.X,
						Y ? WorldBounds.Max.Y : WorldBounds.Min.Y,
						Z ? WorldBounds.Max.Z : WorldBounds.Min.Z);
					ForwardExtent = FMath::Max(
						ForwardExtent,
						FVector::DotProduct(Corner - Origin, Direction));
				}
			}
		}
		return ForwardExtent;
	}

	float GetHeadOnForwardImpactLimit(const AVehicleActor* Vehicle)
	{
		if (!Vehicle)
		{
			return 180.0f;
		}
		return FMath::Max(
			180.0f,
			ComputeHeadOnForwardExtent(
				const_cast<AVehicleActor*>(Vehicle),
				Vehicle->GetActorForwardVector()) * 1.15f);
	}
}

AVehicleV04HeadOnRunner::AVehicleV04HeadOnRunner()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AVehicleV04HeadOnRunner::BeginPlay()
{
	Super::BeginPlay();
	FString SharedVehicleId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CVehicleId="),
		SharedVehicleId);
	TargetVehicleIdA = SharedVehicleId.IsEmpty()
		? GetTargetVehicleId(TEXT("CVehicleA="))
		: FName(*SharedVehicleId.ToUpper());
	TargetVehicleIdB = SharedVehicleId.IsEmpty()
		? GetTargetVehicleId(TEXT("CVehicleB="))
		: FName(*SharedVehicleId.ToUpper());
	FString ConfiguredSceneId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CSceneId="),
		ConfiguredSceneId);
	TargetSceneId = ConfiguredSceneId.IsEmpty()
		? FName(TEXT("S03"))
		: FName(*ConfiguredSceneId.ToUpper());
	bVisualizationMode = FParse::Param(
		FCommandLine::Get(),
		TEXT("VisualizeCHeadOnAcceptance"));
	FString ConfiguredSceneId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CSceneId="),
		ConfiguredSceneId);
	TargetSceneId = ConfiguredSceneId.IsEmpty()
		? FName(TEXT("S03"))
		: FName(*ConfiguredSceneId.ToUpper());
	GetWorld()->GetTimerManager().SetTimerForNextTick(
		this,
		&AVehicleV04HeadOnRunner::StartScene);
}

FName AVehicleV04HeadOnRunner::GetTargetVehicleId(
	const TCHAR* ParameterName) const
{
	FString ConfiguredVehicleId;
	FParse::Value(
		FCommandLine::Get(),
		ParameterName,
		ConfiguredVehicleId);
	return ConfiguredVehicleId.IsEmpty()
		? FName(TEXT("V04"))
		: FName(*ConfiguredVehicleId.ToUpper());
}

FString AVehicleV04HeadOnRunner::GetReportPath() const
{
	const FString VehicleAId = TargetVehicleIdA.ToString();
	const FString VehicleBId = TargetVehicleIdB.ToString();
	const FString ReportFilename = TargetVehicleIdA == TargetVehicleIdB
		? FString::Printf(TEXT("C_%sHeadOnCollision.json"), *VehicleAId)
		: FString::Printf(
			TEXT("C_%s_vs_%sHeadOnCollision.json"),
			*VehicleAId,
			*VehicleBId);
	return FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TargetSceneId.ToString(),
		ReportFilename);
}

void AVehicleV04HeadOnRunner::StartScene()
{
	UWorld* World = GetWorld();
	UGameInstance* GameInstance = GetGameInstance();
	UVehicleSceneManagerSubsystem* Manager = GameInstance
		? GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>()
		: nullptr;
	if (!World || !Manager)
	{
		UE_LOG(LogCV04HeadOn, Error,
			TEXT("C_V04_HEAD_ON: FAIL missing world or scene manager."));
		FinishAcceptance();
		return;
	}
	FString RegistryPath;
	if (FParse::Value(
		FCommandLine::Get(),
		TEXT("CRegistryPath="),
		RegistryPath)
		&& !RegistryPath.IsEmpty())
	{
		UVehicleSceneRegistryDataAsset* AuditRegistry =
			Cast<UVehicleSceneRegistryDataAsset>(
				StaticLoadObject(
					UVehicleSceneRegistryDataAsset::StaticClass(),
					nullptr,
					*RegistryPath));
		if (!AuditRegistry)
		{
			UE_LOG(LogCV04HeadOn, Error,
				TEXT("C_V04_HEAD_ON: FAIL unable to load registry %s"),
				*RegistryPath);
			FinishAcceptance();
			return;
		}
		Manager->SetRegistry(AuditRegistry);
	}

	FString Message;
	const TArray<FName> VehicleIds = {
		TargetVehicleIdA,
		TargetVehicleIdB
	};
	const EVehicleSceneOperationResult Result =
		Manager->ActivateSceneInCurrentWorld(
			TargetSceneId,
			VehicleIds,
			Message);
	const TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
	if (Result != EVehicleSceneOperationResult::Success
		|| Vehicles.Num() != 2
		|| !IsValid(Vehicles[0])
		|| !IsValid(Vehicles[1]))
	{
		UE_LOG(LogCV04HeadOn, Error,
			TEXT("C_V04_HEAD_ON: FAIL scene spawn message=%s"), *Message);
		FinishAcceptance();
		return;
	}

	if (TargetSceneId == TEXT("S03"))
	{
		EnsureHeadOnS03CollisionProxyRuntimeShape(World);
	}
	VehicleA = Vehicles[0];
	VehicleB = Vehicles[1];
	VehicleA->EnsurePhysicsReadyForAcceptance();
	VehicleB->EnsurePhysicsReadyForAcceptance();

	constexpr float InitialFaceGapCm = 200.0f;
	const FVector SceneOrigin = VehicleA->GetActorLocation();
	const float HeadOnZ =
		TargetSceneId == TEXT("S03") ? 10.0f : SceneOrigin.Z;
	VehicleA->SetActorRotation(FRotator::ZeroRotator);
	VehicleA->SetActorLocation(FVector::ZeroVector);
	const float ForwardExtentA = ComputeHeadOnForwardExtent(
		VehicleA,
		FVector::ForwardVector);
	VehicleB->SetActorRotation(FRotator(0.0f, 180.0f, 0.0f));
	VehicleB->SetActorLocation(FVector::ZeroVector);
	const float ForwardExtentB = ComputeHeadOnForwardExtent(
		VehicleB,
		FVector::BackwardVector);
	const float CenterOffset =
		(ForwardExtentA + ForwardExtentB + InitialFaceGapCm) * 0.5f;

	InitialA = FTransform(
		FRotator::ZeroRotator,
		FVector(
			SceneOrigin.X - CenterOffset,
			SceneOrigin.Y + HeadOnLaneY,
			HeadOnZ));
	InitialB = FTransform(
		FRotator(0.0f, 180.0f, 0.0f),
		FVector(
			SceneOrigin.X + CenterOffset,
			SceneOrigin.Y + HeadOnLaneY,
			HeadOnZ));
	IVehicleControlInterface::Execute_ResetVehicle(VehicleA, InitialA);
	IVehicleControlInterface::Execute_ResetVehicle(VehicleB, InitialB);

	if (bVisualizationMode)
	{
		FActorSpawnParameters CameraSpawnParameters;
		CameraSpawnParameters.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		const FVector CameraLocation(0.0f, -100.0f, 260.0f);
		const FRotator CameraRotation =
			(FVector(0.0f, HeadOnLaneY, 65.0f) - CameraLocation).Rotation();
		ACameraActor* VisualCamera = World->SpawnActor<ACameraActor>(
			ACameraActor::StaticClass(),
			CameraLocation,
			CameraRotation,
			CameraSpawnParameters);
		if (VisualCamera)
		{
			UCameraComponent* CameraComponent =
				VisualCamera->GetCameraComponent();
			CameraComponent->SetFieldOfView(62.0f);
			FPostProcessSettings& PostProcess =
				CameraComponent->PostProcessSettings;
			PostProcess.bOverride_AutoExposureBias = true;
			PostProcess.AutoExposureBias = 0.0f;
			PostProcess.bOverride_MotionBlurAmount = true;
			PostProcess.MotionBlurAmount = 0.0f;
			if (APlayerController* PlayerController =
				World->GetFirstPlayerController())
			{
				PlayerController->SetViewTargetWithBlend(VisualCamera, 0.0f);
			}
		}
		APointLight* VisualLight = World->SpawnActor<APointLight>(
			APointLight::StaticClass(),
			FVector(0.0f, HeadOnLaneY, 420.0f),
			FRotator::ZeroRotator,
			CameraSpawnParameters);
		if (VisualLight)
		{
			if (UPointLightComponent* LightComponent =
				Cast<UPointLightComponent>(
					VisualLight->GetLightComponent()))
			{
				LightComponent->SetMobility(EComponentMobility::Movable);
				LightComponent->SetIntensity(50000.0f);
				LightComponent->SetAttenuationRadius(3000.0f);
				LightComponent->SetLightColor(FLinearColor::White);
			}
		}
	}

	if (UPrimitiveComponent* RootA = Cast<UPrimitiveComponent>(VehicleA->GetRootComponent()))
	{
		RootA->OnComponentHit.AddDynamic(
			this,
			&AVehicleV04HeadOnRunner::HandleVehicleAHit);
	}
	if (UPrimitiveComponent* RootB = Cast<UPrimitiveComponent>(VehicleB->GetRootComponent()))
	{
		RootB->OnComponentHit.AddDynamic(
			this,
			&AVehicleV04HeadOnRunner::HandleVehicleBHit);
	}

	Phase = 1;
	PhaseElapsedSeconds = 0.0;
	UE_LOG(LogCV04HeadOn, Display,
		TEXT("C_V04_HEAD_ON: scene spawned ids=%s,%s A=%s B=%s initialA=%s initialB=%s forwardA=%.3f forwardB=%.3f faceGap=%.3f"),
		*TargetVehicleIdA.ToString(),
		*TargetVehicleIdB.ToString(),
		*VehicleA->GetName(),
		*VehicleB->GetName(),
		*InitialA.GetLocation().ToCompactString(),
		*InitialB.GetLocation().ToCompactString(),
		ForwardExtentA,
		ForwardExtentB,
		InitialFaceGapCm);
}

void AVehicleV04HeadOnRunner::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	PhaseElapsedSeconds += DeltaSeconds;

	if (Phase == 1 && PhaseElapsedSeconds >= 1.5)
	{
		const float SpeedCmPerSecond = 850.0f;
		if (UPrimitiveComponent* RootA = Cast<UPrimitiveComponent>(VehicleA->GetRootComponent()))
		{
			RootA->SetPhysicsLinearVelocity(
				VehicleA->GetActorForwardVector() * SpeedCmPerSecond);
			RootA->WakeAllRigidBodies();
		}
		if (UPrimitiveComponent* RootB = Cast<UPrimitiveComponent>(VehicleB->GetRootComponent()))
		{
			RootB->SetPhysicsLinearVelocity(
				VehicleB->GetActorForwardVector() * SpeedCmPerSecond);
			RootB->WakeAllRigidBodies();
		}
		SpeedBeforeImpactA = VehicleA->GetVelocity().Size() * 0.036f;
		SpeedBeforeImpactB = VehicleB->GetVelocity().Size() * 0.036f;
		Phase = 2;
		PhaseElapsedSeconds = 0.0;
		UE_LOG(LogCV04HeadOn, Display,
			TEXT("C_V04_HEAD_ON: launched A=%.3f km/h B=%.3f km/h closing=%.3f km/h"),
			SpeedBeforeImpactA,
			SpeedBeforeImpactB,
			SpeedBeforeImpactA + SpeedBeforeImpactB);
		return;
	}

	if (Phase == 2 && PhaseElapsedSeconds >= 2.0)
	{
		bVisualDeformationA = VehicleA->HasImpactDeformation();
		bVisualDeformationB = VehicleB->HasImpactDeformation();
		StopHeadOnVehicle(VehicleA);
		StopHeadOnVehicle(VehicleB);
		IVehicleControlInterface::Execute_ResetVehicle(VehicleA, InitialA);
		IVehicleControlInterface::Execute_ResetVehicle(VehicleB, InitialB);
		ResetImmediateSpeedAKmh = VehicleA->GetVelocity().Size() * 0.036f;
		ResetImmediateSpeedBKmh = VehicleB->GetVelocity().Size() * 0.036f;
		Phase = 3;
		PhaseElapsedSeconds = 0.0;
		return;
	}

	if (Phase == 3 && PhaseElapsedSeconds >= 1.0)
	{
		FinishAcceptance();
	}
}

void AVehicleV04HeadOnRunner::HandleVehicleAHit(
	UPrimitiveComponent* HitComponent,
	AActor* OtherActor,
	UPrimitiveComponent* OtherComponent,
	FVector NormalImpulse,
	const FHitResult& Hit)
{
	if (OtherActor != VehicleB)
	{
		return;
	}

	if (!bVehicleANotified)
	{
		++CollisionEvents;
		bVehicleANotified = true;
		ImpactLocalXA = static_cast<float>(
			VehicleA->GetActorTransform().InverseTransformPosition(Hit.ImpactPoint).X);
		ImpactImpulseA = static_cast<float>(NormalImpulse.Size());
		SpeedAfterImpactA = VehicleA->GetVelocity().Size() * 0.036f;
		VehicleA->ApplyCollisionDamage(
			SpeedBeforeImpactA,
			ImpactImpulseA * 0.01f);
		UE_LOG(LogCV04HeadOn, Display,
			TEXT("C_V04_HEAD_ON: vehicleA hit other=%s impactLocalX=%.3f impulse=%.3f component=%s"),
			*GetNameSafe(OtherActor),
			ImpactLocalXA,
			ImpactImpulseA,
			*GetNameSafe(HitComponent));
		if (bVisualizationMode && !bScreenshotRequested)
		{
			bScreenshotRequested = true;
			GetWorldTimerManager().SetTimer(
				ImpactScreenshotTimer,
				this,
				&AVehicleV04HeadOnRunner::CaptureImpactScreenshot,
				0.12f,
				false);
		}
	}
}

void AVehicleV04HeadOnRunner::HandleVehicleBHit(
	UPrimitiveComponent* HitComponent,
	AActor* OtherActor,
	UPrimitiveComponent* OtherComponent,
	FVector NormalImpulse,
	const FHitResult& Hit)
{
	if (OtherActor != VehicleA)
	{
		return;
	}

	if (!bVehicleBNotified)
	{
		++CollisionEvents;
		bVehicleBNotified = true;
		ImpactLocalXB = static_cast<float>(
			VehicleB->GetActorTransform().InverseTransformPosition(Hit.ImpactPoint).X);
		ImpactImpulseB = static_cast<float>(NormalImpulse.Size());
		SpeedAfterImpactB = VehicleB->GetVelocity().Size() * 0.036f;
		VehicleB->ApplyCollisionDamage(
			SpeedBeforeImpactB,
			ImpactImpulseB * 0.01f);
		UE_LOG(LogCV04HeadOn, Display,
			TEXT("C_V04_HEAD_ON: vehicleB hit other=%s impactLocalX=%.3f impulse=%.3f component=%s"),
			*GetNameSafe(OtherActor),
			ImpactLocalXB,
			ImpactImpulseB,
			*GetNameSafe(HitComponent));
		if (bVisualizationMode && !bScreenshotRequested)
		{
			bScreenshotRequested = true;
			GetWorldTimerManager().SetTimer(
				ImpactScreenshotTimer,
				this,
				&AVehicleV04HeadOnRunner::CaptureImpactScreenshot,
				0.12f,
				false);
		}
	}
}

void AVehicleV04HeadOnRunner::CaptureImpactScreenshot()
{
	const FString ScreenshotName = FString::Printf(
		TEXT("C_%sHeadOn_Impact"),
		*TargetVehicleIdA.ToString());
	FScreenshotRequest::RequestScreenshot(
		ScreenshotName,
		false,
		false);
}

void AVehicleV04HeadOnRunner::FinishAcceptance()
{
	if (bCompleted)
	{
		return;
	}
	bCompleted = true;

	const bool bVehiclesValid = IsValid(VehicleA) && IsValid(VehicleB);
	const bool bCollisionObserved = bVehicleANotified && bVehicleBNotified;
	const float ImpactLimitA = GetHeadOnForwardImpactLimit(VehicleA);
	const float ImpactLimitB = GetHeadOnForwardImpactLimit(VehicleB);
	const bool bHeadToHeadContact =
		ImpactLocalXA > 0.0f
		&& ImpactLocalXB > 0.0f
		&& ImpactLocalXA < ImpactLimitA
		&& ImpactLocalXB < ImpactLimitB;
	const bool bImpulseObserved = ImpactImpulseA > 1000.0f || ImpactImpulseB > 1000.0f;
	const FVector DeltaA = bVehiclesValid
		? VehicleA->GetActorLocation() - InitialA.GetLocation()
		: FVector::ZeroVector;
	const FVector DeltaB = bVehiclesValid
		? VehicleB->GetActorLocation() - InitialB.GetLocation()
		: FVector::ZeroVector;
	const float YawDeltaA = bVehiclesValid
		? FMath::Abs(FMath::FindDeltaAngleDegrees(
			InitialA.Rotator().Yaw,
			VehicleA->GetActorRotation().Yaw))
		: 180.0f;
	const float YawDeltaB = bVehiclesValid
		? FMath::Abs(FMath::FindDeltaAngleDegrees(
			InitialB.Rotator().Yaw,
			VehicleB->GetActorRotation().Yaw))
		: 180.0f;
	const float SpeedAfterResetA = bVehiclesValid
		? ResetImmediateSpeedAKmh
		: 999.0f;
	const float SpeedAfterResetB = bVehiclesValid
		? ResetImmediateSpeedBKmh
		: 999.0f;
	const bool bResetPassed =
		FVector::Dist2D(VehicleA->GetActorLocation(), InitialA.GetLocation()) <= 5.0f
		&& FVector::Dist2D(VehicleB->GetActorLocation(), InitialB.GetLocation()) <= 5.0f
		&& FMath::Abs(DeltaA.Z) <= 40.0f
		&& FMath::Abs(DeltaB.Z) <= 40.0f
		&& YawDeltaA <= 1.0f
		&& YawDeltaB <= 1.0f
		&& SpeedAfterResetA <= 0.5f
		&& SpeedAfterResetB <= 0.5f
		&& !VehicleA->HasImpactDeformation()
		&& !VehicleB->HasImpactDeformation();
	const bool bVerticalMotionContained =
		bVehiclesValid
		&& FMath::Abs(DeltaA.Z) <= 80.0f
		&& FMath::Abs(DeltaB.Z) <= 80.0f;
	const bool bPassed =
		bVehiclesValid
		&& bCollisionObserved
		&& bHeadToHeadContact
		&& bImpulseObserved
		&& bVerticalMotionContained
		&& bResetPassed;

	const FString ReportPath = GetReportPath();
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(ReportPath), true);
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"real_chaos_vehicle_head_on\",\n")
		TEXT("  \"sceneId\": \"%s\",\n")
		TEXT("  \"vehicleIds\": [\"%s\", \"%s\"],\n")
		TEXT("  \"vehicles\": [\"%s\", \"%s\"],\n")
		TEXT("  \"collisionObserved\": %s,\n")
		TEXT("  \"collisionEvents\": %d,\n")
		TEXT("  \"headToHeadContact\": %s,\n")
		TEXT("  \"impactLocalXA\": %.3f,\n")
		TEXT("  \"impactLocalXB\": %.3f,\n")
		TEXT("  \"impactLimitA\": %.3f,\n")
		TEXT("  \"impactLimitB\": %.3f,\n")
		TEXT("  \"impactImpulseA\": %.3f,\n")
		TEXT("  \"impactImpulseB\": %.3f,\n")
		TEXT("  \"speedBeforeImpactAKmh\": %.3f,\n")
		TEXT("  \"speedBeforeImpactBKmh\": %.3f,\n")
		TEXT("  \"closingSpeedKmh\": %.3f,\n")
		TEXT("  \"speedAfterImpactAKmh\": %.3f,\n")
		TEXT("  \"speedAfterImpactBKmh\": %.3f,\n")
		TEXT("  \"visualDeformationA\": %s,\n")
		TEXT("  \"visualDeformationB\": %s,\n")
		TEXT("  \"verticalMotionContained\": %s,\n")
		TEXT("  \"resetPassed\": %s,\n")
		TEXT("  \"resetDeltaA\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"resetDeltaB\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"resetSpeedAKmh\": %.3f,\n")
		TEXT("  \"resetSpeedBKmh\": %.3f\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*TargetSceneId.ToString(),
		*TargetVehicleIdA.ToString(),
		*TargetVehicleIdB.ToString(),
		bVehiclesValid ? *VehicleA->GetName() : TEXT("None"),
		bVehiclesValid ? *VehicleB->GetName() : TEXT("None"),
		bCollisionObserved ? TEXT("true") : TEXT("false"),
		CollisionEvents,
		bHeadToHeadContact ? TEXT("true") : TEXT("false"),
		ImpactLocalXA,
		ImpactLocalXB,
		ImpactLimitA,
		ImpactLimitB,
		ImpactImpulseA,
		ImpactImpulseB,
		SpeedBeforeImpactA,
		SpeedBeforeImpactB,
		SpeedBeforeImpactA + SpeedBeforeImpactB,
		SpeedAfterImpactA,
		SpeedAfterImpactB,
		bVisualDeformationA ? TEXT("true") : TEXT("false"),
		bVisualDeformationB ? TEXT("true") : TEXT("false"),
		bVerticalMotionContained ? TEXT("true") : TEXT("false"),
		bResetPassed ? TEXT("true") : TEXT("false"),
		DeltaA.X,
		DeltaA.Y,
		DeltaA.Z,
		DeltaB.X,
		DeltaB.Y,
		DeltaB.Z,
		SpeedAfterResetA,
		SpeedAfterResetB);
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogCV04HeadOn, Display,
		TEXT("C_V04_HEAD_ON: scene=%s %s collision=%d headOn=%d impulseA=%.3f impulseB=%.3f localXA=%.3f localXB=%.3f reset=%d report=%s"),
		*TargetSceneId.ToString(),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		bCollisionObserved,
		bHeadToHeadContact,
		ImpactImpulseA,
		ImpactImpulseB,
		ImpactLocalXA,
		ImpactLocalXB,
		bResetPassed,
		*ReportPath);

	if (FParse::Param(
		FCommandLine::Get(),
		TEXT("ExitAfterCHeadOnAcceptance")))
	{
		FPlatformMisc::RequestExit(false);
	}
}
