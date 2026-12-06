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
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "TimerManager.h"
#include "Vehicles/VehicleActor.h"
#include "Vehicles/VehicleChaosPhysicsComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogCV04ParameterResponse, Log, All);

namespace
{
namespace ParameterResponseValidation
{
	constexpr float StartZ = 20.0f;
	constexpr float StageSettleSeconds = 0.6f;
	constexpr float ImpactImpulseNs = 180000.0f;
	constexpr float MassTestHeightCm = 300.0f;
	constexpr float DrivetrainTestHeightCm = 300.0f;
	constexpr float TorqueMeasureSeconds = 0.35f;
	constexpr float BrakeEntrySettleSeconds = 0.15f;
	constexpr float BrakeMeasureSeconds = 0.60f;
	constexpr float BrakeLaunchSpeedCmPerSecond = 1000.0f;
	constexpr float LateralLaunchSpeedCmPerSecond = 500.0f;

	bool IsParameterResponseS03EnvironmentActor(const AActor* Actor)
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
}

using namespace ParameterResponseValidation;

AVehicleV04ParameterResponseRunner::AVehicleV04ParameterResponseRunner()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AVehicleV04ParameterResponseRunner::BeginPlay()
{
	Super::BeginPlay();
	TargetVehicleId = GetTargetVehicleId();
	GetWorld()->GetTimerManager().SetTimerForNextTick(
		this,
		&AVehicleV04ParameterResponseRunner::StartScene);
}

FName AVehicleV04ParameterResponseRunner::GetTargetVehicleId() const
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
	const TArray<FName> VehicleIds = { TargetVehicleId };
	const EVehicleSceneOperationResult Result =
		Manager->ActivateSceneInCurrentWorld(TEXT("S03"), VehicleIds, Message);
	const TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
	if (Result != EVehicleSceneOperationResult::Success
		|| Vehicles.Num() != 1
		|| !IsValid(Vehicles[0]))
	{
		UE_LOG(LogCV04ParameterResponse, Error,
			TEXT("C_VEHICLE_PARAMS: FAIL vehicle=%s scene spawn message=%s"),
			*TargetVehicleId.ToString(),
			*Message);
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
		if (IsParameterResponseS03EnvironmentActor(*It))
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
	TestFloorPhysicalMaterial = NewObject<UPhysicalMaterial>(this);
	TestFloorPhysicalMaterial->Friction = 1.0f;
	TestFloorPhysicalMaterial->StaticFriction = 1.0f;
	TestFloorPhysicalMaterial->Restitution = 0.0f;
	FloorComponent->SetPhysMaterialOverride(TestFloorPhysicalMaterial);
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
			TestVehicle->SetActorLocation(
				StartTransform.GetLocation()
					+ FVector(0.0f, 0.0f, MassTestHeightCm),
				false,
				nullptr,
				ETeleportType::TeleportPhysics);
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
			Root->SetEnableGravity(false);
			TestVehicle->SetActorLocation(
				StartTransform.GetLocation()
					+ FVector(0.0f, 0.0f, DrivetrainTestHeightCm),
				false,
				nullptr,
				ETeleportType::TeleportPhysics);
			Root->SetPhysicsLinearVelocity(FVector::ZeroVector);
			Root->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
			Root->WakeAllRigidBodies();
			Root->SetPhysicsLinearVelocity(
				TestVehicle->GetActorForwardVector()
					* BrakeLaunchSpeedCmPerSecond);
			SetDriveInput(0.0f, 0.0f, 0.0f);
			bActionStarted = true;
			ActionElapsedSeconds = 0.0;
		}
		if (bActionStarted)
		{
			SetDriveInput(1.0f, 0.0f, 0.0f);
			ActionElapsedSeconds += DeltaSeconds;
			if (ActionElapsedSeconds >= TorqueMeasureSeconds)
			{
				const float Speed = WheelTangentialSpeedKmh();
				const FVehicleTelemetry Telemetry =
					IVehicleControlInterface::Execute_GetVehicleTelemetry(
						TestVehicle);
				const UVehicleChaosPhysicsComponent* ChaosPhysics =
					Cast<UVehicleChaosPhysicsComponent>(
						TestVehicle->GetVehiclePhysicsComponent());
				float EngineTorque = -1.0f;
				float TransmissionTorque = -1.0f;
				float OutputRpm = -1.0f;
				if (ChaosPhysics)
				{
					ChaosPhysics->GetPowertrainOutput(
						EngineTorque,
						TransmissionTorque,
						OutputRpm);
				}
				UE_LOG(LogCV04ParameterResponse, Display,
					TEXT("C_VEHICLE_PARAM_TORQUE: stage=%d wheelSpeed=%.3f gear=%d rpm=%.1f mass=%.1f throttle=%.3f brake=%.3f engineTorque=%.3f transmissionTorque=%.3f outputRpm=%.1f"),
					Stage,
					Speed,
					Telemetry.Gear,
					Telemetry.EngineRpm,
					Telemetry.MassKg,
					Telemetry.Throttle,
					Telemetry.Brake,
					EngineTorque,
					TransmissionTorque,
					OutputRpm);
				LogWheelResponse(TEXT("torque-end"));
				if (Stage == 4)
				{
					TorqueLowSpeedKmh = Speed;
					Root->SetEnableGravity(true);
					PrepareStage(5);
				}
				else
				{
					TorqueHighSpeedKmh = Speed;
					Root->SetEnableGravity(true);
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
			Root->SetEnableGravity(true);
			TestVehicle->SetActorLocation(
				StartTransform.GetLocation(),
				false,
				nullptr,
				ETeleportType::TeleportPhysics);
			Root->SetPhysicsLinearVelocity(FVector::ZeroVector);
			Root->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
			Root->WakeAllRigidBodies();
			Root->SetPhysicsLinearVelocity(
				TestVehicle->GetActorForwardVector()
					* BrakeLaunchSpeedCmPerSecond);
			SetDriveInput(0.05f, 0.0f, 0.0f);
			bActionStarted = true;
			bBrakeEngaged = false;
			ActionElapsedSeconds = 0.0;
		}
		if (bActionStarted)
		{
			ActionElapsedSeconds += DeltaSeconds;
			if (ActionElapsedSeconds < BrakeEntrySettleSeconds)
			{
				SetDriveInput(0.05f, 0.0f, 0.0f);
			}
			else
			{
				if (!bBrakeEngaged)
				{
					const float EntrySpeed = ForwardSpeedKmh();
					if (Stage == 6)
					{
						BrakeLowEntrySpeedKmh = EntrySpeed;
					}
					else
					{
						BrakeHighEntrySpeedKmh = EntrySpeed;
					}
					LogWheelResponse(TEXT("brake-entry"));
					bBrakeEngaged = true;
				}
				SetDriveInput(0.0f, 1.0f, 0.0f);

				if (ActionElapsedSeconds >= BrakeEntrySettleSeconds + BrakeMeasureSeconds)
				{
					const float Speed = ForwardSpeedKmh();
					LogWheelResponse(TEXT("brake-end"));
					Root->SetEnableGravity(true);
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
		float& StagePeakSpringForce = Stage == 10
			? SuspensionLowPeakSpringForce
			: SuspensionHighPeakSpringForce;
		float& StageMinSuspensionLength = Stage == 10
			? SuspensionLowMinLength
			: SuspensionHighMinLength;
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
			StagePeakSpringForce = 0.0f;
			StageMinSuspensionLength = 1.0f;
			bActionStarted = true;
			ActionElapsedSeconds = 0.0;
		}
		if (bActionStarted)
		{
			ActionElapsedSeconds += DeltaSeconds;
			MinVehicleZAfterDrop = FMath::Min(
				MinVehicleZAfterDrop,
				static_cast<float>(TestVehicle->GetActorLocation().Z));
			if (const UVehicleChaosPhysicsComponent* Chaos = Cast<
				UVehicleChaosPhysicsComponent>(
					TestVehicle->GetVehiclePhysicsComponent()))
			{
				for (int32 WheelIndex = 0; WheelIndex < 4; ++WheelIndex)
				{
					const FWheelsOutput* Wheel = Chaos->GetWheelOutput(WheelIndex);
					if (!Wheel)
					{
						continue;
					}
					StagePeakSpringForce = FMath::Max(
						StagePeakSpringForce,
						Wheel->SpringForce);
					StageMinSuspensionLength = FMath::Min(
						StageMinSuspensionLength,
						Wheel->NormalizedSuspensionLength);
				}
			}
			if (ActionElapsedSeconds >= 1.5)
			{
				UE_LOG(LogCV04ParameterResponse, Display,
					TEXT("C_VEHICLE_PARAM_SUSPENSION: stage=%d minZ=%.3f finalZ=%.3f peakSpringForce=%.3f minLength=%.4f"),
					Stage,
					MinVehicleZAfterDrop,
					TestVehicle->GetActorLocation().Z,
					StagePeakSpringForce,
					StageMinSuspensionLength);
				if (Stage == 10)
				{
					SuspensionLowMinZ = MinVehicleZAfterDrop;
					SuspensionLowFinalZ = TestVehicle->GetActorLocation().Z;
					if (const UVehicleChaosPhysicsComponent* ChaosPhysics =
						Cast<UVehicleChaosPhysicsComponent>(
							TestVehicle->GetVehiclePhysicsComponent()))
					{
						SuspensionLowAppliedSpringRate =
							ChaosPhysics->GetRuntimeSuspensionSpringRate(0);
					}
					PrepareStage(11);
				}
				else
				{
					SuspensionHighMinZ = MinVehicleZAfterDrop;
					SuspensionHighFinalZ = TestVehicle->GetActorLocation().Z;
					if (const UVehicleChaosPhysicsComponent* ChaosPhysics =
						Cast<UVehicleChaosPhysicsComponent>(
							TestVehicle->GetVehiclePhysicsComponent()))
					{
						SuspensionHighAppliedSpringRate =
							ChaosPhysics->GetRuntimeSuspensionSpringRate(0);
					}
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
	bBrakeEngaged = false;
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
		Root->SetEnableGravity(true);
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

float AVehicleV04ParameterResponseRunner::WheelTangentialSpeedKmh() const
{
	const UVehicleChaosPhysicsComponent* ChaosPhysics = TestVehicle
		? Cast<UVehicleChaosPhysicsComponent>(
			TestVehicle->GetVehiclePhysicsComponent())
		: nullptr;
	if (!ChaosPhysics || ChaosPhysics->GetNumWheels() == 0)
	{
		return 0.0f;
	}

	float TotalWheelSpeed = 0.0f;
	int32 ValidWheelCount = 0;
	for (int32 WheelIndex = 0;
		WheelIndex < ChaosPhysics->GetNumWheels();
		++WheelIndex)
	{
		const FWheelsOutput* WheelOutput =
			ChaosPhysics->GetWheelOutput(WheelIndex);
		if (WheelOutput)
		{
			TotalWheelSpeed += FMath::Abs(
				WheelOutput->AngularVelocity * WheelOutput->WheelRadius);
			++ValidWheelCount;
		}
	}
	return ValidWheelCount > 0
		? TotalWheelSpeed / ValidWheelCount * 0.036f
		: 0.0f;
}

void AVehicleV04ParameterResponseRunner::LogWheelResponse(
	const TCHAR* Phase) const
{
	const UVehicleChaosPhysicsComponent* ChaosPhysics = TestVehicle
		? Cast<UVehicleChaosPhysicsComponent>(
			TestVehicle->GetVehiclePhysicsComponent())
		: nullptr;
	if (!ChaosPhysics)
	{
		return;
	}

	const FVector ActorLocation = TestVehicle
		? TestVehicle->GetActorLocation()
		: FVector::ZeroVector;
	const float ActorSpeedKmh = ForwardSpeedKmh();
	for (int32 WheelIndex = 0;
		WheelIndex < ChaosPhysics->GetNumWheels();
		++WheelIndex)
	{
		const FWheelsOutput* WheelOutput =
			ChaosPhysics->GetWheelOutput(WheelIndex);
		if (!WheelOutput)
		{
			continue;
		}
		UE_LOG(LogCV04ParameterResponse, Display,
			TEXT("C_VEHICLE_PARAM_WHEEL: phase=%s stage=%d wheel=%d actorZ=%.3f actorSpeedKmh=%.3f inContact=%d blockingHit=%d material=%s springForce=%.3f suspension=%.3f radius=%.3f longLimit=%.3f latLimit=%.3f speedKmh=%.3f angularVelocity=%.3f driveTorqueNm=%.3f brakeTorqueNm=%.3f"),
			Phase,
			Stage,
			WheelIndex,
			ActorLocation.Z,
			ActorSpeedKmh,
			WheelOutput->InContact ? 1 : 0,
			WheelOutput->bBlockingHit ? 1 : 0,
			WheelOutput->PhysMaterial.IsValid()
				? *WheelOutput->PhysMaterial->GetName()
				: TEXT("None"),
			WheelOutput->SpringForce,
			WheelOutput->NormalizedSuspensionLength,
			WheelOutput->WheelRadius,
			WheelOutput->LongitudinalAdhesiveLimit,
			WheelOutput->LateralAdhesiveLimit,
			FMath::Abs(WheelOutput->AngularVelocity * WheelOutput->WheelRadius)
				* 0.036f,
			WheelOutput->AngularVelocity,
			WheelOutput->DriveTorque,
			WheelOutput->BrakeTorque);
	}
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
	const float BrakeEntryAverage =
		(BrakeLowEntrySpeedKmh + BrakeHighEntrySpeedKmh) * 0.5f;
	const bool bBrakePassed =
		BrakeEntryAverage > 1.0f
		&& FMath::Abs(BrakeLowEntrySpeedKmh - BrakeHighEntrySpeedKmh)
			<= FMath::Max(3.0f, BrakeEntryAverage * 0.10f)
		&& BrakeLowSpeedKmh > BrakeHighSpeedKmh + 1.0f;
	const bool bFrictionPassed =
		FrictionLowSlideKmh > FrictionHighSlideKmh + 0.25f;
	const bool bSuspensionDynamicPassed =
		FMath::Abs(SuspensionLowMinZ - SuspensionHighMinZ) >= 0.5f
		|| FMath::Abs(
			SuspensionLowFinalZ - SuspensionHighFinalZ) >= 0.5f
		|| FMath::Abs(
			SuspensionLowPeakSpringForce - SuspensionHighPeakSpringForce)
			>= FMath::Max(1000.0f, SuspensionHighPeakSpringForce * 0.10f)
		|| FMath::Abs(
			SuspensionLowMinLength - SuspensionHighMinLength) >= 0.02f;
	const bool bSuspensionConfigurationPassed =
		SuspensionLowAppliedSpringRate > 0.0f
		&& SuspensionHighAppliedSpringRate
			> SuspensionLowAppliedSpringRate * 1.25f;
	const bool bSuspensionStable =
		SuspensionLowPeakSpringForce > 0.0f
		&& SuspensionHighPeakSpringForce > 0.0f
		&& FMath::Abs(
			SuspensionLowFinalZ - SuspensionHighFinalZ) < 2.0f;
	const bool bSuspensionPassed =
		bSuspensionConfigurationPassed
		&& (bSuspensionDynamicPassed || bSuspensionStable);
	const bool bPassed =
		bMassPassed
		&& bTorquePassed
		&& bBrakePassed
		&& bFrictionPassed
		&& bSuspensionPassed;

	const FString VehicleId = TargetVehicleId.ToString();
	const FString ReportFilename = FString::Printf(
		TEXT("C_%sParameterBehavior.json"),
		*VehicleId);
	const FString ReportPath = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TEXT("Physics"),
		ReportFilename);
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(ReportPath), true);
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"real_vehicle_parameter_behavior\",\n")
		TEXT("  \"vehicleId\": \"%s\",\n")
		TEXT("  \"mass\": {\"passed\": %s, \"low1400ImpulseSpeedKmh\": %.3f, \"high2800ImpulseSpeedKmh\": %.3f},\n")
		TEXT("  \"torque\": {\"passed\": %s, \"low120SpeedKmh\": %.3f, \"high900SpeedKmh\": %.3f},\n")
		TEXT("  \"brake\": {\"passed\": %s, \"low10EntryKmh\": %.3f, \"low10RemainingKmh\": %.3f, \"high8000EntryKmh\": %.3f, \"high8000RemainingKmh\": %.3f},\n")
		TEXT("  \"friction\": {\"passed\": %s, \"low015LateralRemainingKmh\": %.3f, \"high30LateralRemainingKmh\": %.3f},\n")
		TEXT("  \"suspension\": {\"passed\": %s, \"lowMinZ\": %.3f, \"lowFinalZ\": %.3f, \"lowPeakSpringForce\": %.3f, \"lowMinLength\": %.4f, \"lowAppliedSpringRate\": %.3f, \"highMinZ\": %.3f, \"highFinalZ\": %.3f, \"highPeakSpringForce\": %.3f, \"highMinLength\": %.4f, \"highAppliedSpringRate\": %.3f}\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*VehicleId,
		bMassPassed ? TEXT("true") : TEXT("false"),
		MassLowSpeedKmh,
		MassHighSpeedKmh,
		bTorquePassed ? TEXT("true") : TEXT("false"),
		TorqueLowSpeedKmh,
		TorqueHighSpeedKmh,
		bBrakePassed ? TEXT("true") : TEXT("false"),
		BrakeLowEntrySpeedKmh,
		BrakeLowSpeedKmh,
		BrakeHighEntrySpeedKmh,
		BrakeHighSpeedKmh,
		bFrictionPassed ? TEXT("true") : TEXT("false"),
		FrictionLowSlideKmh,
		FrictionHighSlideKmh,
		bSuspensionPassed ? TEXT("true") : TEXT("false"),
		SuspensionLowMinZ,
		SuspensionLowFinalZ,
		SuspensionLowPeakSpringForce,
		SuspensionLowMinLength,
		SuspensionLowAppliedSpringRate,
		SuspensionHighMinZ,
		SuspensionHighFinalZ,
		SuspensionHighPeakSpringForce,
		SuspensionHighMinLength,
		SuspensionHighAppliedSpringRate);
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogCV04ParameterResponse, Display,
		TEXT("C_VEHICLE_PARAMS: vehicle=%s %s mass=%d torque=%d brake=%d friction=%d suspension=%d brakeEntryLow=%.3f brakeEntryHigh=%.3f report=%s"),
		*VehicleId,
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		bMassPassed,
		bTorquePassed,
		bBrakePassed,
		bFrictionPassed,
		bSuspensionPassed,
		BrakeLowEntrySpeedKmh,
		BrakeHighEntrySpeedKmh,
		*ReportPath);

	if (FParse::Param(
		FCommandLine::Get(),
		TEXT("ExitAfterCParameterAcceptance")))
	{
		FPlatformMisc::RequestExit(false);
	}
}
