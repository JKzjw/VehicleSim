#include "Verification/VehicleSceneObstacleRunner.h"

#include "Components/StaticMeshComponent.h"
#include "Core/Interfaces/VehicleControlInterface.h"
#include "Data/VehicleSceneRegistryDataAsset.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "TimerManager.h"
#include "Vehicles/VehicleActor.h"
#include "Vehicles/VehicleChaosPhysicsComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogVehicleSceneObstacle, Log, All);

namespace
{
	constexpr float SceneObstacleImpactGapCm = 40.0f;
	constexpr float SceneObstacleImpactSpeedCmPerSecond = 1000.0f;
	constexpr float SceneObstacleMinimumImpactSpeedKmh = 10.0f;
	constexpr float MinimumImpulse = 1000.0f;
	constexpr float MaximumForwardHitCm = 220.0f;

	bool IsSceneCollisionActor(const AActor* Actor)
	{
		if (!IsValid(Actor))
		{
			return false;
		}
		const FString Label = Actor->GetActorNameOrLabel();
		return Label.Contains(TEXT("_COL_"))
			|| Label.EndsWith(TEXT("_Collision"))
			|| Label == TEXT("S01_Visual");
	}

	bool IsGroundCollisionActor(const AActor* Actor)
	{
		return IsSceneCollisionActor(Actor)
			&& Actor->GetActorNameOrLabel().Contains(TEXT("_COL_Ground"));
	}
}

AVehicleSceneObstacleRunner::AVehicleSceneObstacleRunner()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AVehicleSceneObstacleRunner::BeginPlay()
{
	Super::BeginPlay();
	TargetVehicleId = GetTargetVehicleId();
	TargetSceneId = GetTargetSceneId();
	FString ConfiguredObstacleActor;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CForceObstacleActor="),
		ConfiguredObstacleActor);
	ForcedObstacleActorLabel = ConfiguredObstacleActor.IsEmpty()
		? NAME_None
		: FName(*ConfiguredObstacleActor);
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CSceneObstacleKind="),
		TargetCategory);
	FString ConfiguredImpactPoint;
	if (FParse::Value(
		FCommandLine::Get(),
		TEXT("CForceImpactPoint="),
		ConfiguredImpactPoint)
		&& !ConfiguredImpactPoint.IsEmpty())
	{
		bHasForcedImpactPoint =
			ForcedImpactPoint.InitFromString(ConfiguredImpactPoint);
	}
	float ConfiguredImpactX = 0.0f;
	float ConfiguredImpactY = 0.0f;
	float ConfiguredImpactZ = 0.0f;
	if (FParse::Value(
		FCommandLine::Get(),
		TEXT("CForceImpactX="),
		ConfiguredImpactX)
		&& FParse::Value(
			FCommandLine::Get(),
			TEXT("CForceImpactY="),
			ConfiguredImpactY)
		&& FParse::Value(
			FCommandLine::Get(),
			TEXT("CForceImpactZ="),
			ConfiguredImpactZ))
	{
		ForcedImpactPoint = FVector(
			ConfiguredImpactX,
			ConfiguredImpactY,
			ConfiguredImpactZ);
		bHasForcedImpactPoint = true;
	}
	GetWorld()->GetTimerManager().SetTimerForNextTick(
		this,
		&AVehicleSceneObstacleRunner::StartScene);
}

FName AVehicleSceneObstacleRunner::GetTargetVehicleId() const
{
	FString ConfiguredVehicleId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CVehicleId="),
		ConfiguredVehicleId);
	return ConfiguredVehicleId.IsEmpty()
		? FName(TEXT("V08"))
		: FName(*ConfiguredVehicleId.ToUpper());
}

FName AVehicleSceneObstacleRunner::GetTargetSceneId() const
{
	FString ConfiguredSceneId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CSceneId="),
		ConfiguredSceneId);
	return ConfiguredSceneId.IsEmpty()
		? FName(TEXT("S04"))
		: FName(*ConfiguredSceneId.ToUpper());
}

void AVehicleSceneObstacleRunner::StartScene()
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
			UE_LOG(LogVehicleSceneObstacle, Error,
				TEXT("C_SCENE_OBSTACLE: FAIL unable to load registry %s"),
				*RegistryPath);
			FinishAcceptance();
			return;
		}
		Manager->SetRegistry(AuditRegistry);
	}

	ConfigureEnvironmentCollision();
	FString Message;
	const TArray<FName> VehicleIds = { TargetVehicleId };
	const EVehicleSceneOperationResult Result =
		Manager->ActivateSceneInCurrentWorld(
			TargetSceneId,
			VehicleIds,
			Message);
	const TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
	if (Result != EVehicleSceneOperationResult::Success
		|| Vehicles.Num() != 1
		|| !IsValid(Vehicles[0]))
	{
		UE_LOG(LogVehicleSceneObstacle, Error,
			TEXT("C_SCENE_OBSTACLE: FAIL scene=%s spawn message=%s"),
			*TargetSceneId.ToString(),
			*Message);
		FinishAcceptance();
		return;
	}

	TestVehicle = Vehicles[0];
	TestVehicle->EnsurePhysicsReadyForAcceptance();
	SceneSpawnTransform = TestVehicle->GetActorTransform();
	SetupAttempts = 0;
	bGroundValidated = false;
	GetWorld()->GetTimerManager().SetTimer(
		SetupTimer,
		this,
		&AVehicleSceneObstacleRunner::RetryObstacleSetup,
		0.1f,
		false);
}

void AVehicleSceneObstacleRunner::RetryObstacleSetup()
{
	if (!IsValid(TestVehicle))
	{
		FinishAcceptance();
		return;
	}

	GroundZ = ResolveGroundZ(SceneSpawnTransform.GetLocation());
	if (GroundZ <= -BIG_NUMBER / 2.0f)
	{
		if (++SetupAttempts < 50)
		{
			GetWorld()->GetTimerManager().SetTimer(
				SetupTimer,
				this,
				&AVehicleSceneObstacleRunner::RetryObstacleSetup,
				0.1f,
				false);
			return;
		}
		UE_LOG(LogVehicleSceneObstacle, Error,
			TEXT("C_SCENE_OBSTACLE: FAIL scene=%s ground proxy did not become ready at %s"),
			*TargetSceneId.ToString(),
			*SceneSpawnTransform.GetLocation().ToCompactString());
		FinishAcceptance();
		return;
	}

	if (!bGroundValidated)
	{
		bGroundValidated = true;
		SetupAttempts = 0;
	}

	// Let suspension and wheel contact settle before recording the transform
	// used by the post-impact reset check.
	if (++SetupAttempts < 30)
	{
		GetWorld()->GetTimerManager().SetTimer(
			SetupTimer,
			this,
			&AVehicleSceneObstacleRunner::RetryObstacleSetup,
			0.1f,
			false);
		return;
	}

	SceneSpawnTransform = TestVehicle->GetActorTransform();
	BeginObstacleSetup();
}

void AVehicleSceneObstacleRunner::BeginObstacleSetup()
{
	if (!FindObstacle())
	{
		UE_LOG(LogVehicleSceneObstacle, Error,
			TEXT("C_SCENE_OBSTACLE: FAIL scene=%s no non-ground obstacle found from spawn=%s"),
			*TargetSceneId.ToString(),
			*SceneSpawnTransform.GetLocation().ToCompactString());
		FinishAcceptance();
		return;
	}

	const float TargetGroundZ = ResolveGroundZ(ImpactPoint);
	if (TargetGroundZ <= -BIG_NUMBER / 2.0f
		&& !bHasForcedImpactPoint)
	{
		UE_LOG(LogVehicleSceneObstacle, Error,
			TEXT("C_SCENE_OBSTACLE: FAIL no ground below impact=%s"),
			*ImpactPoint.ToCompactString());
		FinishAcceptance();
		return;
	}
	const float ImpactGroundZ =
		TargetGroundZ <= -BIG_NUMBER / 2.0f
		? ForcedImpactPoint.Z
			- (SceneSpawnTransform.GetLocation().Z - GroundZ)
		: TargetGroundZ;
	ImpactStartTransform = BuildImpactStart(
		ImpactPoint,
		IncomingDirection,
		ImpactGroundZ);
	IVehicleControlInterface::Execute_ResetVehicle(
		TestVehicle,
		ImpactStartTransform);
	StopVehicle();
	if (UPrimitiveComponent* Root = Cast<UPrimitiveComponent>(
		TestVehicle->GetRootComponent()))
	{
		Root->OnComponentHit.AddDynamic(
			this,
			&AVehicleSceneObstacleRunner::HandleVehicleHit);
	}

	UE_LOG(LogVehicleSceneObstacle, Display,
		TEXT("C_SCENE_OBSTACLE_SETUP: scene=%s vehicle=%s targetActor=%s targetComponent=%s impact=%s direction=%s start=%s groundZ=%.3f"),
		*TargetSceneId.ToString(),
		*TargetVehicleId.ToString(),
		*TargetActorName,
		*TargetComponentName,
		*ImpactPoint.ToCompactString(),
		*IncomingDirection.ToCompactString(),
		*ImpactStartTransform.GetLocation().ToCompactString(),
		ImpactGroundZ);
	Phase = 1;
	PhaseElapsedSeconds = 0.0;
}

void AVehicleSceneObstacleRunner::ConfigureEnvironmentCollision()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		if (!IsSceneCollisionActor(*It))
		{
			continue;
		}
		UStaticMeshComponent* Component = It->GetStaticMeshComponent();
		if (!Component)
		{
			continue;
		}
		It->SetActorEnableCollision(true);
		Component->SetCollisionEnabled(
			ECollisionEnabled::QueryAndPhysics);
		Component->SetCollisionObjectType(ECC_WorldStatic);
		for (const ECollisionChannel Channel : {
			ECC_WorldStatic,
			ECC_PhysicsBody,
			ECC_Vehicle,
			ECC_Pawn,
			ECC_GameTraceChannel1,
		})
		{
			Component->SetCollisionResponseToChannel(
				Channel,
				ECR_Block);
		}
		Component->RecreatePhysicsState();
		UE_LOG(LogVehicleSceneObstacle, Display,
			TEXT("C_SCENE_COLLISION: actor=%s mesh=%s enabled=%d objectType=%d environment=%d vehicle=%d bounds=%s"),
			*It->GetActorNameOrLabel(),
			*GetNameSafe(Component->GetStaticMesh()),
			static_cast<int32>(Component->GetCollisionEnabled()),
			static_cast<int32>(Component->GetCollisionObjectType()),
			static_cast<int32>(
				Component->GetCollisionResponseToChannel(
					ECC_GameTraceChannel1)),
			static_cast<int32>(
				Component->GetCollisionResponseToChannel(ECC_Vehicle)),
			*Component->Bounds.ToString());
	}
}

float AVehicleSceneObstacleRunner::ResolveGroundZ(
	const FVector& Location) const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return -BIG_NUMBER;
	}
	FCollisionQueryParams Params(
		SCENE_QUERY_STAT(CSceneObstacleGround),
		false,
		TestVehicle);
	FHitResult Hit;
	const bool bGroundHit = World->LineTraceSingleByChannel(
		Hit,
		FVector(Location.X, Location.Y, Location.Z + 150.0f),
		FVector(Location.X, Location.Y, Location.Z - 5000.0f),
		ECC_GameTraceChannel1,
		Params);
	return bGroundHit
		? static_cast<float>(Hit.ImpactPoint.Z)
		: -BIG_NUMBER;
}

bool AVehicleSceneObstacleRunner::FindObstacle()
{
	UWorld* World = GetWorld();
	if (!World || !IsValid(TestVehicle) || GroundZ <= -BIG_NUMBER / 2.0f)
	{
		return false;
	}

	const FVector Origin = SceneSpawnTransform.GetLocation();
	if (bHasForcedImpactPoint)
	{
		IncomingDirection =
			(ForcedImpactPoint - Origin).GetSafeNormal2D();
		if (IncomingDirection.IsNearlyZero())
		{
			return false;
		}
		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			if (!IsSceneCollisionActor(*It)
				|| (!ForcedObstacleActorLabel.IsNone()
					&& It->GetActorNameOrLabel()
						!= ForcedObstacleActorLabel.ToString()))
			{
				continue;
			}
			UStaticMeshComponent* Component =
				It->GetStaticMeshComponent();
			if (!Component)
			{
				continue;
			}
			const FBox Bounds = Component->Bounds.GetBox();
			if (!Bounds.IsValid
				|| ForcedImpactPoint.X < Bounds.Min.X
				|| ForcedImpactPoint.X > Bounds.Max.X
				|| ForcedImpactPoint.Y < Bounds.Min.Y
				|| ForcedImpactPoint.Y > Bounds.Max.Y)
			{
				continue;
			}
			ImpactPoint = ForcedImpactPoint;
			TargetActorName = It->GetActorNameOrLabel();
			TargetComponentName = Component->GetName();
			UE_LOG(LogVehicleSceneObstacle, Display,
				TEXT("C_SCENE_FORCED_TARGET: scene=%s kind=%s actor=%s component=%s impact=%s direction=%s"),
				*TargetSceneId.ToString(),
				*TargetCategory,
				*TargetActorName,
				*TargetComponentName,
				*ImpactPoint.ToCompactString(),
				*IncomingDirection.ToCompactString());
			return true;
		}
		UE_LOG(LogVehicleSceneObstacle, Error,
			TEXT("C_SCENE_FORCED_TARGET: FAIL scene=%s target=%s impact=%s not inside a collision actor"),
			*TargetSceneId.ToString(),
			*ForcedObstacleActorLabel.ToString(),
			*ForcedImpactPoint.ToCompactString());
		return false;
	}

	const TArray<float> ProbeHeights = {
		25.0f,
		60.0f,
		100.0f,
		150.0f,
	};
	float BestDistance = BIG_NUMBER;
	for (int32 DirectionIndex = 0;
		DirectionIndex < 16;
		++DirectionIndex)
	{
		const float AngleDegrees =
			static_cast<float>(DirectionIndex) * 22.5f;
		const FVector Direction =
			FRotator(0.0f, AngleDegrees, 0.0f).Vector();
		for (const float Height : ProbeHeights)
		{
			FCollisionQueryParams Params(
				SCENE_QUERY_STAT(CSceneObstacleSearch),
				false,
				TestVehicle);
			const FVector Start(
				Origin.X,
				Origin.Y,
				GroundZ + Height);
			const FVector End = Start + Direction * 15000.0f;
			FHitResult Hit;
			if (!World->LineTraceSingleByChannel(
				Hit,
				Start,
				End,
				ECC_GameTraceChannel1,
				Params)
				|| !IsSceneCollisionActor(Hit.GetActor())
				|| IsGroundCollisionActor(Hit.GetActor()))
			{
				continue;
			}
			if (!ForcedObstacleActorLabel.IsNone()
				&& Hit.GetActor()->GetActorNameOrLabel()
					!= ForcedObstacleActorLabel.ToString())
			{
				continue;
			}
			const float Distance = static_cast<float>(FVector::Dist2D(
				Origin,
				Hit.ImpactPoint));
			if (Distance <= 500.0f || Distance >= BestDistance)
			{
				continue;
			}
			BestDistance = Distance;
			ImpactPoint = Hit.ImpactPoint;
			IncomingDirection = Direction.GetSafeNormal();
			TargetActorName = Hit.GetActor()->GetActorNameOrLabel();
			TargetComponentName = GetNameSafe(Hit.GetComponent());
			UE_LOG(LogVehicleSceneObstacle, Display,
				TEXT("C_SCENE_PROBE: direction=%.1f height=%.1f distance=%.1f impact=%s normal=%s actor=%s component=%s"),
				AngleDegrees,
				Height,
				Distance,
				*Hit.ImpactPoint.ToCompactString(),
				*Hit.ImpactNormal.ToCompactString(),
				*TargetActorName,
				*TargetComponentName);
		}
	}

	if (BestDistance >= BIG_NUMBER)
	{
		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			if (!IsSceneCollisionActor(*It)
				|| IsGroundCollisionActor(*It))
			{
				continue;
			}
			if (!ForcedObstacleActorLabel.IsNone()
				&& It->GetActorNameOrLabel()
					!= ForcedObstacleActorLabel.ToString())
			{
				continue;
			}
			UStaticMeshComponent* Component =
				It->GetStaticMeshComponent();
			if (!Component || !Component->GetStaticMesh())
			{
				continue;
			}
			const FBox Bounds = Component->Bounds.GetBox();
			const float TargetZ = FMath::Clamp(
				GroundZ + 60.0f,
				Bounds.Min.Z + 10.0f,
				Bounds.Max.Z - 10.0f);
			FVector Candidate(
				FMath::Clamp(Origin.X, Bounds.Min.X, Bounds.Max.X),
				FMath::Clamp(Origin.Y, Bounds.Min.Y, Bounds.Max.Y),
				TargetZ);
			const bool bInsideXY =
				Origin.X > Bounds.Min.X && Origin.X < Bounds.Max.X
				&& Origin.Y > Bounds.Min.Y
					&& Origin.Y < Bounds.Max.Y;
			if (bInsideXY)
			{
				const float DXMin = FMath::Abs(Origin.X - Bounds.Min.X);
				const float DXMax = FMath::Abs(Bounds.Max.X - Origin.X);
				const float DYMin = FMath::Abs(Origin.Y - Bounds.Min.Y);
				const float DYMax = FMath::Abs(Bounds.Max.Y - Origin.Y);
				const float MinDistance = FMath::Min(
					FMath::Min(DXMin, DXMax),
					FMath::Min(DYMin, DYMax));
				if (MinDistance == DXMin) Candidate.X = Bounds.Min.X;
				else if (MinDistance == DXMax) Candidate.X = Bounds.Max.X;
				else if (MinDistance == DYMin) Candidate.Y = Bounds.Min.Y;
				else Candidate.Y = Bounds.Max.Y;
			}
			const FVector Direction =
				(Candidate - FVector(Origin.X, Origin.Y, TargetZ))
					.GetSafeNormal2D();
			if (Direction.IsNearlyZero())
			{
				continue;
			}
			const float Distance = static_cast<float>(
				FVector::Dist2D(Origin, Candidate));
			if (Distance <= 500.0f || Distance >= BestDistance)
			{
				continue;
			}
			BestDistance = Distance;
			ImpactPoint = Candidate;
			IncomingDirection = Direction;
			TargetActorName = It->GetActorNameOrLabel();
			TargetComponentName = Component->GetName();
		}
		if (BestDistance < BIG_NUMBER)
		{
			UE_LOG(LogVehicleSceneObstacle, Display,
				TEXT("C_SCENE_BOUNDS_FALLBACK: targetActor=%s targetComponent=%s distance=%.1f impact=%s direction=%s"),
				*TargetActorName,
				*TargetComponentName,
				BestDistance,
				*ImpactPoint.ToCompactString(),
				*IncomingDirection.ToCompactString());
		}
	}
	return BestDistance < BIG_NUMBER;
}

FTransform AVehicleSceneObstacleRunner::BuildImpactStart(
	const FVector& InImpactPoint,
	const FVector& InIncomingDirection,
	float InGroundZ) const
{
	AVehicleSceneObstacleRunner* MutableThis =
		const_cast<AVehicleSceneObstacleRunner*>(this);
	const FRotator Facing = InIncomingDirection.Rotation();
	TestVehicle->SetActorRotation(Facing);
	TestVehicle->SetActorLocation(
		InImpactPoint - InIncomingDirection * 1500.0f,
		false,
		nullptr,
		ETeleportType::TeleportPhysics);
	const float Extent = MutableThis->ComputeForwardExtent(
		InIncomingDirection);
	const float SpawnHeightAboveGround =
		SceneSpawnTransform.GetLocation().Z - GroundZ;
	FVector Start = InImpactPoint
		- InIncomingDirection * (Extent + SceneObstacleImpactGapCm);
	Start.Z = InGroundZ + SpawnHeightAboveGround;
	TestVehicle->SetActorLocation(
		Start,
		false,
		nullptr,
		ETeleportType::TeleportPhysics);
	MutableThis->ForwardExtentCm = Extent;
	return TestVehicle->GetActorTransform();
}

float AVehicleSceneObstacleRunner::ComputeForwardExtent(
	const FVector& Direction) const
{
	if (!IsValid(TestVehicle))
	{
		return 0.0f;
	}
	const FBox Bounds = TestVehicle->GetComponentsBoundingBox(true);
	const FVector Origin = TestVehicle->GetActorLocation();
	float Extent = 0.0f;
	for (int32 X = 0; X < 2; ++X)
	{
		for (int32 Y = 0; Y < 2; ++Y)
		{
			for (int32 Z = 0; Z < 2; ++Z)
			{
				const FVector Corner(
					X ? Bounds.Max.X : Bounds.Min.X,
					Y ? Bounds.Max.Y : Bounds.Min.Y,
					Z ? Bounds.Max.Z : Bounds.Min.Z);
				Extent = FMath::Max(
					Extent,
					FVector::DotProduct(
						Corner - Origin,
						Direction));
			}
		}
	}
	return Extent;
}

void AVehicleSceneObstacleRunner::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bCompleted || !IsValid(TestVehicle))
	{
		return;
	}
	PhaseElapsedSeconds += DeltaSeconds;

	if (Phase == 1 && PhaseElapsedSeconds >= 0.75f)
	{
		TestVehicle->SetActorTransform(
			ImpactStartTransform,
			false,
			nullptr,
			ETeleportType::TeleportPhysics);
		StopVehicle();
		LaunchVehicle();
		SpeedBeforeKmh =
			TestVehicle->GetVelocity().Size() * 0.036f;
		Phase = 2;
		PhaseElapsedSeconds = 0.0;
		return;
	}

	if (Phase == 2 && PhaseElapsedSeconds >= 2.5f)
	{
		SpeedAfterKmh =
			TestVehicle->GetVelocity().Size() * 0.036f;
		bDeformation = TestVehicle->HasImpactDeformation();
		StopVehicle();
		IVehicleControlInterface::Execute_ResetVehicle(
			TestVehicle,
			SceneSpawnTransform);
		Phase = 3;
		PhaseElapsedSeconds = 0.0;
		return;
	}

	if (Phase == 3 && PhaseElapsedSeconds >= 1.0f)
	{
		ResetLocationDelta =
			TestVehicle->GetActorLocation()
			- SceneSpawnTransform.GetLocation();
		ResetYawErrorDeg = FMath::Abs(
			FMath::FindDeltaAngleDegrees(
				SceneSpawnTransform.Rotator().Yaw,
				TestVehicle->GetActorRotation().Yaw));
		ResetSpeedKmh =
			TestVehicle->GetVelocity().Size() * 0.036f;
		ResetGroundZ = ResolveGroundZ(TestVehicle->GetActorLocation());
		ResetGroundedWheels = 0;
		ResetMaxContactDeltaZ = 0.0f;
		if (const UVehicleChaosPhysicsComponent* Chaos =
			Cast<UVehicleChaosPhysicsComponent>(
				TestVehicle->GetVehiclePhysicsComponent()))
		{
			for (int32 WheelIndex = 0;
				WheelIndex < Chaos->GetNumWheels();
				++WheelIndex)
			{
				const FWheelStatus& Wheel =
					Chaos->GetWheelState(WheelIndex);
				if (!Wheel.bInContact)
				{
					continue;
				}
				++ResetGroundedWheels;
				ResetMaxContactDeltaZ = FMath::Max(
					ResetMaxContactDeltaZ,
					FMath::Abs(static_cast<float>(
						Wheel.HitLocation.Z - ResetGroundZ)));
			}
		}
		bResetPassed =
			FVector::Dist2D(
				TestVehicle->GetActorLocation(),
				SceneSpawnTransform.GetLocation()) <= 5.0f
			&& FMath::Abs(ResetLocationDelta.Z) <= 40.0f
			&& ResetYawErrorDeg <= 1.0f
			&& FMath::Abs(ResetSpeedKmh) <= 0.5f
			&& ResetGroundedWheels >= 4
			&& ResetMaxContactDeltaZ <= 10.0f;
		FinishAcceptance();
	}
}

void AVehicleSceneObstacleRunner::LaunchVehicle()
{
	if (UPrimitiveComponent* Root = IsValid(TestVehicle)
		? Cast<UPrimitiveComponent>(TestVehicle->GetRootComponent())
		: nullptr)
	{
		Root->WakeAllRigidBodies();
		Root->SetPhysicsLinearVelocity(
			TestVehicle->GetActorForwardVector()
			* SceneObstacleImpactSpeedCmPerSecond);
		Root->SetPhysicsAngularVelocityInDegrees(
			FVector::ZeroVector);
	}
}

void AVehicleSceneObstacleRunner::StopVehicle()
{
	if (UPrimitiveComponent* Root = IsValid(TestVehicle)
		? Cast<UPrimitiveComponent>(TestVehicle->GetRootComponent())
		: nullptr)
	{
		Root->SetPhysicsLinearVelocity(FVector::ZeroVector);
		Root->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
		Root->WakeAllRigidBodies();
	}
}

void AVehicleSceneObstacleRunner::HandleVehicleHit(
	UPrimitiveComponent* HitComponent,
	AActor* OtherActor,
	UPrimitiveComponent* OtherComponent,
	FVector NormalImpulse,
	const FHitResult& Hit)
{
	if (Phase != 2 || bHit || !IsSceneCollisionActor(OtherActor))
	{
		return;
	}
	if (OtherActor->GetActorNameOrLabel() != TargetActorName)
	{
		return;
	}
	const FVector Forward = TestVehicle->GetActorForwardVector();
	if (FVector::DotProduct(Hit.ImpactNormal, Forward) > -0.25f)
	{
		return;
	}

	bHit = true;
	Impulse = static_cast<float>(NormalImpulse.Size());
	ForcedTargetHitErrorCm = bHasForcedImpactPoint
		? static_cast<float>(
			FVector::Dist(Hit.ImpactPoint, ForcedImpactPoint))
		: 0.0f;
	ForcedTargetHitHorizontalErrorCm = bHasForcedImpactPoint
		? static_cast<float>(
			FVector::Dist2D(Hit.ImpactPoint, ForcedImpactPoint))
		: 0.0f;
	ImpactLocalX = static_cast<float>(
		TestVehicle->GetActorTransform()
			.InverseTransformPosition(Hit.ImpactPoint).X);
	SpeedAfterKmh =
		TestVehicle->GetVelocity().Size() * 0.036f;
	TestVehicle->ApplyCollisionDamage(
		SpeedBeforeKmh,
		Impulse * 0.01f);
	UE_LOG(LogVehicleSceneObstacle, Display,
		TEXT("C_SCENE_OBSTACLE_HIT: scene=%s vehicle=%s actor=%s component=%s impact=%s normal=%s localX=%.3f impulse=%.3f speedBefore=%.3f speedAfter=%.3f"),
		*TargetSceneId.ToString(),
		*TargetVehicleId.ToString(),
		*GetNameSafe(OtherActor),
		*GetNameSafe(OtherComponent),
		*Hit.ImpactPoint.ToCompactString(),
		*Hit.ImpactNormal.ToCompactString(),
		ImpactLocalX,
		Impulse,
		SpeedBeforeKmh,
		SpeedAfterKmh);
}

void AVehicleSceneObstacleRunner::FinishAcceptance()
{
	if (bCompleted)
	{
		return;
	}
	bCompleted = true;
	const bool bFrontImpact =
		bHit
		&& ImpactLocalX > 0.0f
		&& ImpactLocalX <= FMath::Max(
			MaximumForwardHitCm,
			ForwardExtentCm * 1.15f);
	const bool bReachedForcedTarget =
		!bHasForcedImpactPoint
		|| ForcedTargetHitHorizontalErrorCm <= 350.0f;
	const bool bPassed =
		IsValid(TestVehicle)
		&& bFrontImpact
		&& bReachedForcedTarget
		&& Impulse >= MinimumImpulse
		&& SpeedBeforeKmh >= SceneObstacleMinimumImpactSpeedKmh
		&& bDeformation
		&& bResetPassed;
	const FString SceneId = TargetSceneId.ToString();
	const FString VehicleId = TargetVehicleId.ToString();
	FString ReportSuffix;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CReportSuffix="),
		ReportSuffix);
	const FString ReportPath = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		SceneId,
		FString::Printf(
			TEXT("C_%s%sObstacleCollision%s%s.json"),
			*VehicleId,
			*SceneId,
			ReportSuffix.IsEmpty() ? TEXT("") : TEXT("_"),
			*ReportSuffix));
	IFileManager::Get().MakeDirectory(
		*FPaths::GetPath(ReportPath),
		true);
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"real_chaos_vehicle_scene_obstacle_collision\",\n")
		TEXT("  \"sceneId\": \"%s\",\n")
		TEXT("  \"vehicleId\": \"%s\",\n")
		TEXT("  \"targetCategory\": \"%s\",\n")
		TEXT("  \"forcedTarget\": %s,\n")
		TEXT("  \"forcedImpactPoint\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"forcedTargetHitErrorCm\": %.3f,\n")
		TEXT("  \"forcedTargetHitHorizontalErrorCm\": %.3f,\n")
		TEXT("  \"targetActor\": \"%s\",\n")
		TEXT("  \"targetComponent\": \"%s\",\n")
		TEXT("  \"impactPoint\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"incomingDirection\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"frontImpact\": %s,\n")
		TEXT("  \"hit\": %s,\n")
		TEXT("  \"impactLocalX\": %.3f,\n")
		TEXT("  \"forwardExtentCm\": %.3f,\n")
		TEXT("  \"impulse\": %.3f,\n")
		TEXT("  \"speedBeforeKmh\": %.3f,\n")
		TEXT("  \"speedAfterKmh\": %.3f,\n")
		TEXT("  \"visualDeformation\": %s,\n")
		TEXT("  \"resetPassed\": %s,\n")
		TEXT("  \"resetDelta\": [%.3f, %.3f, %.3f],\n")
		TEXT("  \"resetYawErrorDegrees\": %.3f,\n")
		TEXT("  \"resetSpeedKmh\": %.3f,\n")
		TEXT("  \"resetGroundedWheels\": %d,\n")
		TEXT("  \"resetGroundZ\": %.3f,\n")
		TEXT("  \"resetMaxContactDeltaZ\": %.3f\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*SceneId,
		*VehicleId,
		*TargetCategory,
		bHasForcedImpactPoint ? TEXT("true") : TEXT("false"),
		ForcedImpactPoint.X,
		ForcedImpactPoint.Y,
		ForcedImpactPoint.Z,
		ForcedTargetHitErrorCm,
		ForcedTargetHitHorizontalErrorCm,
		*TargetActorName,
		*TargetComponentName,
		ImpactPoint.X,
		ImpactPoint.Y,
		ImpactPoint.Z,
		IncomingDirection.X,
		IncomingDirection.Y,
		IncomingDirection.Z,
		bFrontImpact ? TEXT("true") : TEXT("false"),
		bHit ? TEXT("true") : TEXT("false"),
		ImpactLocalX,
		ForwardExtentCm,
		Impulse,
		SpeedBeforeKmh,
		SpeedAfterKmh,
		bDeformation ? TEXT("true") : TEXT("false"),
		bResetPassed ? TEXT("true") : TEXT("false"),
		ResetLocationDelta.X,
		ResetLocationDelta.Y,
		ResetLocationDelta.Z,
		ResetYawErrorDeg,
		ResetSpeedKmh,
		ResetGroundedWheels,
		ResetGroundZ,
		ResetMaxContactDeltaZ);
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogVehicleSceneObstacle, Display,
		TEXT("C_SCENE_OBSTACLE: scene=%s vehicle=%s %s target=%s kind=%s hit=%d front=%d impulse=%.3f speedBefore=%.3f speedAfter=%.3f deformation=%d reset=%d grounded=%d resetDelta=%s report=%s"),
		*SceneId,
		*VehicleId,
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*TargetActorName,
		*TargetCategory,
		bHit,
		bFrontImpact,
		Impulse,
		SpeedBeforeKmh,
		SpeedAfterKmh,
		bDeformation,
		bResetPassed,
		ResetGroundedWheels,
		*ResetLocationDelta.ToCompactString(),
		*ReportPath);

	if (FParse::Param(
		FCommandLine::Get(),
		TEXT("ExitAfterCSceneObstacleAcceptance")))
	{
		FPlatformMisc::RequestExit(false);
	}
}
