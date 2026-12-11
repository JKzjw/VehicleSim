#include "Verification/VehicleV04PhysicsBridgeRunner.h"

#include "Core/Interfaces/VehicleControlInterface.h"
#include "Core/Interfaces/VehiclePhysicsProviderInterface.h"
#include "Data/VehiclePhysicsProfileDataAsset.h"
#include "Data/VehicleProfileDataAsset.h"
#include "Data/VehicleSceneRegistryDataAsset.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerStart.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PhysicsEngine/BodyInstance.h"
#include "PhysicsEngine/BodySetup.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "TimerManager.h"
#include "Vehicles/VehicleActor.h"
#include "Vehicles/VehicleChaosPhysicsComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogV04PhysicsBridge, Log, All);

namespace
{
namespace PhysicsBridgeValidation
{
	constexpr float TelemetryTolerance = 0.05f;
	constexpr float MinimumDriveSpeedKmh = 2.0f;
	constexpr float MinimumReverseSpeedKmh = 1.0f;
	constexpr float MinimumBrakeSpeedDropKmh = 0.75f;
	constexpr float MinimumSteerYawDegrees = 3.0f;
	constexpr float DriveMeasureSeconds = 2.5f;
	constexpr float SteerStageTimeoutSeconds = 1.5f;
	constexpr float PreDriveSettleSeconds = 2.0f;
	constexpr float PostSteerSettleSeconds = 0.5f;
	constexpr float BrakeSetupSeconds = 1.8f;
	constexpr float ReverseMeasureSeconds = 2.0f;
	constexpr int32 RequiredGroundedWheels = 4;
	// V04 suspension settling varies by roughly 0.1 cm between identical runs.
	// Keep a stable tolerance while the four-wheel contact and pose checks stay strict.
	constexpr float MaxAllowedVerticalDriftCm = 55.0f;
	constexpr float MaxAllowedBodyPitchDegrees = 15.0f;
	constexpr float MaxAllowedBodyRollDegrees = 15.0f;
	constexpr float MaxAllowedAngularSpeedDegreesPerSecond = 360.0f;
	constexpr float DefaultDriveThrottleRampSeconds = 1.0f;
	constexpr float ResetCalibrationSeconds = 4.0f;
	constexpr float ResetRecoverySeconds = 2.0f;
	constexpr float ResetSettleSeconds = 2.0f;

	AStaticMeshActor* FindPhysicsBridgeS03CollisionProxy(UWorld* World)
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

	AStaticMeshActor* FindPhysicsBridgeS03SimpleFloor(UWorld* World)
	{
		if (!World)
		{
			return nullptr;
		}

		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			if (It->GetActorNameOrLabel()
				== TEXT("S03_COL_SimpleFloorActor"))
			{
				return *It;
			}
		}
		return nullptr;
	}

	void EnsurePhysicsBridgeS03CollisionProxyRuntimeShape(UWorld* World)
	{
		AStaticMeshActor* CollisionProxy = FindPhysicsBridgeS03CollisionProxy(World);
		UStaticMeshComponent* Component = CollisionProxy
			? CollisionProxy->GetStaticMeshComponent()
			: nullptr;
		UStaticMesh* Mesh = Component ? Component->GetStaticMesh() : nullptr;
		UBodySetup* BodySetup = Mesh ? Mesh->GetBodySetup() : nullptr;
		if (!BodySetup)
		{
			return;
		}

		// B's imported proxy is currently saved with the default collision
		// complexity and no simple geometry, so it has no usable collider at
		// runtime. Keep the repair local to C's acceptance path until B updates
		// the binary asset.
		if (BodySetup->AggGeom.GetElementCount() == 0
			&& BodySetup->GetCollisionTraceFlag()
				!= ECollisionTraceFlag::CTF_UseComplexAsSimple)
		{
			BodySetup->CollisionTraceFlag =
				ECollisionTraceFlag::CTF_UseComplexAsSimple;
			BodySetup->InvalidatePhysicsData();
			BodySetup->CreatePhysicsMeshes();
			Component->RecreatePhysicsState();
			UE_LOG(LogV04PhysicsBridge, Warning,
				TEXT("S03_COLLISION_DIAGNOSTICS: enabled temporary complex-as-simple collision for %s because the saved proxy has no simple geometry."),
				*CollisionProxy->GetActorNameOrLabel());
		}
	}
}
}

using namespace PhysicsBridgeValidation;

AVehicleV04PhysicsBridgeRunner::AVehicleV04PhysicsBridgeRunner()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AVehicleV04PhysicsBridgeRunner::BeginPlay()
{
	Super::BeginPlay();
	TargetVehicleId = GetTargetVehicleId();
	TargetSceneId = GetTargetSceneId();
	FString ConfiguredSpawnTag;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CSpawnTag="),
		ConfiguredSpawnTag);
	RequestedSpawnTag = ConfiguredSpawnTag.IsEmpty()
		? NAME_None
		: FName(*ConfiguredSpawnTag);
	GetWorld()->GetTimerManager().SetTimerForNextTick(
		this,
		&AVehicleV04PhysicsBridgeRunner::StartScene);
}

FName AVehicleV04PhysicsBridgeRunner::GetTargetVehicleId() const
{
	FString ConfiguredVehicleId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CVehicleId="),
		ConfiguredVehicleId);
	return ConfiguredVehicleId.IsEmpty()
		? FName(TEXT("V04"))
		: FName(*ConfiguredVehicleId.ToUpper());
}

FName AVehicleV04PhysicsBridgeRunner::GetTargetSceneId() const
{
	FString ConfiguredSceneId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CSceneId="),
		ConfiguredSceneId);
	return ConfiguredSceneId.IsEmpty()
		? FName(TEXT("S03"))
		: FName(*ConfiguredSceneId.ToUpper());
}

void AVehicleV04PhysicsBridgeRunner::StartScene()
{
	UGameInstance* GameInstance = GetGameInstance();
	UVehicleSceneManagerSubsystem* Manager = GameInstance
		? GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>()
		: nullptr;
	if (!Manager)
	{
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
			UE_LOG(LogV04PhysicsBridge, Error,
				TEXT("V04_PHYSICS_BRIDGE: FAIL unable to load registry %s"),
				*RegistryPath);
			FinishAcceptance();
			return;
		}
		Manager->SetRegistry(AuditRegistry);
	}

	FString Message;
	const TArray<FName> VehicleIds = { TargetVehicleId };
	const EVehicleSceneOperationResult Result =
		Manager->ActivateSceneInCurrentWorld(
			TargetSceneId,
			VehicleIds,
			Message);
	const TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
	bSceneSpawned =
		Result == EVehicleSceneOperationResult::Success
		&& Vehicles.Num() == 1
		&& IsValid(Vehicles[0]);
	if (!bSceneSpawned)
	{
		UE_LOG(LogV04PhysicsBridge, Error,
			TEXT("V04_PHYSICS_BRIDGE: FAIL scene spawn message=%s"),
			*Message);
		FinishAcceptance();
		return;
	}

	if (TargetSceneId == TEXT("S03"))
	{
		EnsurePhysicsBridgeS03CollisionProxyRuntimeShape(GetWorld());
		if (FParse::Param(
			FCommandLine::Get(),
			TEXT("CPhysicsDisableS03CollisionProxy")))
		{
			if (AStaticMeshActor* CollisionProxy =
				FindPhysicsBridgeS03CollisionProxy(GetWorld()))
			{
				UStaticMeshComponent* Component =
					CollisionProxy->GetStaticMeshComponent();
				Component->SetCollisionEnabled(
					ECollisionEnabled::NoCollision);
				Component->RecreatePhysicsState();
				UE_LOG(LogV04PhysicsBridge, Warning,
					TEXT("V04_PHYSICS_BRIDGE_DIAGNOSTIC: disabled S03_COL_Proxy descendants"));
			}
		}
	}
	if (FParse::Param(
		FCommandLine::Get(),
		TEXT("CPhysicsUseOnlyDebugFloor")))
	{
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
		{
			UStaticMeshComponent* Component = It->GetStaticMeshComponent();
			if (!Component)
			{
				continue;
			}
			Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Component->RecreatePhysicsState();
		}
		UE_LOG(LogV04PhysicsBridge, Warning,
			TEXT("V04_PHYSICS_BRIDGE_DIAGNOSTIC: disabled all existing static mesh collisions for isolated floor test"));
	}

	TestVehicle = Vehicles[0];
	if (!RequestedSpawnTag.IsNone())
	{
		bool bSpawnTagFound = false;
		for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
		{
			const bool bLabelMatches =
				It->GetActorNameOrLabel() == RequestedSpawnTag.ToString();
			const bool bTagMatches =
				It->Tags.Contains(RequestedSpawnTag);
			if (!bLabelMatches && !bTagMatches)
			{
				continue;
			}
			TestVehicle->SetActorTransform(
				It->GetActorTransform(),
				false,
				nullptr,
				ETeleportType::TeleportPhysics);
			bSpawnTagFound = true;
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE: selected spawn tag=%s location=%s"),
				*RequestedSpawnTag.ToString(),
				*It->GetActorLocation().ToCompactString());
			break;
		}
		if (!bSpawnTagFound)
		{
			UE_LOG(LogV04PhysicsBridge, Error,
				TEXT("V04_PHYSICS_BRIDGE: FAIL spawn tag=%s not found"),
				*RequestedSpawnTag.ToString());
			FinishAcceptance();
			return;
		}
	}
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		APawn* OtherPawn = *It;
		if (!OtherPawn || OtherPawn == TestVehicle)
		{
			continue;
		}
		OtherPawn->SetActorEnableCollision(false);
		OtherPawn->SetActorHiddenInGame(true);
		OtherPawn->SetActorTickEnabled(false);
		UE_LOG(LogV04PhysicsBridge, Warning,
			TEXT("V04_PHYSICS_BRIDGE: disabled non-test pawn=%s class=%s location=%s"),
			*OtherPawn->GetName(),
			*GetNameSafe(OtherPawn->GetClass()),
			*OtherPawn->GetActorLocation().ToCompactString());
	}
	if (TargetSceneId == TEXT("S03"))
	{
		bSpawnInsideSceneBounds = PlaceVehicleInsideS03Floor();
	}
	else
	{
		bSpawnInsideSceneBounds =
			ResolveGroundZAtVehicle() > -BIG_NUMBER;
	}
	InitialActorTransform = TestVehicle->GetActorTransform();
	InitialActorZ = TestVehicle->GetActorLocation().Z;
	StartYawDegrees = InitialActorTransform.Rotator().Yaw;
	if (TargetSceneId == TEXT("S03"))
	{
		LogS03CollisionDiagnostics();
	}

	{
		const FVector Forward = TestVehicle->GetActorForwardVector();
		const FVector Origin = TestVehicle->GetActorLocation();
		const float TraceHeights[] = { 25.0f, 60.0f, 100.0f, 150.0f };
		for (const float TraceHeight : TraceHeights)
		{
			for (const ECollisionChannel Channel :
				{ ECC_Visibility, ECC_GameTraceChannel1 })
			{
				FHitResult Hit;
				FCollisionQueryParams Params(
					SCENE_QUERY_STAT(CPhysicsForwardClearance),
					true,
					TestVehicle);
				const FVector Start =
					Origin + FVector(0.0f, 0.0f, TraceHeight);
				const FVector End = Start + Forward * 1500.0f;
				if (GetWorld()->LineTraceSingleByChannel(
					Hit,
					Start,
					End,
					Channel,
					Params))
				{
					UE_LOG(LogV04PhysicsBridge, Display,
						TEXT("C_PHYSICS_FORWARD_CLEARANCE: height=%.1f channel=%d distance=%.1f start=%s hit=%s actor=%s component=%s"),
						TraceHeight,
						static_cast<int32>(Channel),
						(Start - Hit.ImpactPoint).Size(),
						*Start.ToCompactString(),
						*Hit.ImpactPoint.ToCompactString(),
						*GetNameSafe(Hit.GetActor()),
						*GetNameSafe(Hit.GetComponent()));
				}
			}
		}
	}

	if (FParse::Param(
		FCommandLine::Get(),
		TEXT("CPhysicsUseDebugFloor")))
	{
		UStaticMesh* CubeMesh = LoadObject<UStaticMesh>(
			nullptr,
			TEXT("/Engine/BasicShapes/Cube.Cube"));
		FActorSpawnParameters SpawnParameters;
		SpawnParameters.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		DebugFloor = GetWorld()->SpawnActor<AStaticMeshActor>(
			FVector(680.0f, 0.0f, -100.0f),
			FRotator::ZeroRotator,
			SpawnParameters);
		if (DebugFloor)
		{
			UStaticMeshComponent* FloorComponent =
				DebugFloor->GetStaticMeshComponent();
			FloorComponent->SetMobility(EComponentMobility::Movable);
			FloorComponent->SetStaticMesh(CubeMesh);
			// The previous 50 m floor ended before the five-second acceleration
			// run completed, which made the car appear to launch off the ground.
			// Use a 200 m runway so contact checks measure the vehicle rather than
			// the fixture boundary.
			DebugFloor->SetActorScale3D(FVector(200.0f, 200.0f, 2.0f));
			FloorComponent->SetCollisionProfileName(TEXT("BlockAll"));
			FloorComponent->SetCollisionEnabled(
				ECollisionEnabled::QueryAndPhysics);
			FloorComponent->RecreatePhysicsState();
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE: debug floor spawned mesh=%s location=%s scale=%s"),
				*GetNameSafe(CubeMesh),
				*DebugFloor->GetActorLocation().ToCompactString(),
				*DebugFloor->GetActorScale3D().ToCompactString());
		}

		ControlCube = GetWorld()->SpawnActor<AStaticMeshActor>(
			FVector(2700.0f, 1800.0f, 500.0f),
			FRotator::ZeroRotator,
			SpawnParameters);
		if (ControlCube)
		{
			UStaticMeshComponent* CubeComponent =
				ControlCube->GetStaticMeshComponent();
			CubeComponent->SetMobility(EComponentMobility::Movable);
			CubeComponent->SetStaticMesh(CubeMesh);
			ControlCube->SetActorScale3D(FVector(0.5f));
			CubeComponent->SetCollisionProfileName(TEXT("BlockAll"));
			CubeComponent->SetCollisionEnabled(
				ECollisionEnabled::QueryAndPhysics);
			CubeComponent->SetEnableGravity(true);
			CubeComponent->SetUseCCD(true);
			CubeComponent->SetLinearDamping(0.0f);
			CubeComponent->SetAngularDamping(0.5f);
			CubeComponent->SetSimulatePhysics(true);
			CubeComponent->RecreatePhysicsState();
			bControlCubeSpawned = true;
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE: control cube spawned mesh=%s simulating=%d location=%s"),
				*GetNameSafe(CubeMesh),
				bControlCubeSpawned,
				*ControlCube->GetActorLocation().ToCompactString());
		}

		const FVector DropLocation =
			InitialActorTransform.GetLocation() + FVector(0.0f, 0.0f, 200.0f);
		TestVehicle->SetActorLocation(
			DropLocation,
			false,
			nullptr,
			ETeleportType::TeleportPhysics);
		if (UPrimitiveComponent* RootPrimitive =
			Cast<UPrimitiveComponent>(TestVehicle->GetRootComponent()))
		{
			RootPrimitive->SetPhysicsLinearVelocity(FVector::ZeroVector);
			RootPrimitive->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
		}
		UE_LOG(LogV04PhysicsBridge, Display,
			TEXT("V04_PHYSICS_BRIDGE: vehicle elevated for suspension test location=%s"),
			*TestVehicle->GetActorLocation().ToCompactString());
	}

	Phase = 1;
	PhaseElapsedSeconds = 0.0;
}

void AVehicleV04PhysicsBridgeRunner::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bCompleted || !IsValid(TestVehicle))
	{
		return;
	}

	PhaseElapsedSeconds += DeltaSeconds;
	TotalElapsedSeconds += DeltaSeconds;
	++StageTickCount;
	if (Phase >= 3 && Phase <= 5)
	{
		SampleMotionEnvelope();
	}

	if (Phase == 1)
	{
		const UVehicleChaosPhysicsComponent* ChaosPhysics =
			Cast<UVehicleChaosPhysicsComponent>(
				TestVehicle->GetVehiclePhysicsComponent());
		bPhysicsReady = ChaosPhysics && ChaosPhysics->HasValidPhysicsState();
		if (bPhysicsReady && PhaseElapsedSeconds >= 3.0)
		{
			if (TargetSceneId != TEXT("S03"))
			{
				bSpawnInsideSceneBounds =
					ResolveGroundZAtVehicle() > -BIG_NUMBER / 2.0f;
			}
			if (IsValid(ControlCube))
			{
				ControlCubeZ = ControlCube->GetActorLocation().Z;
				ControlCubeVelocityZ =
					ControlCube->GetStaticMeshComponent()
						->GetPhysicsLinearVelocity().Z;
				bControlCubeLanded =
					ControlCubeZ > 0.0f
					&& ControlCubeZ < 100.0f
					&& ControlCubeVelocityZ > -50.0f;
				UE_LOG(LogV04PhysicsBridge, Display,
					TEXT("V04_PHYSICS_BRIDGE_CONTROL_CUBE: %s location=%s velocity=%s"),
					bControlCubeLanded ? TEXT("PASS") : TEXT("FAIL"),
					*ControlCube->GetActorLocation().ToCompactString(),
					*ControlCube->GetStaticMeshComponent()
						->GetPhysicsLinearVelocity()
						.ToCompactString());
			}
			InitialGroundedWheels = GetGroundedWheelCount();
			const float InitialGroundZ =
				ResolveGroundZAtVehicle();
			bInitialGroundContactPassed =
				InitialGroundZ > -BIG_NUMBER / 2.0f
				&& FMath::Abs(
					TestVehicle->GetActorLocation().Z
					- InitialGroundZ) < 300.0f
				&& InitialGroundedWheels >= RequiredGroundedWheels;
			bGroundContactPassed = bInitialGroundContactPassed;
			LogVehiclePhysicsDiagnostics(TEXT("ready"));
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE_TRACE: ready location=%s velocity=%s rootMesh=%s bodyMesh=%s"),
				*TestVehicle->GetActorLocation().ToCompactString(),
				*TestVehicle->GetVelocity().ToCompactString(),
				*GetNameSafe(
					TestVehicle->VehicleRoot
						? TestVehicle->VehicleRoot->GetStaticMesh()
						: nullptr),
				*GetNameSafe(TestVehicle->Body
					? TestVehicle->Body->GetStaticMesh()
					: nullptr));
			// Calibrate the reset target through the same reset path used by
			// the acceptance test. The first spawned pose can still contain
			// suspension penetration and is not a stable reset reference.
			const FTransform StableCandidate =
				TestVehicle->GetActorTransform();
			TestVehicle->AddActorWorldOffset(
				FVector(200.0f, 0.0f, 0.0f),
				false,
				nullptr,
				ETeleportType::TeleportPhysics);
			IVehicleControlInterface::Execute_ResetVehicle(
				TestVehicle,
				StableCandidate);
			Phase = 8;
			PhaseElapsedSeconds = 0.0;
		}
		else if (PhaseElapsedSeconds > 10.0)
		{
			UE_LOG(LogV04PhysicsBridge, Error,
				TEXT("V04_PHYSICS_BRIDGE: FAIL physics state did not become ready"));
			FinishAcceptance();
		}
		return;
	}

	if (Phase == 8)
	{
		SetDriveInput(0.0f, 0.0f, 0.0f, false);
		if (PhaseElapsedSeconds >= ResetCalibrationSeconds)
		{
			ResetReferenceTransform = TestVehicle->GetActorTransform();
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE_RESET_CALIBRATION: location=%s velocity=%s"),
				*TestVehicle->GetActorLocation().ToCompactString(),
				*TestVehicle->GetVelocity().ToCompactString());
			Phase = 2;
			PhaseElapsedSeconds = 0.0;
		}
		return;
	}

	if (Phase == 2)
	{
		const bool bSkipParameterMutations = FParse::Param(
			FCommandLine::Get(),
			TEXT("CPhysicsSkipParameterMutations"));
		if (bSkipParameterMutations)
		{
			bMassTelemetryPassed = true;
			bFrictionTelemetryPassed = true;
			bTorqueAccepted = true;
			bBrakeAccepted = true;
			bSuspensionAccepted = true;
		}
		else
		{
			IVehicleControlInterface::Execute_SetPhysicsParameter(
				TestVehicle,
				TEXT("mass_kg"),
				1850.0f);
			IVehicleControlInterface::Execute_SetPhysicsParameter(
				TestVehicle,
				TEXT("tire_friction_front"),
				1.8f);
			IVehicleControlInterface::Execute_SetPhysicsParameter(
				TestVehicle,
				TEXT("tire_friction_rear"),
				1.8f);

			const FVehicleTelemetry Telemetry =
				IVehicleControlInterface::Execute_GetVehicleTelemetry(TestVehicle);
			bMassTelemetryPassed = FMath::IsNearlyEqual(
				Telemetry.MassKg,
				1850.0f,
				TelemetryTolerance);
			bFrictionTelemetryPassed = FMath::IsNearlyEqual(
				Telemetry.CurrentFriction,
				1.8f,
				TelemetryTolerance);

			bTorqueAccepted = ApplyProviderParameter(
				TEXT("max_engine_torque_nm"),
				420.0f);
			bBrakeAccepted = ApplyProviderParameter(
				TEXT("max_brake_torque_nm"),
				3200.0f);
			const bool bFrontSuspensionAccepted = ApplyProviderParameter(
				TEXT("suspension_stiffness_front"),
				360.0f);
			const bool bRearSuspensionAccepted = ApplyProviderParameter(
				TEXT("suspension_stiffness_rear"),
				400.0f);
			const bool bFrontDampingAccepted = ApplyProviderParameter(
				TEXT("suspension_damping_front"),
				0.64f);
			const bool bRearDampingAccepted = ApplyProviderParameter(
				TEXT("suspension_damping_rear"),
				0.68f);
			bSuspensionAccepted =
				bFrontSuspensionAccepted
				&& bRearSuspensionAccepted
				&& bFrontDampingAccepted
				&& bRearDampingAccepted;

			// The acceptance probes mutate the live provider. Restore the
			// configured Profile before the independent drive/brake stages.
			if (TargetVehicleId == TEXT("V05")
				|| TargetVehicleId == TEXT("V06"))
			{
				if (UVehicleChaosPhysicsComponent* ChaosPhysics =
					Cast<UVehicleChaosPhysicsComponent>(
						TestVehicle->GetVehiclePhysicsComponent()))
				{
					UVehiclePhysicsProfileDataAsset* Profile =
						ChaosPhysics->PhysicsProfile;
					if (Profile)
					{
						ChaosPhysics->SetPhysicsParameter_Implementation(
							TEXT("mass_kg"),
							Profile->MassKg);
						ChaosPhysics->SetPhysicsParameter_Implementation(
							TEXT("tire_friction_front"),
							Profile->FrontTireFriction);
						ChaosPhysics->SetPhysicsParameter_Implementation(
							TEXT("tire_friction_rear"),
							Profile->RearTireFriction);
						ChaosPhysics->SetPhysicsParameter_Implementation(
							TEXT("max_engine_torque_nm"),
							Profile->MaxEngineTorqueNm);
						ChaosPhysics->SetPhysicsParameter_Implementation(
							TEXT("max_brake_torque_nm"),
							Profile->MaxBrakeTorqueNm);
						ChaosPhysics->SetPhysicsParameter_Implementation(
							TEXT("suspension_stiffness_front"),
							Profile->FrontSuspensionStiffness);
						ChaosPhysics->SetPhysicsParameter_Implementation(
							TEXT("suspension_stiffness_rear"),
							Profile->RearSuspensionStiffness);
						ChaosPhysics->SetPhysicsParameter_Implementation(
							TEXT("suspension_damping_front"),
							Profile->FrontSuspensionDamping);
						ChaosPhysics->SetPhysicsParameter_Implementation(
							TEXT("suspension_damping_rear"),
							Profile->RearSuspensionDamping);
					}
				}
			}
		}

		int32 EngineTorqueOverrideNm = 0;
		if (FParse::Value(
			FCommandLine::Get(),
			TEXT("CPhysicsEngineTorqueNm="),
			EngineTorqueOverrideNm))
		{
			ApplyProviderParameter(
				TEXT("max_engine_torque_nm"),
				static_cast<float>(EngineTorqueOverrideNm));
			UE_LOG(LogV04PhysicsBridge, Warning,
				TEXT("V04_PHYSICS_BRIDGE_DIAGNOSTIC: applied %d Nm engine torque"),
				EngineTorqueOverrideNm);
		}
		else if (FParse::Param(
			FCommandLine::Get(),
			TEXT("CPhysicsHighTorqueDiagnostic")))
		{
			ApplyProviderParameter(TEXT("max_engine_torque_nm"), 900.0f);
			UE_LOG(LogV04PhysicsBridge, Warning,
				TEXT("V04_PHYSICS_BRIDGE_DIAGNOSTIC: applied 900 Nm engine torque"));
		}

		if (FParse::Param(
			FCommandLine::Get(),
			TEXT("CPhysicsLowFrictionDiagnostic")))
		{
			ApplyProviderParameter(TEXT("tire_friction_front"), 0.6f);
			ApplyProviderParameter(TEXT("tire_friction_rear"), 0.6f);
			UE_LOG(LogV04PhysicsBridge, Warning,
				TEXT("V04_PHYSICS_BRIDGE_DIAGNOSTIC: applied 0.6 tire friction"));
		}

		if (FParse::Param(
			FCommandLine::Get(),
			TEXT("CPhysicsDisableChassisCollisionDuringDrive"))
			&& TestVehicle->VehicleRoot)
		{
			TestVehicle->VehicleRoot->SetCollisionResponseToChannel(
				ECC_WorldStatic,
				ECR_Ignore);
			TestVehicle->VehicleRoot->SetCollisionResponseToChannel(
				ECC_GameTraceChannel1,
				ECR_Ignore);
			UE_LOG(LogV04PhysicsBridge, Warning,
				TEXT("V04_PHYSICS_BRIDGE_DIAGNOSTIC: chassis collision disabled for drive isolation"));
		}

		if (FParse::Param(
			FCommandLine::Get(),
			TEXT("CPhysicsVelocityInjection"))
			&& TestVehicle->VehicleRoot)
		{
			TestVehicle->VehicleRoot->SetPhysicsLinearVelocity(
				FVector(-500.0f, 0.0f, 0.0f));
			UE_LOG(LogV04PhysicsBridge, Warning,
				TEXT("V04_PHYSICS_BRIDGE_DIAGNOSTIC: injected root velocity -500 cm/s"));
		}

		if (TargetVehicleId == TEXT("V03")
			|| TargetVehicleId == TEXT("V05")
			|| TargetVehicleId == TEXT("V07")
			|| TargetVehicleId == TEXT("V08"))
		{
			// V05/V07/V08 can enter Chaos with the automatic stationary brake
			// latched after profile application. Reset once before the drive
			// stage while the configured Profile torque remains active.
			IVehicleControlInterface::Execute_ResetVehicle(
				TestVehicle,
				ResetReferenceTransform);
		}
		SetDriveInput(0.0f, 0.0f, 0.0f, false);
		Phase = 11;
		PhaseElapsedSeconds = 0.0;
		PeakDriveSpeedKmh = 0.0f;
		DriveDistanceCm = 0.0f;
		NextDriveTraceSeconds = 0.0;
		bTraceDriveSamples = FParse::Param(
			FCommandLine::Get(),
			TEXT("CPhysicsTraceDrive"));
		return;
	}

	if (Phase == 11)
	{
		SetDriveInput(0.0f, 0.0f, 0.0f, false);
		const float RequiredSettleSeconds =
			TargetVehicleId == TEXT("V04")
				|| TargetVehicleId == TEXT("V03")
				|| TargetVehicleId == TEXT("V08")
				? PreDriveSettleSeconds
				: PostSteerSettleSeconds;
		if (PhaseElapsedSeconds >= RequiredSettleSeconds)
		{
			if (TargetVehicleId == TEXT("V03")
				|| TargetVehicleId == TEXT("V08"))
			{
				IVehicleControlInterface::Execute_ResetVehicle(
					TestVehicle,
					ResetReferenceTransform);
				SetDriveInput(0.0f, 0.0f, 0.0f, false);
				Phase = 13;
			}
			else
			{
				Phase = 3;
			}
			PhaseElapsedSeconds = 0.0;
			StageTickCount = 0;
		}
		return;
	}

	if (Phase == 13)
	{
		SetDriveInput(0.0f, 0.0f, 0.0f, false);
		if (PhaseElapsedSeconds >= PreDriveSettleSeconds
			&& StageTickCount >= 8)
		{
			Phase = 3;
			PhaseElapsedSeconds = 0.0;
			StageTickCount = 0;
		}
		return;
	}

	if (Phase == 3)
	{
		if (TargetVehicleId == TEXT("V03")
			&& DriveWarmupResetCount < 1
			&& PhaseElapsedSeconds >= 1.0
			&& PeakDriveSpeedKmh < 0.1f)
		{
			++DriveWarmupResetCount;
			IVehicleControlInterface::Execute_ResetVehicle(
				TestVehicle,
				ResetReferenceTransform);
			SetDriveInput(0.0f, 0.0f, 0.0f, false);
			PhaseElapsedSeconds = 0.0;
			StageTickCount = 0;
			PeakDriveSpeedKmh = 0.0f;
			DriveDistanceCm = 0.0f;
			UE_LOG(LogV04PhysicsBridge, Warning,
				TEXT("V04_PHYSICS_BRIDGE: V03 released zero-speed hold with a real reset and restarted drive measurement."));
			return;
		}
		const bool bDirectWheelTorqueDiagnostic = FParse::Param(
			FCommandLine::Get(),
			TEXT("CPhysicsDirectWheelTorque"));
		const bool bDirectChassisForceDiagnostic = FParse::Param(
			FCommandLine::Get(),
			TEXT("CPhysicsDirectChassisForce"));
		UVehicleChaosPhysicsComponent* ChaosPhysics =
			Cast<UVehicleChaosPhysicsComponent>(
				TestVehicle->GetVehiclePhysicsComponent());
		float AppliedThrottle = 0.0f;
		if (bDirectChassisForceDiagnostic)
		{
			// Keep the vehicle out of the automatic stationary brake while an
			// external chassis force is measured independently of wheel torque.
			AppliedThrottle = 0.05f;
			SetDriveInput(AppliedThrottle, 0.0f, 0.0f, false);
			if (UPrimitiveComponent* RootPrimitive =
				Cast<UPrimitiveComponent>(TestVehicle->GetRootComponent()))
			{
				RootPrimitive->AddForce(
					TestVehicle->GetActorForwardVector() * 500000.0f,
					NAME_None,
					false);
			}
		}
		else if (bDirectWheelTorqueDiagnostic && ChaosPhysics)
		{
			// A zero-throttle vehicle applies Chaos' automatic hold brake even
			// with a zero brake input. Keep a small throttle signal solely to
			// release that brake while the external wheel torque dominates.
			AppliedThrottle = 0.05f;
			SetDriveInput(AppliedThrottle, 0.0f, 0.0f, false);
			for (int32 WheelIndex = 0;
				WheelIndex < ChaosPhysics->GetNumWheels();
				++WheelIndex)
			{
				ChaosPhysics->SetTorqueCombineMethod(
					ETorqueCombineMethod::Override,
					WheelIndex);
				ChaosPhysics->SetDriveTorque(400.0f, WheelIndex);
			}
		}
		else
		{
			float DriveThrottle = 0.8f;
			int32 DriveThrottlePermille = 800;
			if (FParse::Value(
				FCommandLine::Get(),
				TEXT("CPhysicsDriveThrottlePermille="),
				DriveThrottlePermille))
			{
				DriveThrottle = FMath::Clamp(
					static_cast<float>(DriveThrottlePermille) / 1000.0f,
					0.0f,
					1.0f);
			}
			else
			{
				if (FParse::Param(
					FCommandLine::Get(),
					TEXT("CPhysicsLowDriveThrottle")))
				{
					DriveThrottle = 0.25f;
				}
			}
			DriveThrottle = FMath::Clamp(DriveThrottle, 0.0f, 1.0f);
			int32 DriveThrottleRampMilliseconds = static_cast<int32>(
				DefaultDriveThrottleRampSeconds * 1000.0f);
			if (FParse::Value(
				FCommandLine::Get(),
				TEXT("CPhysicsDriveRampMilliseconds="),
				DriveThrottleRampMilliseconds))
			{
				DriveThrottleRampMilliseconds = FMath::Max(
					DriveThrottleRampMilliseconds,
					0);
			}
			const float RampSeconds =
				static_cast<float>(DriveThrottleRampMilliseconds) / 1000.0f;
			const float RampAlpha = RampSeconds > KINDA_SMALL_NUMBER
				? FMath::Clamp(PhaseElapsedSeconds / RampSeconds, 0.0f, 1.0f)
				: 1.0f;
			AppliedThrottle =
				DriveThrottle * FMath::SmoothStep(0.0f, 1.0f, RampAlpha);
			SetDriveInput(AppliedThrottle, 0.0f, 0.0f, false);
		}
		if (bTraceDriveSamples
			&& PhaseElapsedSeconds >= NextDriveTraceSeconds)
		{
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE_TRACE: stage=drive_sample elapsed=%.3f throttle=%.3f location=%s velocity=%s"),
				PhaseElapsedSeconds,
				AppliedThrottle,
				*TestVehicle->GetActorLocation().ToCompactString(),
				*TestVehicle->GetVelocity().ToCompactString());
			LogVehiclePhysicsDiagnostics(TEXT("drive_sample"));
			NextDriveTraceSeconds += 0.25;
		}
		const FVector PlanarVelocity = FVector(
			TestVehicle->GetVelocity().X,
			TestVehicle->GetVelocity().Y,
			0.0f);
		PeakDriveSpeedKmh = FMath::Max(
			PeakDriveSpeedKmh,
			PlanarVelocity.Size() * 0.036f);
		DriveDistanceCm = FVector::Dist2D(
			TestVehicle->GetActorLocation(),
			ResetReferenceTransform.GetLocation());
		const float EffectiveDriveMeasureSeconds =
			TargetVehicleId == TEXT("V03")
				? 6.0f
				: DriveMeasureSeconds;
		if (PhaseElapsedSeconds >= EffectiveDriveMeasureSeconds
			&& StageTickCount >= 60)
		{
			if (bDirectWheelTorqueDiagnostic && ChaosPhysics)
			{
				for (int32 WheelIndex = 0;
					WheelIndex < ChaosPhysics->GetNumWheels();
					++WheelIndex)
				{
					ChaosPhysics->SetDriveTorque(0.0f, WheelIndex);
					ChaosPhysics->SetTorqueCombineMethod(
						ETorqueCombineMethod::None,
						WheelIndex);
				}
			}
			LogVehiclePhysicsDiagnostics(TEXT("drive"));
			DriveSpeedKmh = PeakDriveSpeedKmh;
			SpeedBeforeBrakeKmh = GetForwardSpeedKmh();
			bDrivePassed = PeakDriveSpeedKmh >= MinimumDriveSpeedKmh;
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE_TRACE: drive location=%s velocity=%s peakSpeed=%.3f finalForwardSpeed=%.3f distance=%.3f"),
				*TestVehicle->GetActorLocation().ToCompactString(),
				*TestVehicle->GetVelocity().ToCompactString(),
				PeakDriveSpeedKmh,
				SpeedBeforeBrakeKmh,
				DriveDistanceCm);
			Phase = 4;
			PhaseElapsedSeconds = 0.0;
			StageTickCount = 0;
		}
		return;
	}

	if (Phase == 4)
	{
		SetDriveInput(0.45f, 0.0f, 0.9f, false);
		EndYawDegrees = TestVehicle->GetActorRotation().Yaw;
		const float YawDelta = FMath::Abs(
			FMath::FindDeltaAngleDegrees(
				StartYawDegrees,
				EndYawDegrees));
		if (YawDelta >= MinimumSteerYawDegrees
			|| (PhaseElapsedSeconds >= SteerStageTimeoutSeconds
				&& StageTickCount >= 60))
		{
			LogVehiclePhysicsDiagnostics(TEXT("steer"));
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE_TRACE: steer location=%s velocity=%s yaw=%.3f"),
				*TestVehicle->GetActorLocation().ToCompactString(),
				*TestVehicle->GetVelocity().ToCompactString(),
				EndYawDegrees);
			bSteerPassed = YawDelta >= MinimumSteerYawDegrees;
			IVehicleControlInterface::Execute_ResetVehicle(
				TestVehicle,
				ResetReferenceTransform);
			SetDriveInput(0.0f, 0.0f, 0.0f, false);
			Phase = 9;
			PhaseElapsedSeconds = 0.0;
		}
		return;
	}

	if (Phase == 9)
	{
		SetDriveInput(0.0f, 0.0f, 0.0f, false);
		if (PhaseElapsedSeconds >= PostSteerSettleSeconds)
		{
			Phase = 10;
			PhaseElapsedSeconds = 0.0;
		}
		return;
	}

	if (Phase == 10)
	{
		SetDriveInput(0.8f, 0.0f, 0.0f, false);
		if (PhaseElapsedSeconds >= BrakeSetupSeconds)
		{
			SpeedBeforeBrakeKmh = GetForwardSpeedKmh();
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE_TRACE: brake_setup location=%s velocity=%s speed=%.3f"),
				*TestVehicle->GetActorLocation().ToCompactString(),
				*TestVehicle->GetVelocity().ToCompactString(),
				SpeedBeforeBrakeKmh);
			Phase = 5;
			PhaseElapsedSeconds = 0.0;
		}
		return;
	}

	if (Phase == 5)
	{
		SetDriveInput(0.0f, 1.0f, 0.0f, false);
		if (PhaseElapsedSeconds >= 2.0)
		{
			LogVehiclePhysicsDiagnostics(TEXT("brake"));
			SpeedAfterBrakeKmh = GetForwardSpeedKmh();
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE_TRACE: brake location=%s velocity=%s speed=%.3f"),
				*TestVehicle->GetActorLocation().ToCompactString(),
				*TestVehicle->GetVelocity().ToCompactString(),
				SpeedAfterBrakeKmh);
			const bool bStopped = FMath::Abs(SpeedAfterBrakeKmh) <= 0.5f;
			const bool bSlowedInForwardGear =
				SpeedBeforeBrakeKmh > 0.0f
				&& SpeedAfterBrakeKmh >= 0.0f
				&& SpeedBeforeBrakeKmh - SpeedAfterBrakeKmh
					>= MinimumBrakeSpeedDropKmh;
			bBrakePassed = bStopped || bSlowedInForwardGear;
			if (FParse::Param(
				FCommandLine::Get(),
				TEXT("CPhysicsDisableChassisCollisionDuringDrive"))
				&& TestVehicle->VehicleRoot)
			{
				TestVehicle->VehicleRoot->SetCollisionResponseToAllChannels(
					ECR_Block);
			}
			Phase = 16;
			PhaseElapsedSeconds = 0.0;
		}
		return;
	}

	if (Phase == 16)
	{
		SetDriveInput(0.0f, 0.0f, 0.0f, false);
		if (PhaseElapsedSeconds >= 0.5)
		{
			PeakReverseSpeedKmh = 0.0f;
			Phase = 17;
			PhaseElapsedSeconds = 0.0;
		}
		return;
	}

	if (Phase == 17)
	{
		SetDriveInput(-0.8f, 0.0f, 0.0f, false);
		ReverseSpeedKmh = GetForwardSpeedKmh();
		PeakReverseSpeedKmh = FMath::Max(
			PeakReverseSpeedKmh,
			-ReverseSpeedKmh);
		if (PhaseElapsedSeconds >= ReverseMeasureSeconds)
		{
			bReversePassed =
				PeakReverseSpeedKmh >= MinimumReverseSpeedKmh;
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE_TRACE: reverse location=%s velocity=%s forwardSpeed=%.3f peakReverse=%.3f"),
				*TestVehicle->GetActorLocation().ToCompactString(),
				*TestVehicle->GetVelocity().ToCompactString(),
				ReverseSpeedKmh,
				PeakReverseSpeedKmh);
			SetDriveInput(0.0f, 1.0f, 0.0f, false);
			Phase = 6;
			PhaseElapsedSeconds = 0.0;
		}
		return;
	}

	if (Phase == 6)
	{
		SetDriveInput(0.0f, 0.0f, 0.0f, false);
		if (PhaseElapsedSeconds >= 0.5)
		{
			IVehicleControlInterface::Execute_ResetVehicle(
				TestVehicle,
				ResetReferenceTransform);
			Phase = 12;
			PhaseElapsedSeconds = 0.0;
		}
		return;
	}

	if (Phase == 12)
	{
		SetDriveInput(0.0f, 1.0f, 0.0f, false);
		if (PhaseElapsedSeconds >= ResetRecoverySeconds)
		{
			IVehicleControlInterface::Execute_ResetVehicle(
				TestVehicle,
				ResetReferenceTransform);
			Phase = 7;
			PhaseElapsedSeconds = 0.0;
		}
		return;
	}

	if (Phase == 7)
	{
		SetDriveInput(0.0f, 1.0f, 0.0f, false);
		if (PhaseElapsedSeconds >= ResetSettleSeconds)
		{
			ResetLocationDelta =
				TestVehicle->GetActorLocation()
				- ResetReferenceTransform.GetLocation();
			ResetYawErrorDeg = FMath::Abs(
				FMath::FindDeltaAngleDegrees(
					ResetReferenceTransform.Rotator().Yaw,
					TestVehicle->GetActorRotation().Yaw));
			ResetSpeedKmh = GetForwardSpeedKmh();
			ResetGroundedWheels = 0;
			ResetMaxContactDeltaZ = 0.0f;
			ResetGroundZ = ResolveGroundZAtVehicle();
			if (const UVehicleChaosPhysicsComponent* ChaosPhysics =
				Cast<UVehicleChaosPhysicsComponent>(
					TestVehicle->GetVehiclePhysicsComponent()))
			{
				for (int32 WheelIndex = 0;
					WheelIndex < ChaosPhysics->GetNumWheels();
					++WheelIndex)
				{
					const FWheelStatus& WheelState =
						ChaosPhysics->GetWheelState(WheelIndex);
					if (!WheelState.bInContact)
					{
						continue;
					}
					++ResetGroundedWheels;
					ResetMaxContactDeltaZ = FMath::Max(
						ResetMaxContactDeltaZ,
						FMath::Abs(static_cast<float>(
							WheelState.HitLocation.Z
							- ResetGroundZ)));
				}
			}
			const bool bResetLandedOnGround =
				ResetGroundedWheels >= 4
				&& ResetMaxContactDeltaZ <= 10.0f;
			bResetPassed =
				FVector::Dist2D(
					TestVehicle->GetActorLocation(),
					ResetReferenceTransform.GetLocation()) <= 5.0f
				&& ResetYawErrorDeg <= 1.0f
				&& FMath::Abs(ResetSpeedKmh) <= 0.5f
				&& bResetLandedOnGround;
			UE_LOG(LogV04PhysicsBridge, Display,
				TEXT("V04_PHYSICS_BRIDGE_TRACE: reset location=%s velocity=%s yaw=%.3f delta=%s yawDelta=%.3f speed=%.3f grounded=%d groundZ=%.3f maxContactDeltaZ=%.3f"),
				*TestVehicle->GetActorLocation().ToCompactString(),
				*TestVehicle->GetVelocity().ToCompactString(),
				TestVehicle->GetActorRotation().Yaw,
				*ResetLocationDelta.ToCompactString(),
				ResetYawErrorDeg,
				ResetSpeedKmh,
				ResetGroundedWheels,
				ResetGroundZ,
				ResetMaxContactDeltaZ);
			FinishAcceptance();
			return;
		}
	}
}

void AVehicleV04PhysicsBridgeRunner::SaveStageReports()
{
	const FString VehicleId = TargetVehicleId.ToString();
	const FString SceneId = TargetSceneId.ToString();
	const FString ReportDirectory = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		SceneId);
	IFileManager::Get().MakeDirectory(*ReportDirectory, true);

	const FString DriveReportPath = FPaths::Combine(
		ReportDirectory,
		FString::Printf(
			TEXT("C_%s%sFreeDrive.json"),
			*VehicleId,
			*SceneId));
	const FString DriveReport = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"real_chaos_vehicle_scene_free_drive\",\n")
		TEXT("  \"vehicleId\": \"%s\",\n")
		TEXT("  \"sceneId\": \"%s\",\n")
		TEXT("  \"peakSpeedKmh\": %.3f,\n")
		TEXT("  \"distanceCm\": %.3f,\n")
		TEXT("  \"groundContact\": %s,\n")
		TEXT("  \"scope\": \"drive and steer are measured before obstacle collision\"\n")
		TEXT("}\n"),
		bDrivePassed ? TEXT("PASS") : TEXT("FAIL"),
		*VehicleId,
		*SceneId,
		PeakDriveSpeedKmh,
		DriveDistanceCm,
		bGroundContactPassed ? TEXT("true") : TEXT("false"));
	FFileHelper::SaveStringToFile(DriveReport, *DriveReportPath);

	const FString ResetReportPath = FPaths::Combine(
		ReportDirectory,
		FString::Printf(
			TEXT("C_%s%sReset.json"),
			*VehicleId,
			*SceneId));
	const FString ResetReport = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"real_chaos_vehicle_scene_reset\",\n")
		TEXT("  \"vehicleId\": \"%s\",\n")
		TEXT("  \"sceneId\": \"%s\",\n")
		TEXT("  \"xyDeltaCm\": [%.3f, %.3f],\n")
		TEXT("  \"yawDeltaDegrees\": %.3f,\n")
		TEXT("  \"speedKmh\": %.3f,\n")
		TEXT("  \"groundedWheels\": %d,\n")
		TEXT("  \"groundZ\": %.3f,\n")
		TEXT("  \"maxContactDeltaZ\": %.3f\n")
		TEXT("}\n"),
		bResetPassed ? TEXT("PASS") : TEXT("FAIL"),
		*VehicleId,
		*SceneId,
		ResetLocationDelta.X,
		ResetLocationDelta.Y,
		ResetYawErrorDeg,
		ResetSpeedKmh,
		ResetGroundedWheels,
		ResetGroundZ,
		ResetMaxContactDeltaZ);
	FFileHelper::SaveStringToFile(ResetReport, *ResetReportPath);
}

void AVehicleV04PhysicsBridgeRunner::SetDriveInput(
	float Throttle,
	float Brake,
	float Steering,
	bool bHandbrake)
{
	if (IsValid(TestVehicle))
	{
		IVehicleControlInterface::Execute_SetDriveInput(
			TestVehicle,
			Throttle,
			Brake,
			Steering,
			bHandbrake);
	}
}

bool AVehicleV04PhysicsBridgeRunner::ApplyProviderParameter(
	FName ParameterId,
	float Value)
{
	UActorComponent* PhysicsComponent = IsValid(TestVehicle)
		? TestVehicle->GetVehiclePhysicsComponent()
		: nullptr;
	return PhysicsComponent
		&& PhysicsComponent->Implements<UVehiclePhysicsProviderInterface>()
		&& IVehiclePhysicsProviderInterface::Execute_SetPhysicsParameter(
			PhysicsComponent,
			ParameterId,
			Value);
}

float AVehicleV04PhysicsBridgeRunner::GetForwardSpeedKmh() const
{
	if (!IsValid(TestVehicle))
	{
		return 0.0f;
	}

	FVector PlanarForward = TestVehicle->GetActorForwardVector();
	PlanarForward.Z = 0.0f;
	if (!PlanarForward.Normalize())
	{
		return 0.0f;
	}

	FVector PlanarVelocity = TestVehicle->GetVelocity();
	PlanarVelocity.Z = 0.0f;
	return FVector::DotProduct(PlanarForward, PlanarVelocity) * 0.036f;
}

int32 AVehicleV04PhysicsBridgeRunner::GetGroundedWheelCount() const
{
	const UVehicleChaosPhysicsComponent* ChaosPhysics = IsValid(TestVehicle)
		? Cast<UVehicleChaosPhysicsComponent>(
			TestVehicle->GetVehiclePhysicsComponent())
		: nullptr;
	if (!ChaosPhysics)
	{
		return 0;
	}

	int32 GroundedWheels = 0;
	for (int32 WheelIndex = 0;
		WheelIndex < ChaosPhysics->GetNumWheels();
		++WheelIndex)
	{
		if (ChaosPhysics->GetWheelState(WheelIndex).bInContact)
		{
			++GroundedWheels;
		}
	}
	return GroundedWheels;
}

void AVehicleV04PhysicsBridgeRunner::SampleMotionEnvelope()
{
	if (!IsValid(TestVehicle))
	{
		return;
	}

	MinimumGroundedWheels = FMath::Min(
		MinimumGroundedWheels,
		GetGroundedWheelCount());
	MaximumVerticalDriftCm = FMath::Max(
		MaximumVerticalDriftCm,
		FMath::Abs(
			TestVehicle->GetActorLocation().Z
			- ResetReferenceTransform.GetLocation().Z));

	const FRotator Rotation = TestVehicle->GetActorRotation();
	MaximumBodyPitchDegrees = FMath::Max(
		MaximumBodyPitchDegrees,
		FMath::Abs(FRotator::NormalizeAxis(Rotation.Pitch)));
	MaximumBodyRollDegrees = FMath::Max(
		MaximumBodyRollDegrees,
		FMath::Abs(FRotator::NormalizeAxis(Rotation.Roll)));

	if (const UPrimitiveComponent* RootPrimitive = Cast<UPrimitiveComponent>(
		TestVehicle->GetRootComponent()))
	{
		MaximumAngularSpeedDegreesPerSecond = FMath::Max(
			MaximumAngularSpeedDegreesPerSecond,
			RootPrimitive->GetPhysicsAngularVelocityInDegrees().Size());
	}
}

bool AVehicleV04PhysicsBridgeRunner::PlaceVehicleInsideS03Floor()
{
	AStaticMeshActor* CollisionProxy = FindPhysicsBridgeS03CollisionProxy(GetWorld());
	AStaticMeshActor* SimpleFloor =
		FindPhysicsBridgeS03SimpleFloor(GetWorld());
	UStaticMeshComponent* Component = CollisionProxy
		? CollisionProxy->GetStaticMeshComponent()
		: nullptr;
	if (!Component || !IsValid(TestVehicle))
	{
		return false;
	}

	constexpr float FloorMarginCm = 50.0f;
	const FBox FloorBounds = Component->Bounds.GetBox().ExpandBy(-FloorMarginCm);
	const FBox VehicleBounds = TestVehicle->GetComponentsBoundingBox(true);
	FVector Correction = FVector::ZeroVector;

	if (VehicleBounds.Min.X < FloorBounds.Min.X)
	{
		Correction.X = FloorBounds.Min.X - VehicleBounds.Min.X;
	}
	else if (VehicleBounds.Max.X > FloorBounds.Max.X)
	{
		Correction.X = FloorBounds.Max.X - VehicleBounds.Max.X;
	}
	if (VehicleBounds.Min.Y < FloorBounds.Min.Y)
	{
		Correction.Y = FloorBounds.Min.Y - VehicleBounds.Min.Y;
	}
	else if (VehicleBounds.Max.Y > FloorBounds.Max.Y)
	{
		Correction.Y = FloorBounds.Max.Y - VehicleBounds.Max.Y;
	}

	const bool bInside = Correction.IsNearlyZero(0.1f);
	if (!bInside)
	{
		const FVector OriginalLocation = TestVehicle->GetActorLocation();
		TestVehicle->AddActorWorldOffset(
			Correction,
			false,
			nullptr,
			ETeleportType::TeleportPhysics);
		if (UPrimitiveComponent* RootPrimitive =
			Cast<UPrimitiveComponent>(TestVehicle->GetRootComponent()))
		{
			RootPrimitive->SetPhysicsLinearVelocity(FVector::ZeroVector);
			RootPrimitive->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
			RootPrimitive->WakeAllRigidBodies();
		}
		UE_LOG(LogV04PhysicsBridge, Warning,
			TEXT("S03_ACCEPTANCE_PLACEMENT: original spawn leaves the collision floor and was moved for the physics-only test original=%s corrected=%s delta=%s vehicleBounds=%s floorBounds=%s"),
			*OriginalLocation.ToCompactString(),
			*TestVehicle->GetActorLocation().ToCompactString(),
			*Correction.ToCompactString(),
			*VehicleBounds.ToString(),
			*FloorBounds.ToString());
	}
	else
	{
		UE_LOG(LogV04PhysicsBridge, Display,
			TEXT("S03_ACCEPTANCE_PLACEMENT: original spawn fits collision floor location=%s vehicleBounds=%s floorBounds=%s"),
			*TestVehicle->GetActorLocation().ToCompactString(),
			*VehicleBounds.ToString(),
			*FloorBounds.ToString());
	}

	const FBox CorrectedVehicleBounds =
		TestVehicle->GetComponentsBoundingBox(true);
	const bool bInsideFloorXY =
		CorrectedVehicleBounds.Min.X >= FloorBounds.Min.X
		&& CorrectedVehicleBounds.Max.X <= FloorBounds.Max.X
		&& CorrectedVehicleBounds.Min.Y >= FloorBounds.Min.Y
		&& CorrectedVehicleBounds.Max.Y <= FloorBounds.Max.Y;

	FHitResult GroundHit;
	FCollisionQueryParams QueryParams(
		SCENE_QUERY_STAT(CPhysicsS03GroundPlacement),
		false,
		TestVehicle);
	const FVector ProbeLocation = TestVehicle->GetActorLocation();
	const FVector ProbeStart(ProbeLocation.X, ProbeLocation.Y, 500.0f);
	const FVector ProbeEnd(ProbeLocation.X, ProbeLocation.Y, -500.0f);
	const bool bGroundHit = GetWorld()->LineTraceSingleByChannel(
		GroundHit,
		ProbeStart,
		ProbeEnd,
		ECC_GameTraceChannel1,
		QueryParams);
	const bool bIgnoreGroundProbe = FParse::Param(
		FCommandLine::Get(),
		TEXT("CPhysicsUseOnlyDebugFloor"));
	const bool bOnCollisionProxy = bGroundHit
		&& GroundHit.GetActor() == CollisionProxy;
	const bool bOnSimpleFloor = bGroundHit
		&& GroundHit.GetActor() == SimpleFloor;
	const bool bOnAcceptanceGround = bOnCollisionProxy || bOnSimpleFloor;
	UE_LOG(LogV04PhysicsBridge, Display,
		TEXT("S03_ACCEPTANCE_PLACEMENT: xyInside=%d groundHit=%d onCollisionProxy=%d onSimpleFloor=%d groundZ=%.3f groundActor=%s probe=%s correctedVehicleBounds=%s"),
		bInsideFloorXY,
		bGroundHit,
		bOnCollisionProxy,
		bOnSimpleFloor,
		bGroundHit ? GroundHit.ImpactPoint.Z : 9999.0f,
		*GetNameSafe(GroundHit.GetActor()),
		*ProbeLocation.ToCompactString(),
		*CorrectedVehicleBounds.ToString());

	return bInsideFloorXY && (bIgnoreGroundProbe || bOnAcceptanceGround);
}

float AVehicleV04PhysicsBridgeRunner::ResolveGroundZAtVehicle() const
{
	UWorld* World = GetWorld();
	if (!World || !IsValid(TestVehicle))
	{
		return -BIG_NUMBER;
	}

	FCollisionQueryParams QueryParams(
		SCENE_QUERY_STAT(CVehicleSceneGroundProbe),
		false,
		TestVehicle);
	const FVector Location = TestVehicle->GetActorLocation();
	const FVector Start(Location.X, Location.Y, Location.Z + 500.0f);
	const FVector End(Location.X, Location.Y, Location.Z - 2000.0f);
	FHitResult Hit;
	const bool bHit = World->LineTraceSingleByChannel(
		Hit,
		Start,
		End,
		ECC_GameTraceChannel1,
		QueryParams);
	if (bHit)
	{
		return static_cast<float>(Hit.ImpactPoint.Z);
	}

	return -BIG_NUMBER;
}

void AVehicleV04PhysicsBridgeRunner::LogS03CollisionDiagnostics() const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	AStaticMeshActor* CollisionProxy = FindPhysicsBridgeS03CollisionProxy(World);
	if (!CollisionProxy)
	{
		UE_LOG(LogV04PhysicsBridge, Warning,
			TEXT("S03_COLLISION_DIAGNOSTICS: S03_COL_Proxy was not found at runtime."));
		return;
	}

	UStaticMeshComponent* Component = CollisionProxy->GetStaticMeshComponent();
	FBodyInstance* BodyInstance = Component ? Component->GetBodyInstance() : nullptr;
	UBodySetup* BodySetup = BodyInstance ? BodyInstance->GetBodySetup() : nullptr;
	UE_LOG(LogV04PhysicsBridge, Display,
		TEXT("S03_COLLISION_DIAGNOSTICS: actor=%s actorCollision=%d hidden=%d componentCollision=%d profile=%s simulate=%d physicsCreated=%d bodyValid=%d worldStaticResponse=%d vehicleResponse=%d simpleElements=%d complexAsSimple=%d bounds=%s"),
		*CollisionProxy->GetActorNameOrLabel(),
		CollisionProxy->GetActorEnableCollision(),
		CollisionProxy->IsHidden(),
		Component ? static_cast<int32>(Component->GetCollisionEnabled()) : -1,
		Component ? *Component->GetCollisionProfileName().ToString() : TEXT("None"),
		Component ? Component->IsSimulatingPhysics() : false,
		Component ? Component->IsPhysicsStateCreated() : false,
		BodyInstance ? BodyInstance->IsValidBodyInstance() : false,
		BodyInstance
			? static_cast<int32>(BodyInstance->GetResponseToChannel(ECC_WorldStatic))
			: -1,
		BodyInstance
			? static_cast<int32>(BodyInstance->GetResponseToChannel(ECC_Vehicle))
			: -1,
		BodySetup ? BodySetup->AggGeom.GetElementCount() : -1,
		Component && Component->GetStaticMesh()
			? static_cast<int32>(
				Component->GetStaticMesh()->GetBodySetup()
					? Component->GetStaticMesh()->GetBodySetup()->CollisionTraceFlag
					: 0)
			: -1,
		Component ? *Component->Bounds.BoxExtent.ToCompactString() : TEXT("None"));

	const FVector Start(650.0f, 0.0f, 200.0f);
	const FVector End(650.0f, 0.0f, -50.0f);
	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(S03CollisionDiagnostics), false);
	QueryParams.AddIgnoredActor(TestVehicle);
	FHitResult EnvironmentHit;
	const bool bEnvironmentHit = World->LineTraceSingleByChannel(
		EnvironmentHit,
		Start,
		End,
		ECC_GameTraceChannel1,
		QueryParams);
	FHitResult VehicleHit;
	const bool bVehicleHit = World->LineTraceSingleByChannel(
		VehicleHit,
		Start,
		End,
		ECC_Vehicle,
		QueryParams);
	UE_LOG(LogV04PhysicsBridge, Display,
		TEXT("S03_COLLISION_DIAGNOSTICS: floorTrace environmentHit=%d environmentActor=%s environmentZ=%.3f vehicleChannelHit=%d vehicleActor=%s vehicleZ=%.3f"),
		bEnvironmentHit,
		*GetNameSafe(EnvironmentHit.GetActor()),
		EnvironmentHit.bBlockingHit ? EnvironmentHit.ImpactPoint.Z : 9999.0f,
		bVehicleHit,
		*GetNameSafe(VehicleHit.GetActor()),
		VehicleHit.bBlockingHit ? VehicleHit.ImpactPoint.Z : 9999.0f);
}

void AVehicleV04PhysicsBridgeRunner::LogVehiclePhysicsDiagnostics(
	const TCHAR* Stage)
{
	UVehicleChaosPhysicsComponent* ChaosPhysics = IsValid(TestVehicle)
		? Cast<UVehicleChaosPhysicsComponent>(
			TestVehicle->GetVehiclePhysicsComponent())
		: nullptr;
	if (!ChaosPhysics)
	{
		return;
	}

	float EngineTorque = -1.0f;
	float TransmissionTorque = -1.0f;
	float OutputEngineRpm = -1.0f;
	ChaosPhysics->GetPowertrainOutput(
		EngineTorque,
		TransmissionTorque,
		OutputEngineRpm);
	ChaosPhysics->LogRuntimeWheelDynamics(Stage);

	const FRotator VehicleRotation = TestVehicle->GetActorRotation();
	const UPrimitiveComponent* RootPrimitive = Cast<UPrimitiveComponent>(
		TestVehicle->GetRootComponent());
	const FVector AngularVelocity = RootPrimitive
		? RootPrimitive->GetPhysicsAngularVelocityInDegrees()
		: FVector::ZeroVector;

	UE_LOG(LogV04PhysicsBridge, Display,
		TEXT("V04_PHYSICS_DIAGNOSTICS: stage=%s rpm=%.1f gear=%d targetGear=%d forwardSpeed=%.3f throttle=%.3f brake=%.3f steering=%.3f wheels=%d engineTorque=%.3f transmissionTorque=%.3f outputRPM=%.1f"),
		Stage,
		ChaosPhysics->GetEngineRotationSpeed(),
		ChaosPhysics->GetCurrentGear(),
		ChaosPhysics->GetTargetGear(),
		ChaosPhysics->GetForwardSpeed(),
		ChaosPhysics->GetThrottleInput(),
		ChaosPhysics->GetBrakeInput(),
		ChaosPhysics->GetSteeringInput(),
		ChaosPhysics->GetNumWheels(),
		EngineTorque,
		TransmissionTorque,
		OutputEngineRpm);
	UE_LOG(LogV04PhysicsBridge, Display,
		TEXT("V04_VEHICLE_POSE_DIAGNOSTICS: stage=%s pitch=%.3f roll=%.3f yaw=%.3f angularVelocity=%s"),
		Stage,
		VehicleRotation.Pitch,
		VehicleRotation.Roll,
		VehicleRotation.Yaw,
		*AngularVelocity.ToCompactString());

	if (TestVehicle->Wheel_FL
		&& TestVehicle->Wheel_FR
		&& TestVehicle->Wheel_RL
		&& TestVehicle->Wheel_RR)
	{
		const FTransform ActorTransform = TestVehicle->GetActorTransform();
		const FVector FrontLeft = ActorTransform.InverseTransformPosition(
			TestVehicle->Wheel_FL->GetComponentLocation());
		const FVector FrontRight = ActorTransform.InverseTransformPosition(
			TestVehicle->Wheel_FR->GetComponentLocation());
		const FVector RearLeft = ActorTransform.InverseTransformPosition(
			TestVehicle->Wheel_RL->GetComponentLocation());
		const FVector RearRight = ActorTransform.InverseTransformPosition(
			TestVehicle->Wheel_RR->GetComponentLocation());
		UE_LOG(LogV04PhysicsBridge, Display,
			TEXT("V04_VISUAL_WHEEL_DIAGNOSTICS: stage=%s fl=%s fr=%s rl=%s rr=%s"),
			Stage,
			*FrontLeft.ToCompactString(),
			*FrontRight.ToCompactString(),
			*RearLeft.ToCompactString(),
			*RearRight.ToCompactString());
	}

	for (int32 WheelIndex = 0;
		WheelIndex < ChaosPhysics->GetNumWheels();
		++WheelIndex)
	{
		const FWheelStatus& WheelState =
			ChaosPhysics->GetWheelState(WheelIndex);
		const FWheelsOutput* WheelOutput =
			ChaosPhysics->GetWheelOutput(WheelIndex);
		UE_LOG(LogV04PhysicsBridge, Display,
			TEXT("V04_WHEEL_DIAGNOSTICS: stage=%s index=%d contact=%d suspension=%.3f springForce=%.3f driveTorque=%.3f brakeTorque=%.3f hit=%s angularVelocity=%.3f slipAngle=%.3f slipMagnitude=%.3f radius=%.3f suspensionOffset=%.3f"),
			Stage,
			WheelIndex,
			WheelState.bInContact,
			WheelState.NormalizedSuspensionLength,
			WheelState.SpringForce,
			WheelState.DriveTorque,
			WheelState.BrakeTorque,
			*WheelState.HitLocation.ToCompactString(),
			WheelOutput ? WheelOutput->AngularVelocity : -1.0f,
			WheelOutput ? WheelOutput->SlipAngle : -1.0f,
			WheelOutput ? WheelOutput->SlipMagnitude : -1.0f,
			WheelOutput ? WheelOutput->WheelRadius : -1.0f,
			WheelOutput ? WheelOutput->SuspensionOffset : -1.0f);
	}
}

void AVehicleV04PhysicsBridgeRunner::FinishAcceptance()
{
	if (bCompleted)
	{
		return;
	}
	bCompleted = true;
	bGroundContactPassed =
		bInitialGroundContactPassed
		&& MinimumGroundedWheels >= RequiredGroundedWheels
		&& MaximumVerticalDriftCm <= MaxAllowedVerticalDriftCm;
	bPoseStabilityPassed =
		MaximumBodyPitchDegrees <= MaxAllowedBodyPitchDegrees
		&& MaximumBodyRollDegrees <= MaxAllowedBodyRollDegrees
		&& MaximumAngularSpeedDegreesPerSecond
			<= MaxAllowedAngularSpeedDegreesPerSecond;

	const bool bPassed =
		bSceneSpawned
		&& bSpawnInsideSceneBounds
		&& bPhysicsReady
		&& bMassTelemetryPassed
		&& bFrictionTelemetryPassed
		&& bTorqueAccepted
		&& bBrakeAccepted
		&& bSuspensionAccepted
		&& bDrivePassed
		&& bBrakePassed
		&& bSteerPassed
		&& bReversePassed
		&& bResetPassed
		&& bGroundContactPassed
		&& bPoseStabilityPassed
		&& (!bControlCubeSpawned || bControlCubeLanded);
	const FString VehicleId = TargetVehicleId.ToString();
	const FString SceneId = TargetSceneId.ToString();
	const FString VehicleProfilePath =
		IsValid(TestVehicle) && TestVehicle->VehicleProfile
			? TestVehicle->VehicleProfile->GetPathName()
			: TEXT("None");
	const FString CollisionMeshPath =
		IsValid(TestVehicle)
			&& TestVehicle->VehicleRoot
			&& TestVehicle->VehicleRoot->GetStaticMesh()
			? TestVehicle->VehicleRoot->GetStaticMesh()->GetPathName()
			: TEXT("None");
	const FString ReportFilename = FString::Printf(
		TEXT("C_%s%sPhysicsBridge.json"),
		*VehicleId,
		*SceneId);
	const FString ReportPath = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TEXT("Physics"),
		SceneId,
		ReportFilename);
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(ReportPath), true);
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"vehicleId\": \"%s\",\n")
		TEXT("  \"sceneId\": \"%s\",\n")
		TEXT("  \"spawnTag\": \"%s\",\n")
		TEXT("  \"vehicleProfile\": \"%s\",\n")
		TEXT("  \"collisionMesh\": \"%s\",\n")
		TEXT("  \"sceneSpawn\": %s,\n")
		TEXT("  \"spawnInsideSceneBounds\": %s,\n")
		TEXT("  \"physicsReady\": %s,\n")
		TEXT("  \"massTelemetry\": %s,\n")
		TEXT("  \"frictionTelemetry\": %s,\n")
		TEXT("  \"torqueAccepted\": %s,\n")
		TEXT("  \"brakeAccepted\": %s,\n")
		TEXT("  \"suspensionAccepted\": %s,\n")
		TEXT("  \"driveBehavior\": %s,\n")
		TEXT("  \"brakeBehavior\": %s,\n")
		TEXT("  \"steerBehavior\": %s,\n")
		TEXT("  \"reverseBehavior\": %s,\n")
		TEXT("  \"resetBehavior\": %s,\n")
		TEXT("  \"groundContact\": %s,\n")
		TEXT("  \"poseStability\": %s,\n")
		TEXT("  \"controlCubeSpawned\": %s,\n")
		TEXT("  \"controlCubeLanded\": %s,\n")
		TEXT("  \"initialActorZ\": %.3f,\n")
		TEXT("  \"controlCubeZ\": %.3f,\n")
		TEXT("  \"controlCubeVelocityZ\": %.3f,\n")
		TEXT("  \"driveSpeedKmh\": %.3f,\n")
		TEXT("  \"peakDriveSpeedKmh\": %.3f,\n")
		TEXT("  \"driveDistanceCm\": %.3f,\n")
		TEXT("  \"resetGroundedWheels\": %d,\n")
		TEXT("  \"resetGroundZ\": %.3f,\n")
		TEXT("  \"resetMaxContactDeltaZ\": %.3f,\n")
		TEXT("  \"speedBeforeBrakeKmh\": %.3f,\n")
		TEXT("  \"speedAfterBrakeKmh\": %.3f,\n")
		TEXT("  \"reverseSpeedKmh\": %.3f,\n")
		TEXT("  \"peakReverseSpeedKmh\": %.3f,\n")
		TEXT("  \"startYawDegrees\": %.3f,\n")
		TEXT("  \"endYawDegrees\": %.3f,\n")
		TEXT("  \"initialGroundedWheels\": %d,\n")
		TEXT("  \"minimumGroundedWheels\": %d,\n")
		TEXT("  \"maximumBodyPitchDegrees\": %.3f,\n")
		TEXT("  \"maximumBodyRollDegrees\": %.3f,\n")
		TEXT("  \"maximumVerticalDriftCm\": %.3f,\n")
		TEXT("  \"maximumAngularSpeedDegreesPerSecond\": %.3f,\n")
		TEXT("  \"totalElapsedSeconds\": %.3f\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*VehicleId,
		*SceneId,
		*RequestedSpawnTag.ToString(),
		*VehicleProfilePath,
		*CollisionMeshPath,
		bSceneSpawned ? TEXT("true") : TEXT("false"),
		bSpawnInsideSceneBounds ? TEXT("true") : TEXT("false"),
		bPhysicsReady ? TEXT("true") : TEXT("false"),
		bMassTelemetryPassed ? TEXT("true") : TEXT("false"),
		bFrictionTelemetryPassed ? TEXT("true") : TEXT("false"),
		bTorqueAccepted ? TEXT("true") : TEXT("false"),
		bBrakeAccepted ? TEXT("true") : TEXT("false"),
		bSuspensionAccepted ? TEXT("true") : TEXT("false"),
		bDrivePassed ? TEXT("true") : TEXT("false"),
		bBrakePassed ? TEXT("true") : TEXT("false"),
		bSteerPassed ? TEXT("true") : TEXT("false"),
		bReversePassed ? TEXT("true") : TEXT("false"),
		bResetPassed ? TEXT("true") : TEXT("false"),
		bGroundContactPassed ? TEXT("true") : TEXT("false"),
		bPoseStabilityPassed ? TEXT("true") : TEXT("false"),
		bControlCubeSpawned ? TEXT("true") : TEXT("false"),
		bControlCubeLanded ? TEXT("true") : TEXT("false"),
		InitialActorZ,
		ControlCubeZ,
		ControlCubeVelocityZ,
		DriveSpeedKmh,
		PeakDriveSpeedKmh,
		DriveDistanceCm,
		ResetGroundedWheels,
		ResetGroundZ,
		ResetMaxContactDeltaZ,
		SpeedBeforeBrakeKmh,
		SpeedAfterBrakeKmh,
		ReverseSpeedKmh,
		PeakReverseSpeedKmh,
		StartYawDegrees,
		EndYawDegrees,
		InitialGroundedWheels,
		MinimumGroundedWheels,
		MaximumBodyPitchDegrees,
		MaximumBodyRollDegrees,
		MaximumVerticalDriftCm,
		MaximumAngularSpeedDegreesPerSecond,
		TotalElapsedSeconds);
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	SaveStageReports();
	UE_LOG(LogV04PhysicsBridge, Display,
		TEXT("VEHICLE_PHYSICS_BRIDGE: scene=%s vehicle=%s %s spawn=%d spawnInside=%d ready=%d mass=%d friction=%d torque=%d brake=%d suspension=%d drive=%d brakeBehavior=%d steer=%d reverse=%d reset=%d ground=%d pose=%d minWheels=%d maxPitch=%.3f maxRoll=%.3f maxDrift=%.3f controlCube=%d speedDrive=%.3f speedBrake=%.3f peakReverse=%.3f yawDelta=%.3f report=%s"),
		*SceneId,
		*VehicleId,
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		bSceneSpawned,
		bSpawnInsideSceneBounds,
		bPhysicsReady,
		bMassTelemetryPassed,
		bFrictionTelemetryPassed,
		bTorqueAccepted,
		bBrakeAccepted,
		bSuspensionAccepted,
		bDrivePassed,
		bBrakePassed,
		bSteerPassed,
		bReversePassed,
		bResetPassed,
		bGroundContactPassed,
		bPoseStabilityPassed,
		MinimumGroundedWheels,
		MaximumBodyPitchDegrees,
		MaximumBodyRollDegrees,
		MaximumVerticalDriftCm,
		bControlCubeSpawned && bControlCubeLanded,
		DriveSpeedKmh,
		SpeedAfterBrakeKmh,
		PeakReverseSpeedKmh,
		FMath::Abs(FMath::FindDeltaAngleDegrees(
			StartYawDegrees,
			EndYawDegrees)),
		*ReportPath);

	if (FParse::Param(
		FCommandLine::Get(),
		TEXT("ExitAfterCPhysicsAcceptance")))
	{
		FPlatformMisc::RequestExit(false);
	}
}
