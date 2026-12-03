#include "Verification/VehicleV04ParameterResponseRunner.h"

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
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "TimerManager.h"
#include "Vehicles/VehicleActor.h"
#include "Vehicles/VehicleChaosPhysicsComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogCV04ParameterResponse, Log, All);

namespace
{
	constexpr float StartZ = 20.0f;
	constexpr float StageSettleSeconds = 0.6;
	constexpr float ImpactImpulseNs = 180000.0f;
	constexpr float StraightLaunchSpeedCmPerSecond = 500.0f;
	constexpr float LateralLaunchSpeedCmPerSecond = 500.0f;

	bool IsS03EnvironmentActor(const AActor* Actor)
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
}

AVehicleV04ParameterResponseRunner::AVehicleV04ParameterResponseRunner()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AVehicleV04ParameterResponseRunner::BeginPlay()
{
	Super::BeginPlay();
	GetWorld()->GetTimerManager().SetTimerForNextTick(
		this,
		&AVehicleV04ParameterResponseRunner::StartScene);
}

void AVehicleV04ParameterResponseRunner::StartScene()
{
	UGameInstance* GameInstance = GetGameInstance();
	UVehicleSceneManagerSubsystem* Manager = GameInstance
		? GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>()
		: nullptr;
	UWorld* World = GetWorld();
	if (!World || !Manager)
	{
		FinishAcceptance();
		return;
	}

	FString Message;
	const TArray<FName> VehicleIds = { FName(TEXT("V04")) };
	const EVehicleSceneOperationResult Result =
		Manager->ActivateSceneInCurrentWorld(TEXT("S03"), VehicleIds, Message);
	const TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
	if (Result != EVehicleSceneOperationResult::Success
		|| Vehicles.Num() != 1
		|| !IsValid(Vehicles[0]))
	{
		UE_LOG(LogCV04ParameterResponse, Error,
			TEXT("C_V04_PARAMS: FAIL scene spawn message=%s"), *Message);
		FinishAcceptance();
		return;
	}

	TestVehicle = Vehicles[0];
	PrepareTestSpace();
	StartTransform = FTransform(
		FRotator::ZeroRotator,
		FVector(0.0f, 0.0f, StartZ));
	ResetAtStart();
	Stage = 1;
	StageElapsedSeconds = 0.0;
}

void AVehicleV04ParameterResponseRunner::PrepareTestSpace()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		if (IsS03EnvironmentActor(*It))
		{
			It->GetStaticMeshComponent()->SetCollisionEnabled(
				ECollisionEnabled::NoCollision);
		}
	}

	UStaticMesh* CubeMesh = LoadObject<UStaticMesh>(
		nullptr,
		TEXT("/Engine/BasicShapes/Cube.Cube"));
	FActorSpawnParameters SpawnParameters;
	SpawnParameters.SpawnCollisionHandlingOverride =
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	TestFloor = World->SpawnActor<AStaticMeshActor>(
		FVector(0.0f, 0.0f, -10.0f),
		FRotator::ZeroRotator,
		SpawnParameters);
	if (!TestFloor)
	{
		return;
	}

	UStaticMeshComponent* FloorComponent = TestFloor->GetStaticMeshComponent();
	FloorComponent->SetMobility(EComponentMobility::Movable);
	FloorComponent->SetStaticMesh(CubeMesh);
	FloorComponent->SetWorldScale3D(FVector(60.0f, 60.0f, 0.2f));
	FloorComponent->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	FloorComponent->SetCollisionResponseToAllChannels(ECR_Block);
	FloorComponent->SetCollisionProfileName(TEXT("BlockAll"));
	FloorComponent->RecreatePhysicsState();
}

void AVehicleV04ParameterResponseRunner::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bCompleted || !IsValid(TestVehicle))
	{
		return;
	}

	StageElapsedSeconds += DeltaSeconds;
	if (Stage == 1)
	{
		const UVehicleChaosPhysicsComponent* Chaos = Cast<
			UVehicleChaosPhysicsComponent>(
				TestVehicle->GetVehiclePhysicsComponent());
		if (StageElapsedSeconds >= 2.5f && Chaos && Chaos->HasValidPhysicsState())
		{
			PrepareStage(2);
		}
		else if (StageElapsedSeconds > 10.0f)
		{
			FinishAcceptance();
		}
		return;
	}

	UPrimitiveComponent* Root = Cast<UPrimitiveComponent>(
		TestVehicle->GetRootComponent());
	if (!Root)
	{
		FinishAcceptance();
		return;
	}

	if (Stage == 2 || Stage == 3)
	{
		if (!bActionStarted && StageElapsedSeconds >= StageSettleSeconds)
		{
			Root->SetPhysicsLinearVelocity(FVector::ZeroVector);
			Root->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
			Root->WakeAllRigidBodies();
			Root->AddImpulse(
				TestVehicle->GetActorForwardVector() * ImpactImpulseNs,
				NAME_None,
				false);
			bActionStarted = true;
			ActionElapsedSeconds = 0.0;
		}
		if (bActionStarted)
		{
			ActionElapsedSeconds += DeltaSeconds;
			if (ActionElapsedSeconds >= 0.25)
			{
				FVector PlanarVelocity = TestVehicle->GetVelocity();
				PlanarVelocity.Z = 0.0f;
				const float Speed = PlanarVelocity.Size() * 0.036f;
				if (Stage == 2)
				{
					MassLowSpeedKmh = Speed;
					PrepareStage(3);
				}
				else
				{
					MassHighSpeedKmh = Speed;
					PrepareStage(4);
				}
			}
		}
		return;
	}

	if (Stage == 4 || Stage == 5)
	{
		if (!bActionStarted && StageElapsedSeconds >= StageSettleSeconds)
		{
			SetDriveInput(0.7f, 0.0f, 0.0f);
			bActionStarted = true;
			ActionElapsedSeconds = 0.0;
		}
		if (bActionStarted)
		{
			ActionElapsedSeconds += DeltaSeconds;
			if (ActionElapsedSeconds >= 1.5)
			{
				const float Speed = ForwardSpeedKmh();
				if (Stage == 4)
				{
					TorqueLowSpeedKmh = Speed;
					PrepareStage(5);
				}
				else
				{
					TorqueHighSpeedKmh = Speed;
					PrepareStage(6);
				}
			}
		}
		return;
	}

	if (Stage == 6 || Stage == 7)
	{
		if (!bActionStarted && StageElapsedSeconds >= StageSettleSeconds)
		{
			Root->SetPhysicsLinearVelocity(
				TestVehicle->GetActorForwardVector()
					* StraightLaunchSpeedCmPerSecond);
			Root->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
			SetDriveInput(0.0f, 1.0f, 0.0f);
			bActionStarted = true;
			ActionElapsedSeconds = 0.0;
		}
		if (bActionStarted)
		{
			ActionElapsedSeconds += DeltaSeconds;
			if (ActionElapsedSeconds >= 1.1)
			{
				const float Speed = FMath::Abs(ForwardSpeedKmh());
				if (Stage == 6)
				{
					BrakeLowSpeedKmh = Speed;
					PrepareStage(7);
				}
				else
				{
					BrakeHighSpeedKmh = Speed;
					PrepareStage(8);
				}
			}
		}
		return;
	}

	if (Stage == 8 || Stage == 9)
	{
		if (!bActionStarted && StageElapsedSeconds >= StageSettleSeconds)
		{
			Root->SetPhysicsLinearVelocity(
				TestVehicle->GetActorRightVector()
					* LateralLaunchSpeedCmPerSecond);
			Root->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
			bActionStarted = true;
			ActionElapsedSeconds = 0.0;
		}
		if (bActionStarted)
		{
			ActionElapsedSeconds += DeltaSeconds;
			if (ActionElapsedSeconds >= 0.8)
			{
				const float Speed = FMath::Abs(LateralSpeedKmh());
				if (Stage == 8)
				{
					FrictionLowSlideKmh = Speed;
					PrepareStage(9);
				}
				else
				{
					FrictionHighSlideKmh = Speed;
					PrepareStage(10);
				}
			}
		}
		return;
	}

	if (Stage == 10 || Stage == 11)
	{
		if (!bActionStarted && StageElapsedSeconds >= StageSettleSeconds)
		{
			TestVehicle->SetActorLocation(
				StartTransform.GetLocation() + FVector(0.0f, 0.0f, 100.0f),
				false,
				nullptr,
				ETeleportType::TeleportPhysics);
			Root->SetPhysicsLinearVelocity(FVector::ZeroVector);
			Root->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
			MinVehicleZAfterDrop = TestVehicle->GetActorLocation().Z;
			bActionStarted = true;
			ActionElapsedSeconds = 0.0;
		}
		if (bActionStarted)
		{
			ActionElapsedSeconds += DeltaSeconds;
			MinVehicleZAfterDrop = FMath::Min(
				MinVehicleZAfterDrop,
				static_cast<float>(TestVehicle->GetActorLocation().Z));
			if (ActionElapsedSeconds >= 1.5)
			{
				if (Stage == 10)
				{
					SuspensionLowMinZ = MinVehicleZAfterDrop;
					SuspensionLowFinalZ = TestVehicle->GetActorLocation().Z;
					PrepareStage(11);
				}
				else
				{
					SuspensionHighMinZ = MinVehicleZAfterDrop;
					SuspensionHighFinalZ = TestVehicle->GetActorLocation().Z;
					PrepareStage(12);
				}
			}
		}
		return;
	}

	if (Stage == 12)
	{
		FinishAcceptance();
	}
}

void AVehicleV04ParameterResponseRunner::PrepareStage(int32 NewStage)
{
	Stage = NewStage;
	StageElapsedSeconds = 0.0;
	ActionElapsedSeconds = -1.0;
	bActionStarted = false;
	SetDriveInput(0.0f, 0.0f, 0.0f);
	ResetAtStart();

	switch (NewStage)
	{
	case 2:
		SetParameter(TEXT("mass_kg"), 1400.0f);
		break;
	case 3:
		SetParameter(TEXT("mass_kg"), 2800.0f);
		break;
	case 4:
		SetParameter(TEXT("mass_kg"), 2700.0f);
		SetParameter(TEXT("max_engine_torque_nm"), 120.0f);
		break;
	case 5:
		SetParameter(TEXT("max_engine_torque_nm"), 900.0f);
		break;
	case 6:
		SetParameter(TEXT("max_engine_torque_nm"), 420.0f);
		SetParameter(TEXT("max_brake_torque_nm"), 10.0f);
		break;
	case 7:
		SetParameter(TEXT("max_brake_torque_nm"), 8000.0f);
		break;
	case 8:
		SetParameter(TEXT("max_brake_torque_nm"), 2200.0f);
		SetParameter(TEXT("tire_friction_front"), 0.15f);
		SetParameter(TEXT("tire_friction_rear"), 0.15f);
		break;
	case 9:
		SetParameter(TEXT("tire_friction_front"), 3.0f);
		SetParameter(TEXT("tire_friction_rear"), 3.0f);
		break;
	case 10:
		SetParameter(TEXT("tire_friction_front"), 1.8f);
		SetParameter(TEXT("tire_friction_rear"), 1.8f);
		SetParameter(TEXT("suspension_stiffness_front"), 100.0f);
		SetParameter(TEXT("suspension_stiffness_rear"), 100.0f);
		SetParameter(TEXT("suspension_damping_front"), 0.15f);
		SetParameter(TEXT("suspension_damping_rear"), 0.15f);
		break;
	case 11:
		SetParameter(TEXT("suspension_stiffness_front"), 1000.0f);
		SetParameter(TEXT("suspension_stiffness_rear"), 1000.0f);
		SetParameter(TEXT("suspension_damping_front"), 0.9f);
		SetParameter(TEXT("suspension_damping_rear"), 0.9f);
		break;
	default:
		break;
	}
}

void AVehicleV04ParameterResponseRunner::ResetAtStart()
{
	if (!IsValid(TestVehicle))
	{
		return;
	}
	IVehicleControlInterface::Execute_ResetVehicle(TestVehicle, StartTransform);
	if (UPrimitiveComponent* Root = Cast<UPrimitiveComponent>(
		TestVehicle->GetRootComponent()))
	{
		Root->SetPhysicsLinearVelocity(FVector::ZeroVector);
		Root->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
		Root->WakeAllRigidBodies();
	}
}

void AVehicleV04ParameterResponseRunner::SetDriveInput(
	float Throttle,
	float Brake,
	float Steering)
{
	IVehicleControlInterface::Execute_SetDriveInput(
		TestVehicle,
		Throttle,
		Brake,
		Steering,
		false);
}

void AVehicleV04ParameterResponseRunner::SetParameter(
	FName ParameterId,
	float Value)
{
	IVehicleControlInterface::Execute_SetPhysicsParameter(
		TestVehicle,
		ParameterId,
		Value);
}

float AVehicleV04ParameterResponseRunner::ForwardSpeedKmh() const
{
	FVector Forward = TestVehicle->GetActorForwardVector();
	Forward.Z = 0.0f;
	Forward.Normalize();
	return FVector::DotProduct(TestVehicle->GetVelocity(), Forward) * 0.036f;
}

float AVehicleV04ParameterResponseRunner::LateralSpeedKmh() const
{
	FVector Right = TestVehicle->GetActorRightVector();
	Right.Z = 0.0f;
	Right.Normalize();
	return FVector::DotProduct(TestVehicle->GetVelocity(), Right) * 0.036f;
}

void AVehicleV04ParameterResponseRunner::FinishAcceptance()
{
	if (bCompleted)
	{
		return;
	}
	bCompleted = true;

	const bool bMassPassed =
		MassLowSpeedKmh > MassHighSpeedKmh * 1.35f
		&& MassLowSpeedKmh - MassHighSpeedKmh > 0.75f;
	const bool bTorquePassed =
		TorqueHighSpeedKmh > TorqueLowSpeedKmh + 1.0f;
	const bool bBrakePassed =
		BrakeLowSpeedKmh > BrakeHighSpeedKmh + 1.0f;
	const bool bFrictionPassed =
		FrictionLowSlideKmh > FrictionHighSlideKmh + 0.25f;
	const bool bSuspensionPassed =
		FMath::Abs(SuspensionLowMinZ - SuspensionHighMinZ) >= 0.5f
		|| FMath::Abs(
			SuspensionLowFinalZ - SuspensionHighFinalZ) >= 0.5f;
	const bool bPassed =
		bMassPassed
		&& bTorquePassed
		&& bBrakePassed
		&& bFrictionPassed
		&& bSuspensionPassed;

	const FString ReportPath = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TEXT("Physics"),
		TEXT("C_V04ParameterBehavior.json"));
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(ReportPath), true);
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"real_v04_parameter_behavior\",\n")
		TEXT("  \"mass\": {\"passed\": %s, \"low1400ImpulseSpeedKmh\": %.3f, \"high2800ImpulseSpeedKmh\": %.3f},\n")
		TEXT("  \"torque\": {\"passed\": %s, \"low120SpeedKmh\": %.3f, \"high900SpeedKmh\": %.3f},\n")
		TEXT("  \"brake\": {\"passed\": %s, \"low10RemainingKmh\": %.3f, \"high8000RemainingKmh\": %.3f},\n")
		TEXT("  \"friction\": {\"passed\": %s, \"low015LateralRemainingKmh\": %.3f, \"high30LateralRemainingKmh\": %.3f},\n")
		TEXT("  \"suspension\": {\"passed\": %s, \"lowMinZ\": %.3f, \"lowFinalZ\": %.3f, \"highMinZ\": %.3f, \"highFinalZ\": %.3f}\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		bMassPassed ? TEXT("true") : TEXT("false"),
		MassLowSpeedKmh,
		MassHighSpeedKmh,
		bTorquePassed ? TEXT("true") : TEXT("false"),
		TorqueLowSpeedKmh,
		TorqueHighSpeedKmh,
		bBrakePassed ? TEXT("true") : TEXT("false"),
		BrakeLowSpeedKmh,
		BrakeHighSpeedKmh,
		bFrictionPassed ? TEXT("true") : TEXT("false"),
		FrictionLowSlideKmh,
		FrictionHighSlideKmh,
		bSuspensionPassed ? TEXT("true") : TEXT("false"),
		SuspensionLowMinZ,
		SuspensionLowFinalZ,
		SuspensionHighMinZ,
		SuspensionHighFinalZ);
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogCV04ParameterResponse, Display,
		TEXT("C_V04_PARAMS: %s mass=%d torque=%d brake=%d friction=%d suspension=%d report=%s"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		bMassPassed,
		bTorquePassed,
		bBrakePassed,
		bFrictionPassed,
		bSuspensionPassed,
		*ReportPath);

	if (FParse::Param(
		FCommandLine::Get(),
		TEXT("ExitAfterCParameterAcceptance")))
	{
		FPlatformMisc::RequestExit(false);
	}
}
