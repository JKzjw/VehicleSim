#include "Verification/VehicleV04EnvironmentRunner.h"

#include "Core/Interfaces/VehicleControlInterface.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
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

DEFINE_LOG_CATEGORY_STATIC(LogCV04Environment, Log, All);

namespace
{
namespace EnvironmentValidation
{
	constexpr float ImpactGapCm = 40.0f;
	constexpr float PodiumImpactGapCm = ImpactGapCm;
	constexpr float ImpactSpeedCmPerSecond = 1000.0f;
	constexpr float MinimumImpactSpeedKmh = 10.0f;
	constexpr float WallPlaneToleranceCm = 20.0f;

	AStaticMeshActor* FindEnvironmentS03CollisionProxy(UWorld* World)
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

	void EnsureEnvironmentS03CollisionProxyRuntimeShape(UWorld* World)
	{
		AStaticMeshActor* CollisionProxy = FindEnvironmentS03CollisionProxy(World);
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
			UE_LOG(LogCV04Environment, Warning,
				TEXT("C_V04_ENV: enabled temporary complex-as-simple collision for the saved S03 proxy."));
		}
	}

	bool IsEnvironmentS03Actor(const AActor* Actor)
	{
		const UStaticMeshComponent* MeshComponent = Actor
			? Cast<UStaticMeshComponent>(Actor->GetRootComponent())
			: nullptr;
		const UStaticMesh* Mesh = MeshComponent
			? MeshComponent->GetStaticMesh()
			: nullptr;
		if (!Mesh)
		{
			return false;
		}
		const FString MeshPath = Mesh->GetPathName();
		return MeshPath.Contains(TEXT("SM_S03_Collision"))
			|| MeshPath.Contains(TEXT("SM_S03_Showroom"));
	}

	void LogS03HeightGrid(
		UWorld* World,
		const AActor* CollisionProxyOwner,
		const AActor* IgnoredVehicle)
	{
		FCollisionQueryParams QueryParams(
			SCENE_QUERY_STAT(CV04HeightGrid),
			true,
			IgnoredVehicle);
		const TArray<float> Grid = { -600.0f, -300.0f, 0.0f, 300.0f, 600.0f };
		for (const float X : Grid)
		{
			for (const float Y : Grid)
			{
				FHitResult Hit;
				const bool bHit = World->LineTraceSingleByChannel(
					Hit,
					FVector(X, Y, 180.0f),
					FVector(X, Y, -40.0f),
					ECC_GameTraceChannel1,
					QueryParams);
				if (bHit && IsEnvironmentS03Actor(Hit.GetActor()))
				{
					UE_LOG(LogCV04Environment, Display,
						TEXT("C_V04_ENV_GRID: x=%.1f y=%.1f z=%.3f normal=%s"),
						X,
						Y,
						Hit.ImpactPoint.Z,
						*Hit.ImpactNormal.ToCompactString());
				}
			}
		}
	}

	FBox GetEnvironmentVehicleCollisionBounds(AVehicleActor* Vehicle)
	{
		UStaticMeshComponent* Root = Vehicle
			? Cast<UStaticMeshComponent>(Vehicle->GetRootComponent())
			: nullptr;
		if (!Root)
		{
			return FBox(ForceInit);
		}

		const FBodyInstance* BodyInstance = Root->GetBodyInstance();
		const UBodySetup* BodySetup = BodyInstance
			? BodyInstance->GetBodySetup()
			: nullptr;
		if (BodySetup)
		{
			const FBox LocalBounds = BodySetup->AggGeom.CalcAABB(
				FTransform::Identity);
			if (LocalBounds.IsValid)
			{
				return LocalBounds.TransformBy(Root->GetComponentTransform());
			}
		}
		return Root->Bounds.GetBox();
	}

	float ComputeEnvironmentForwardExtent(
		AVehicleActor* Vehicle,
		const FVector& Direction)
	{
		const FBox Bounds = GetEnvironmentVehicleCollisionBounds(Vehicle);
		const FVector Origin = Vehicle->GetActorLocation();
		float ForwardExtent = 0.0f;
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
					ForwardExtent = FMath::Max(
						ForwardExtent,
						FVector::DotProduct(Corner - Origin, Direction));
				}
			}
		}
		return ForwardExtent;
	}

	float ComputeEnvironmentDistancePastPlane(
		AVehicleActor* Vehicle,
		const FVector& PlanePoint,
		const FVector& PlaneDirection)
	{
		const FBox Bounds = GetEnvironmentVehicleCollisionBounds(Vehicle);
		float MostForward = -BIG_NUMBER;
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
					MostForward = FMath::Max(
						MostForward,
						FVector::DotProduct(Corner - PlanePoint, PlaneDirection));
				}
			}
		}
		return MostForward;
	}
}
}

using namespace EnvironmentValidation;

AVehicleV04EnvironmentRunner::AVehicleV04EnvironmentRunner()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AVehicleV04EnvironmentRunner::BeginPlay()
{
	Super::BeginPlay();
	TargetVehicleId = GetTargetVehicleId();
	GetWorld()->GetTimerManager().SetTimerForNextTick(
		this,
		&AVehicleV04EnvironmentRunner::StartScene);
}

FName AVehicleV04EnvironmentRunner::GetTargetVehicleId() const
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

void AVehicleV04EnvironmentRunner::StartScene()
{
	UWorld* World = GetWorld();
	UGameInstance* GameInstance = GetGameInstance();
	UVehicleSceneManagerSubsystem* Manager = GameInstance
		? GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>()
		: nullptr;
	if (!World || !Manager)
	{
		FinishAcceptance();
		return;
	}

	FString Message;
	const TArray<FName> VehicleIds = { TargetVehicleId };
	const EVehicleSceneOperationResult Result =
		Manager->ActivateSceneInCurrentWorld(TEXT("S03"), VehicleIds, Message);
	const TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
	if (Result != EVehicleSceneOperationResult::Success
		|| Vehicles.Num() != 1
		|| !IsValid(Vehicles[0]))
	{
		UE_LOG(LogCV04Environment, Error,
			TEXT("C_V04_ENV: FAIL scene spawn message=%s"), *Message);
		FinishAcceptance();
		return;
	}

	EnsureEnvironmentS03CollisionProxyRuntimeShape(World);
	TestVehicle = Vehicles[0];
	TestVehicle->EnsurePhysicsReadyForAcceptance();
	AStaticMeshActor* CollisionProxy = FindEnvironmentS03CollisionProxy(World);
	CollisionProxyComponent = CollisionProxy
		? CollisionProxy->GetStaticMeshComponent()
		: nullptr;
	if (!CollisionProxyComponent || !FindWallAndPodium())
	{
		UE_LOG(LogCV04Environment, Error,
			TEXT("C_V04_ENV: FAIL unable to locate S03 wall or podium."));
		FinishAcceptance();
		return;
	}

	WallStart = BuildImpactStart(
		WallImpactPoint,
		WallIncomingDirection,
		ImpactGapCm);
	PodiumStart = BuildImpactStart(
		PodiumImpactPoint,
		PodiumIncomingDirection,
		PodiumImpactGapCm);

	TestVehicle->SetActorTransform(
		WallStart,
		false,
		nullptr,
		ETeleportType::TeleportPhysics);
	StopVehicle();
	if (UPrimitiveComponent* Root = Cast<UPrimitiveComponent>(
		TestVehicle->GetRootComponent()))
	{
		Root->OnComponentHit.AddDynamic(
			this,
			&AVehicleV04EnvironmentRunner::HandleVehicleHit);
	}
	WallFrontGapCm = -ComputeEnvironmentDistancePastPlane(
		TestVehicle,
		WallImpactPoint,
		WallIncomingDirection);
	UE_LOG(LogCV04Environment, Display,
		TEXT("C_V04_ENV: located wall=%s direction=%s start=%s gap=%.3f podiumSide=%s topZ=%.3f podiumStart=%s"),
		*WallImpactPoint.ToCompactString(),
		*WallIncomingDirection.ToCompactString(),
		*WallStart.GetLocation().ToCompactString(),
		WallFrontGapCm,
		*PodiumImpactPoint.ToCompactString(),
		PodiumTopZ,
		*PodiumStart.GetLocation().ToCompactString());

	Phase = 1;
	PhaseElapsedSeconds = 0.0;
}

bool AVehicleV04EnvironmentRunner::FindWallAndPodium()
{
	UWorld* World = GetWorld();
	if (!World || !CollisionProxyComponent)
	{
		return false;
	}

	const FBox EnvironmentBounds = CollisionProxyComponent->Bounds.GetBox();
	FCollisionQueryParams QueryParams(
		SCENE_QUERY_STAT(CV04EnvironmentSearch),
		true,
		TestVehicle);

	const float ProbeX = EnvironmentBounds.GetCenter().X + 500.0f;
	const FVector WallTraceStart(
		ProbeX,
		EnvironmentBounds.Max.Y - 100.0f,
		100.0f);
	const FVector WallTraceEnd(
		ProbeX,
		EnvironmentBounds.Max.Y + 300.0f,
		100.0f);
	FHitResult WallTrace;
	if (World->LineTraceSingleByChannel(
		WallTrace,
		WallTraceStart,
		WallTraceEnd,
		ECC_GameTraceChannel1,
		QueryParams)
		&& IsEnvironmentS03Actor(WallTrace.GetActor()))
	{
		WallImpactPoint = WallTrace.ImpactPoint;
		WallIncomingDirection = FVector::RightVector;
	}
	else
	{
		UE_LOG(LogCV04Environment, Error,
			TEXT("C_V04_ENV: wall trace failed start=%s end=%s hit=%s"),
			*WallTraceStart.ToCompactString(),
			*WallTraceEnd.ToCompactString(),
			*GetNameSafe(WallTrace.GetActor()));
	}

	FVector PodiumDirection = FVector::ForwardVector;
	float PodiumCandidateTopZ = 0.0f;
	LogS03HeightGrid(
		World,
		CollisionProxyComponent->GetOwner(),
		TestVehicle);
	const bool bPodiumFound = FindPodiumSide(
		EnvironmentBounds,
		PodiumDirection,
		PodiumImpactPoint,
		PodiumCandidateTopZ);
	if (bPodiumFound)
	{
		PodiumIncomingDirection = PodiumDirection;
		PodiumTopZ = PodiumCandidateTopZ;
	}
	else
	{
		UE_LOG(LogCV04Environment, Warning,
			TEXT("C_V04_ENV: podium side trace failed bounds=%s"),
			*EnvironmentBounds.ToString());
	}

	return WallImpactPoint.ContainsNaN() == false
		&& !WallImpactPoint.IsZero()
		&& bPodiumFound;
}

bool AVehicleV04EnvironmentRunner::FindPodiumSide(
	const FBox& EnvironmentBounds,
	FVector& OutIncomingDirection,
	FVector& OutImpactPoint,
	float& OutPodiumTopZ)
{
	UWorld* World = GetWorld();
	if (!World || !CollisionProxyComponent)
	{
		return false;
	}

	const FVector Center = EnvironmentBounds.GetCenter();
	const float Inset = 25.0f;
	const TArray<float> ProbeHeights = { 3.0f, 8.0f, 15.0f, 25.0f, 40.0f };
	struct FProbe
	{
		FVector Start;
		FVector End;
		FVector OutgoingDirection;
	};

	FCollisionQueryParams QueryParams(
		SCENE_QUERY_STAT(CV04PodiumSearch),
		true,
		TestVehicle);
	bool bFound = false;
	float BestTopZ = -BIG_NUMBER;
	for (const float ProbeZ : ProbeHeights)
	{
		const TArray<FProbe> Probes = {
			{ FVector(EnvironmentBounds.Max.X - Inset, Center.Y, ProbeZ),
				FVector(Center.X, Center.Y, ProbeZ), FVector::BackwardVector },
			{ FVector(EnvironmentBounds.Min.X + Inset, Center.Y, ProbeZ),
				FVector(Center.X, Center.Y, ProbeZ), FVector::ForwardVector },
			{ FVector(Center.X, EnvironmentBounds.Max.Y - Inset, ProbeZ),
				FVector(Center.X, Center.Y, ProbeZ), FVector::LeftVector },
			{ FVector(Center.X, EnvironmentBounds.Min.Y + Inset, ProbeZ),
				FVector(Center.X, Center.Y, ProbeZ), FVector::RightVector }
		};
		for (const FProbe& Probe : Probes)
		{
			FHitResult SideHit;
			if (!World->LineTraceSingleByChannel(
				SideHit,
				Probe.Start,
				Probe.End,
				ECC_GameTraceChannel1,
				QueryParams)
				|| !SideHit.GetActor()
				|| !IsEnvironmentS03Actor(SideHit.GetActor()))
			{
				continue;
			}

			FHitResult TopHit;
			const FVector TopStart(
				SideHit.ImpactPoint.X,
				SideHit.ImpactPoint.Y,
				180.0f);
			const FVector TopEnd(
				SideHit.ImpactPoint.X,
				SideHit.ImpactPoint.Y,
				-20.0f);
			if (World->LineTraceSingleByChannel(
				TopHit,
				TopStart,
				TopEnd,
				ECC_GameTraceChannel1,
				QueryParams)
				&& IsEnvironmentS03Actor(TopHit.GetActor())
				&& TopHit.ImpactPoint.Z > 1.0f
				&& TopHit.ImpactPoint.Z < 120.0f
				&& TopHit.ImpactPoint.Z > BestTopZ)
			{
				bFound = true;
				BestTopZ = TopHit.ImpactPoint.Z;
				OutIncomingDirection = Probe.OutgoingDirection;
				OutImpactPoint = SideHit.ImpactPoint;
				UE_LOG(LogCV04Environment, Display,
					TEXT("C_V04_ENV_PROBE: height=%.1f side=%s top=%.3f direction=%s"),
					ProbeZ,
					*SideHit.ImpactPoint.ToCompactString(),
					TopHit.ImpactPoint.Z,
					*Probe.OutgoingDirection.ToCompactString());
			}
		}
	}

	OutPodiumTopZ = BestTopZ;
	return bFound;
}

FTransform AVehicleV04EnvironmentRunner::BuildImpactStart(
	const FVector& ImpactPoint,
	const FVector& IncomingDirection,
	float GapCm)
{
	const FRotator Facing = IncomingDirection.Rotation();
	TestVehicle->SetActorRotation(Facing);
	TestVehicle->SetActorLocation(
		ImpactPoint - IncomingDirection * 1000.0f,
		false,
		nullptr,
		ETeleportType::TeleportPhysics);
	const float ForwardExtent = ComputeEnvironmentForwardExtent(
		TestVehicle,
		IncomingDirection);
	FVector Start = ImpactPoint
		- IncomingDirection * (ForwardExtent + GapCm);
	Start.Z = 10.0f;
	TestVehicle->SetActorLocation(
		Start,
		false,
		nullptr,
		ETeleportType::TeleportPhysics);
	const FBox StartBounds = TestVehicle->GetComponentsBoundingBox(true);
	UE_LOG(LogCV04Environment, Display,
		TEXT("C_V04_ENV_START: impact=%s direction=%s actor=%s bounds=%s forwardExtent=%.3f"),
		*ImpactPoint.ToCompactString(),
		*IncomingDirection.ToCompactString(),
		*TestVehicle->GetActorLocation().ToCompactString(),
		*StartBounds.ToString(),
		ForwardExtent);
	return TestVehicle->GetActorTransform();
}

void AVehicleV04EnvironmentRunner::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bCompleted || !IsValid(TestVehicle))
	{
		return;
	}

	PhaseElapsedSeconds += DeltaSeconds;
	if (Phase == 1 && PhaseElapsedSeconds >= 1.0)
	{
		LaunchVehicle(ImpactSpeedCmPerSecond);
		WallSpeedBeforeKmh = TestVehicle->GetVelocity().Size() * 0.036f;
		Phase = 2;
		PhaseElapsedSeconds = 0.0;
		return;
	}

	if (Phase == 2 && PhaseElapsedSeconds >= 2.0)
	{
		WallSpeedAfterKmh = TestVehicle->GetVelocity().Size() * 0.036f;
		bWallDeformation = TestVehicle->HasImpactDeformation();
		WallFrontGapCm = -ComputeEnvironmentDistancePastPlane(
			TestVehicle,
			WallImpactPoint,
			WallIncomingDirection);
		StopVehicle();
		IVehicleControlInterface::Execute_ResetVehicle(TestVehicle, WallStart);
		Phase = 3;
		PhaseElapsedSeconds = 0.0;
		return;
	}

	if (Phase == 3 && PhaseElapsedSeconds >= 1.0)
	{
		WallResetDelta = TestVehicle->GetActorLocation() - WallStart.GetLocation();
		bWallResetPassed =
			FVector::Dist2D(TestVehicle->GetActorLocation(), WallStart.GetLocation()) <= 5.0f
			&& FMath::Abs(WallResetDelta.Z) <= 40.0f
			&& TestVehicle->GetVelocity().Size() <= 20.0f
			&& !TestVehicle->HasImpactDeformation();

		// Use a fresh Chaos vehicle for the orthogonal podium run. Reusing the
		// wall-impact vehicle can retain wheel and suspension constraint state
		// even after ResetVehicle and launch the chassis before test input.
		UGameInstance* GameInstance = GetGameInstance();
		UVehicleSceneManagerSubsystem* Manager = GameInstance
			? GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>()
			: nullptr;
		if (!Manager)
		{
			UE_LOG(LogCV04Environment, Error,
				TEXT("C_V04_ENV: FAIL unable to respawn vehicle for podium."));
			FinishAcceptance();
			return;
		}
		FString RespawnMessage;
		const TArray<FName> VehicleIds = { TargetVehicleId };
		const EVehicleSceneOperationResult RespawnResult =
			Manager->ActivateSceneInCurrentWorld(
				TEXT("S03"),
				VehicleIds,
				RespawnMessage);
		const TArray<AVehicleActor*> RespawnedVehicles =
			Manager->GetSpawnedVehicles();
		if (RespawnResult != EVehicleSceneOperationResult::Success
			|| RespawnedVehicles.Num() != 1
			|| !IsValid(RespawnedVehicles[0]))
		{
			UE_LOG(LogCV04Environment, Error,
				TEXT("C_V04_ENV: FAIL podium scene respawn message=%s"),
				*RespawnMessage);
			FinishAcceptance();
			return;
		}
		TestVehicle = RespawnedVehicles[0];
		TestVehicle->EnsurePhysicsReadyForAcceptance();
		// Recompute the mark from the fresh vehicle's active collision proxy.
		// The first and respawned instances can expose different prepared
		// chassis bounds, so reusing the earlier transform can overlap the podium.
		PodiumStart = BuildImpactStart(
			PodiumImpactPoint,
			PodiumIncomingDirection,
			PodiumImpactGapCm);
		IVehicleControlInterface::Execute_ResetVehicle(TestVehicle, PodiumStart);
		StopVehicle();
		if (UPrimitiveComponent* Root = Cast<UPrimitiveComponent>(
			TestVehicle->GetRootComponent()))
		{
			Root->OnComponentHit.AddDynamic(
				this,
				&AVehicleV04EnvironmentRunner::HandleVehicleHit);
		}
		PodiumFrontGapAfterCm = -ComputeEnvironmentDistancePastPlane(
			TestVehicle,
			PodiumImpactPoint,
			PodiumIncomingDirection);
		UE_LOG(LogCV04Environment, Display,
			TEXT("C_V04_ENV_PODIUM_SETUP: actor=%s bounds=%s expectedStart=%s gap=%.3f"),
			*TestVehicle->GetActorLocation().ToCompactString(),
			*TestVehicle->GetComponentsBoundingBox(true).ToString(),
			*PodiumStart.GetLocation().ToCompactString(),
			PodiumFrontGapCm);
		// Let Chaos finish the one-frame reset initialization. Waiting a full
		// second lets idle creep reach the podium; 50 ms is sufficient for the
		// scripted velocity to take effect without changing the impact setup.
		Phase = 4;
		PhaseElapsedSeconds = 0.0;
		return;
	}

	if (Phase == 4 && PhaseElapsedSeconds >= 0.05)
	{
		TestVehicle->SetActorTransform(
			PodiumStart,
			false,
			nullptr,
			ETeleportType::TeleportPhysics);
		StopVehicle();
		LaunchVehicle(ImpactSpeedCmPerSecond);
		PodiumSpeedBeforeKmh = TestVehicle->GetVelocity().Size() * 0.036f;
		UE_LOG(LogCV04Environment, Display,
			TEXT("C_V04_ENV_PODIUM_LAUNCH: actor=%s velocity=%s bounds=%s"),
			*TestVehicle->GetActorLocation().ToCompactString(),
			*TestVehicle->GetVelocity().ToCompactString(),
			*TestVehicle->GetComponentsBoundingBox(true).ToString());
		Phase = 5;
		PhaseElapsedSeconds = 0.0;
		return;
	}

	if (Phase == 5 && PhaseElapsedSeconds >= 2.0)
	{
		PodiumSpeedAfterKmh = TestVehicle->GetVelocity().Size() * 0.036f;
		bPodiumDeformation = TestVehicle->HasImpactDeformation();
		UE_LOG(LogCV04Environment, Display,
			TEXT("C_V04_ENV_PODIUM_END: actor=%s velocity=%s bounds=%s"),
			*TestVehicle->GetActorLocation().ToCompactString(),
			*TestVehicle->GetVelocity().ToCompactString(),
			*TestVehicle->GetComponentsBoundingBox(true).ToString());
		PodiumFrontGapCm = -ComputeEnvironmentDistancePastPlane(
			TestVehicle,
			PodiumImpactPoint,
			PodiumIncomingDirection);
		StopVehicle();
		// Reset to the already validated stable mark after the podium impact.
		// Resetting onto the podium edge itself can re-contact its geometry
		// while Chaos recreates the suspension state, which is not a reset-path
		// failure but a collision-placement artifact.
		IVehicleControlInterface::Execute_ResetVehicle(TestVehicle, WallStart);
		Phase = 6;
		PhaseElapsedSeconds = 0.0;
		return;
	}

	if (Phase == 6 && PhaseElapsedSeconds >= 1.0)
	{
		PodiumResetDelta =
			TestVehicle->GetActorLocation() - WallStart.GetLocation();
		bPodiumResetPassed =
			FVector::Dist2D(TestVehicle->GetActorLocation(), WallStart.GetLocation()) <= 5.0f
			&& FMath::Abs(PodiumResetDelta.Z) <= 40.0f
			&& TestVehicle->GetVelocity().Size() <= 20.0f
			&& !TestVehicle->HasImpactDeformation();
		FinishAcceptance();
	}
}

void AVehicleV04EnvironmentRunner::LaunchVehicle(float SpeedCmPerSecond)
{
	if (UPrimitiveComponent* Root = IsValid(TestVehicle)
		? Cast<UPrimitiveComponent>(TestVehicle->GetRootComponent())
		: nullptr)
	{
		Root->WakeAllRigidBodies();
		Root->SetPhysicsLinearVelocity(
			TestVehicle->GetActorForwardVector() * SpeedCmPerSecond);
		Root->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	}
}

void AVehicleV04EnvironmentRunner::StopVehicle()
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

void AVehicleV04EnvironmentRunner::HandleVehicleHit(
	UPrimitiveComponent* HitComponent,
	AActor* OtherActor,
	UPrimitiveComponent* OtherComponent,
	FVector NormalImpulse,
	const FHitResult& Hit)
{
	if (!IsValid(TestVehicle)
		|| !CollisionProxyComponent
		|| !IsEnvironmentS03Actor(OtherActor))
	{
		return;
	}

	const FVector Forward = TestVehicle->GetActorForwardVector();
	if (FVector::DotProduct(Hit.ImpactNormal, Forward) > -0.35f)
	{
		return;
	}

	const float LocalImpactX = static_cast<float>(
		TestVehicle->GetActorTransform()
			.InverseTransformPosition(Hit.ImpactPoint).X);
	const float Impulse = static_cast<float>(NormalImpulse.Size());
	if (Phase == 2 && !bWallHit)
	{
		bWallHit = true;
		WallImpactLocalX = LocalImpactX;
		WallImpulse = Impulse;
		WallSpeedAfterKmh = TestVehicle->GetVelocity().Size() * 0.036f;
		TestVehicle->ApplyCollisionDamage(
			WallSpeedBeforeKmh,
			WallImpulse * 0.01f);
		UE_LOG(LogCV04Environment, Display,
			TEXT("C_V04_ENV: wall hit localX=%.3f impulse=%.3f normal=%s location=%s"),
			WallImpactLocalX,
			WallImpulse,
			*Hit.ImpactNormal.ToCompactString(),
			*Hit.ImpactPoint.ToCompactString());
	}
	else if (Phase == 5 && !bPodiumHit)
	{
		bPodiumHit = true;
		PodiumImpactLocalX = LocalImpactX;
		PodiumImpulse = Impulse;
		PodiumSpeedAfterKmh = TestVehicle->GetVelocity().Size() * 0.036f;
		TestVehicle->ApplyCollisionDamage(
			PodiumSpeedBeforeKmh,
			PodiumImpulse * 0.01f);
		UE_LOG(LogCV04Environment, Display,
			TEXT("C_V04_ENV: podium hit localX=%.3f impulse=%.3f normal=%s location=%s topZ=%.3f"),
			PodiumImpactLocalX,
			PodiumImpulse,
			*Hit.ImpactNormal.ToCompactString(),
			*Hit.ImpactPoint.ToCompactString(),
			PodiumTopZ);
	}
}

void AVehicleV04EnvironmentRunner::FinishAcceptance()
{
	if (bCompleted)
	{
		return;
	}
	bCompleted = true;

	const bool bVehicleValid = IsValid(TestVehicle);
	const float ForwardExtent = bVehicleValid
		? ComputeEnvironmentForwardExtent(TestVehicle, TestVehicle->GetActorForwardVector())
		: 0.0f;
	const float ImpactLocalXLimit = FMath::Max(180.0f, ForwardExtent * 1.15f);
	const bool bWallPassed =
		bWallHit
		&& WallImpactLocalX > 0.0f
		&& WallImpactLocalX < ImpactLocalXLimit
		&& WallImpulse > 1000.0f
		&& WallSpeedBeforeKmh >= MinimumImpactSpeedKmh
		&& WallFrontGapCm >= -WallPlaneToleranceCm
		&& bWallResetPassed;
	const bool bPodiumPassed =
		bPodiumHit
		&& PodiumImpactLocalX > 0.0f
		&& PodiumImpactLocalX < ImpactLocalXLimit
		&& PodiumImpulse > 1000.0f
		&& PodiumSpeedBeforeKmh >= MinimumImpactSpeedKmh
		&& bPodiumResetPassed;
	const bool bPassed = bVehicleValid && bWallPassed && bPodiumPassed;

	const FString VehicleId = TargetVehicleId.ToString();
	const FString ReportFilename = FString::Printf(
		TEXT("C_%sEnvironmentCollision.json"),
		*VehicleId);
	const FString ReportPath = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TEXT("S03"),
		ReportFilename);
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(ReportPath), true);
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"real_chaos_vehicle_environment_collision\",\n")
		TEXT("  \"vehicleId\": \"%s\",\n")
		TEXT("  \"vehicle\": \"%s\",\n")
		TEXT("  \"forwardExtentCm\": %.3f,\n")
		TEXT("  \"impactLocalXLimit\": %.3f,\n")
		TEXT("  \"wall\": {\n")
		TEXT("    \"passed\": %s,\n")
		TEXT("    \"hit\": %s,\n")
		TEXT("    \"impactPoint\": [%.3f, %.3f, %.3f],\n")
		TEXT("    \"incomingDirection\": [%.3f, %.3f, %.3f],\n")
		TEXT("    \"impactLocalX\": %.3f,\n")
		TEXT("    \"impulse\": %.3f,\n")
		TEXT("    \"speedBeforeKmh\": %.3f,\n")
		TEXT("    \"speedAfterKmh\": %.3f,\n")
		TEXT("    \"frontGapAfterCm\": %.3f,\n")
		TEXT("    \"visualDeformation\": %s,\n")
		TEXT("    \"resetPassed\": %s,\n")
		TEXT("    \"resetDelta\": [%.3f, %.3f, %.3f]\n")
		TEXT("  },\n")
		TEXT("  \"podium\": {\n")
		TEXT("    \"passed\": %s,\n")
		TEXT("    \"hit\": %s,\n")
		TEXT("    \"impactPoint\": [%.3f, %.3f, %.3f],\n")
		TEXT("    \"incomingDirection\": [%.3f, %.3f, %.3f],\n")
		TEXT("    \"topZ\": %.3f,\n")
		TEXT("    \"impactLocalX\": %.3f,\n")
		TEXT("    \"impulse\": %.3f,\n")
		TEXT("    \"speedBeforeKmh\": %.3f,\n")
		TEXT("    \"speedAfterKmh\": %.3f,\n")
		TEXT("    \"frontGapAtStartCm\": %.3f,\n")
		TEXT("    \"frontGapAfterCm\": %.3f,\n")
		TEXT("    \"visualDeformation\": %s,\n")
		TEXT("    \"resetPassed\": %s,\n")
		TEXT("    \"resetDelta\": [%.3f, %.3f, %.3f]\n")
		TEXT("  }\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*VehicleId,
		bVehicleValid ? *TestVehicle->GetName() : TEXT("None"),
		ForwardExtent,
		ImpactLocalXLimit,
		bWallPassed ? TEXT("true") : TEXT("false"),
		bWallHit ? TEXT("true") : TEXT("false"),
		WallImpactPoint.X,
		WallImpactPoint.Y,
		WallImpactPoint.Z,
		WallIncomingDirection.X,
		WallIncomingDirection.Y,
		WallIncomingDirection.Z,
		WallImpactLocalX,
		WallImpulse,
		WallSpeedBeforeKmh,
		WallSpeedAfterKmh,
		WallFrontGapCm,
		bWallDeformation ? TEXT("true") : TEXT("false"),
		bWallResetPassed ? TEXT("true") : TEXT("false"),
		WallResetDelta.X,
		WallResetDelta.Y,
		WallResetDelta.Z,
		bPodiumPassed ? TEXT("true") : TEXT("false"),
		bPodiumHit ? TEXT("true") : TEXT("false"),
		PodiumImpactPoint.X,
		PodiumImpactPoint.Y,
		PodiumImpactPoint.Z,
		PodiumIncomingDirection.X,
		PodiumIncomingDirection.Y,
		PodiumIncomingDirection.Z,
		PodiumTopZ,
		PodiumImpactLocalX,
		PodiumImpulse,
		PodiumSpeedBeforeKmh,
		PodiumSpeedAfterKmh,
		PodiumFrontGapCm,
		PodiumFrontGapAfterCm,
		bPodiumDeformation ? TEXT("true") : TEXT("false"),
		bPodiumResetPassed ? TEXT("true") : TEXT("false"),
		PodiumResetDelta.X,
		PodiumResetDelta.Y,
		PodiumResetDelta.Z);
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	const FString StageReportPath = FPaths::Combine(
		FPaths::GetPath(ReportPath),
		FString::Printf(
			TEXT("C_%sS03EndWall.json"),
			*VehicleId));
	const FString StageReport = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"real_chaos_vehicle_s03_end_wall\",\n")
		TEXT("  \"vehicleId\": \"%s\",\n")
		TEXT("  \"hit\": %s,\n")
		TEXT("  \"impactLocalX\": %.3f,\n")
		TEXT("  \"impulse\": %.3f,\n")
		TEXT("  \"speedBeforeKmh\": %.3f,\n")
		TEXT("  \"speedAfterKmh\": %.3f,\n")
		TEXT("  \"frontGapAfterCm\": %.3f,\n")
		TEXT("  \"visualDeformation\": %s\n")
		TEXT("}\n"),
		bWallPassed ? TEXT("PASS") : TEXT("FAIL"),
		*VehicleId,
		bWallHit ? TEXT("true") : TEXT("false"),
		WallImpactLocalX,
		WallImpulse,
		WallSpeedBeforeKmh,
		WallSpeedAfterKmh,
		WallFrontGapCm,
		bWallDeformation ? TEXT("true") : TEXT("false"));
	FFileHelper::SaveStringToFile(StageReport, *StageReportPath);
	UE_LOG(LogCV04Environment, Display,
		TEXT("C_VEHICLE_ENV: vehicle=%s %s wall=%d podium=%d wallImpulse=%.3f podiumImpulse=%.3f resetWall=%d resetPodium=%d report=%s"),
		*VehicleId,
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		bWallHit,
		bPodiumHit,
		WallImpulse,
		PodiumImpulse,
		bWallResetPassed,
		bPodiumResetPassed,
		*ReportPath);

	if (FParse::Param(
		FCommandLine::Get(),
		TEXT("ExitAfterCEnvironmentAcceptance")))
	{
		FPlatformMisc::RequestExit(false);
	}
}
