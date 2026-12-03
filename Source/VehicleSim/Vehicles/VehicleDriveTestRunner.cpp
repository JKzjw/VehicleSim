#include "Vehicles/VehicleDriveTestRunner.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "Vehicles/VehicleActor.h"

DEFINE_LOG_CATEGORY_STATIC(LogVehicleDriveTest, Display, All);

namespace
{
	constexpr float PhysicsTestTolerance = 0.01f;

	bool NearlyEqual(float Actual, float Expected)
	{
		return FMath::IsNearlyEqual(Actual, Expected, PhysicsTestTolerance);
	}
}

UVehiclePhysicsBridgeTestProvider::UVehiclePhysicsBridgeTestProvider()
{
	PrimaryComponentTick.bCanEverTick = false;
}

FVehiclePhysicsTelemetry
UVehiclePhysicsBridgeTestProvider::GetPhysicsTelemetry_Implementation()
{
	FVehiclePhysicsTelemetry Telemetry;
	Telemetry.bAvailable = true;
	Telemetry.EngineRpm = 3200.0f;
	Telemetry.Gear = 3;
	Telemetry.MassKg = MassKg;
	Telemetry.CurrentFriction = (FrontFriction + RearFriction) * 0.5f;
	return Telemetry;
}

bool UVehiclePhysicsBridgeTestProvider::SetPhysicsParameter_Implementation(
	FName ParameterId,
	float Value)
{
	if (ParameterId == FName(TEXT("mass_kg")))
	{
		if (Value <= 0.0f)
		{
			return false;
		}
		MassKg = Value;
		return true;
	}
	if (ParameterId == FName(TEXT("tire_friction_front")))
	{
		if (Value < 0.0f)
		{
			return false;
		}
		FrontFriction = Value;
		return true;
	}
	if (ParameterId == FName(TEXT("tire_friction_rear")))
	{
		if (Value < 0.0f)
		{
			return false;
		}
		RearFriction = Value;
		return true;
	}
	if (ParameterId == FName(TEXT("max_engine_torque_nm")))
	{
		if (Value < 0.0f)
		{
			return false;
		}
		EngineTorqueNm = Value;
		return true;
	}
	if (ParameterId == FName(TEXT("max_brake_torque_nm")))
	{
		if (Value < 0.0f)
		{
			return false;
		}
		BrakeTorqueNm = Value;
		return true;
	}
	if (ParameterId == FName(TEXT("suspension_stiffness_front")))
	{
		if (Value < 0.0f)
		{
			return false;
		}
		SuspensionStiffnessFront = Value;
		return true;
	}
	if (ParameterId == FName(TEXT("suspension_stiffness_rear")))
	{
		if (Value < 0.0f)
		{
			return false;
		}
		SuspensionStiffnessRear = Value;
		return true;
	}
	if (ParameterId == FName(TEXT("suspension_damping_front")))
	{
		if (Value < 0.0f)
		{
			return false;
		}
		SuspensionDampingFront = Value;
		return true;
	}
	if (ParameterId == FName(TEXT("suspension_damping_rear")))
	{
		if (Value < 0.0f)
		{
			return false;
		}
		SuspensionDampingRear = Value;
		return true;
	}
	if (ParameterId == FName(TEXT("max_steering_angle_deg")))
	{
		if (Value <= 0.0f || Value > 90.0f)
		{
			return false;
		}
		MaxSteeringAngleDegrees = Value;
		return true;
	}

	return false;
}

AVehicleDriveTestRunner::AVehicleDriveTestRunner()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AVehicleDriveTestRunner::BeginPlay()
{
	Super::BeginPlay();

	UClass* VehicleClass = StaticLoadClass(
		AVehicleActor::StaticClass(),
		nullptr,
		TEXT("/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_Test.BP_Vehicle_Test_C"));
	if (!VehicleClass)
	{
		UE_LOG(LogVehicleDriveTest, Error, TEXT("PIE_TEST: BP_Vehicle_Test class not found"));
		return;
	}

	FActorSpawnParameters SpawnParameters;
	SpawnParameters.SpawnCollisionHandlingOverride =
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	TestVehicle = GetWorld()->SpawnActor<AVehicleActor>(
		VehicleClass,
		FVector(0.0f, 0.0f, 250.0f),
		FRotator::ZeroRotator,
		SpawnParameters);

	if (!TestVehicle)
	{
		UE_LOG(LogVehicleDriveTest, Error, TEXT("PIE_TEST: failed to spawn test vehicle"));
		return;
	}

	if (USceneComponent* Root = TestVehicle->GetRootComponent())
	{
		Root->ComponentVelocity = FVector(1000.0f, 0.0f, 0.0f);
	}

	PhysicsTestProvider =
		NewObject<UVehiclePhysicsBridgeTestProvider>(
			TestVehicle,
			TEXT("PhysicsBridgeTestProvider"));
	PhysicsTestProvider->RegisterComponent();
	TestVehicle->AddInstanceComponent(PhysicsTestProvider);
	TestVehicle->SetVehiclePhysicsComponent(PhysicsTestProvider);
	RunPhysicsBridgeTest();

	IVehicleControlInterface::Execute_SetDriveInput(
		TestVehicle,
		0.0f,
		0.0f,
		0.0f,
		false);
	UE_LOG(LogVehicleDriveTest, Display, TEXT("PIE_TEST: started"));
}

void AVehicleDriveTestRunner::RunPhysicsBridgeTest()
{
	if (!TestVehicle || !PhysicsTestProvider)
	{
		UE_LOG(LogVehicleDriveTest, Error,
			TEXT("PIE_PHYSICS_TEST: FAIL missing vehicle or provider"));
		return;
	}

	const bool bMassApplied =
		IVehiclePhysicsProviderInterface::Execute_SetPhysicsParameter(
			PhysicsTestProvider,
			TEXT("mass_kg"),
			1825.0f);
	const bool bFrontFrictionApplied =
		IVehiclePhysicsProviderInterface::Execute_SetPhysicsParameter(
			PhysicsTestProvider,
			TEXT("tire_friction_front"),
			0.95f);
	const bool bRearFrictionApplied =
		IVehiclePhysicsProviderInterface::Execute_SetPhysicsParameter(
			PhysicsTestProvider,
			TEXT("tire_friction_rear"),
			0.75f);
	const bool bInvalidIdRejected =
		!IVehiclePhysicsProviderInterface::Execute_SetPhysicsParameter(
			PhysicsTestProvider,
			TEXT("unsupported_parameter"),
			1.0f);
	const bool bInvalidMassRejected =
		!IVehiclePhysicsProviderInterface::Execute_SetPhysicsParameter(
			PhysicsTestProvider,
			TEXT("mass_kg"),
			-1.0f);

	const FVehicleTelemetry Telemetry =
		IVehicleControlInterface::Execute_GetVehicleTelemetry(TestVehicle);
	const bool bTelemetryPassed =
		NearlyEqual(Telemetry.MassKg, 1825.0f) &&
		NearlyEqual(Telemetry.CurrentFriction, 0.85f) &&
		NearlyEqual(Telemetry.EngineRpm, 3200.0f) &&
		Telemetry.Gear == 3;
	bPhysicsBridgePassed =
		bMassApplied &&
		bFrontFrictionApplied &&
		bRearFrictionApplied &&
		bInvalidIdRejected &&
		bInvalidMassRejected &&
		bTelemetryPassed;

	UE_LOG(LogVehicleDriveTest, Display,
		TEXT("PIE_PHYSICS_TEST: %s applied=%d/%d/%d rejected=%d/%d telemetry=%d mass=%.3f friction=%.3f rpm=%.3f gear=%d"),
		bPhysicsBridgePassed ? TEXT("PASS") : TEXT("FAIL"),
		bMassApplied,
		bFrontFrictionApplied,
		bRearFrictionApplied,
		bInvalidIdRejected,
		bInvalidMassRejected,
		bTelemetryPassed,
		Telemetry.MassKg,
		Telemetry.CurrentFriction,
		Telemetry.EngineRpm,
		Telemetry.Gear);
}

void AVehicleDriveTestRunner::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AdvanceTest(DeltaSeconds);
}

void AVehicleDriveTestRunner::AdvanceTest(float DeltaSeconds)
{
	if (!TestVehicle || bCompleted)
	{
		return;
	}

	PhaseElapsedSeconds += DeltaSeconds;
	USceneComponent* Root = TestVehicle->GetRootComponent();

	if (Phase == 0 && PhaseElapsedSeconds < 0.60f)
	{
		if (Root)
		{
			Root->ComponentVelocity = FVector(200.0f, 0.0f, 0.0f);
		}
		IVehicleControlInterface::Execute_SetDriveInput(
			TestVehicle,
			0.6f,
			0.0f,
			1.0f,
			false);
	}
	else if (Phase == 0)
	{
		CaptureSnapshot(TEXT("FORWARD_RIGHT"));
		IVehicleControlInterface::Execute_ResetVehicle(
			TestVehicle,
			TestVehicle->GetActorTransform());
		if (Root)
		{
			Root->ComponentVelocity = FVector::ZeroVector;
		}
		Phase = 1;
		PhaseElapsedSeconds = 0.0f;
	}
	else if (Phase == 1 && PhaseElapsedSeconds < 0.20f)
	{
		IVehicleControlInterface::Execute_SetDriveInput(
			TestVehicle,
			0.0f,
			0.0f,
			0.0f,
			false);
	}
	else if (Phase == 1)
	{
		Phase = 2;
		PhaseElapsedSeconds = 0.0f;
	}
	else if (Phase == 2 && PhaseElapsedSeconds < 0.60f)
	{
		if (Root)
		{
			Root->ComponentVelocity = FVector(-200.0f, 0.0f, 0.0f);
		}
		IVehicleControlInterface::Execute_SetDriveInput(
			TestVehicle,
			0.0f,
			0.2f,
			-1.0f,
			false);
	}
	else if (Phase == 2)
	{
		CaptureSnapshot(TEXT("REVERSE_LEFT"));
		bCompleted = true;
		UE_LOG(LogVehicleDriveTest, Display,
			TEXT("PIE_TEST: completed physicsBridge=%s"),
			bPhysicsBridgePassed ? TEXT("PASS") : TEXT("FAIL"));
	}
}

void AVehicleDriveTestRunner::CaptureSnapshot(const TCHAR* Label)
{
	if (!TestVehicle)
	{
		return;
	}

	const float FrontLeftSteerYaw =
		TestVehicle->WheelFL_Steer->GetRelativeRotation().Yaw;
	const float FrontRightSteerYaw =
		TestVehicle->WheelFR_Steer->GetRelativeRotation().Yaw;
	const float FrontLeftSpin =
		TestVehicle->WheelFL_Spin->GetRelativeRotation().Pitch;
	const float FrontRightSpin =
		TestVehicle->WheelFR_Spin->GetRelativeRotation().Pitch;
	const float RearLeftSpin =
		TestVehicle->WheelRL_Spin->GetRelativeRotation().Pitch;
	const float RearRightSpin =
		TestVehicle->WheelRR_Spin->GetRelativeRotation().Pitch;
	const float SteeringWheelRoll =
		TestVehicle->SteeringWheelPivot->GetRelativeRotation().Roll;
	const float ForwardVelocity = FVector::DotProduct(
		TestVehicle->GetVelocity(),
		TestVehicle->GetActorForwardVector());

	const bool bForwardPhase =
		FCString::Strcmp(Label, TEXT("FORWARD_RIGHT")) == 0;
	const bool bSteerDirectionPassed = bForwardPhase
		? FrontLeftSteerYaw > 1.0f && FrontRightSteerYaw > 1.0f
		: FrontLeftSteerYaw < -1.0f && FrontRightSteerYaw < -1.0f;
	auto WheelTopDirectionX =
		[](const USceneComponent* SpinPivot) -> double
		{
			if (!SpinPivot)
			{
				return 0.0;
			}

			const FVector PivotLocation = SpinPivot->GetComponentLocation();
			const FVector TopPoint = SpinPivot->GetComponentTransform().TransformPosition(
				FVector(0.0f, 0.0f, 35.0f));
			return TopPoint.X - PivotLocation.X;
		};
	const bool bWheelSpinPassed = bForwardPhase
		? WheelTopDirectionX(TestVehicle->WheelFL_Spin) > 0.01f &&
			WheelTopDirectionX(TestVehicle->WheelFR_Spin) > 0.01f &&
			WheelTopDirectionX(TestVehicle->WheelRL_Spin) > 0.01f &&
			WheelTopDirectionX(TestVehicle->WheelRR_Spin) > 0.01f
		: WheelTopDirectionX(TestVehicle->WheelFL_Spin) < -0.01f &&
			WheelTopDirectionX(TestVehicle->WheelFR_Spin) < -0.01f &&
			WheelTopDirectionX(TestVehicle->WheelRL_Spin) < -0.01f &&
			WheelTopDirectionX(TestVehicle->WheelRR_Spin) < -0.01f;
	const bool bSteeringWheelPassed = bForwardPhase
		? SteeringWheelRoll > 1.0f
		: SteeringWheelRoll < -1.0f;
	const bool bPassed =
		bSteerDirectionPassed &&
		bWheelSpinPassed &&
		bSteeringWheelPassed;

	UE_LOG(LogVehicleDriveTest, Display,
		TEXT("PIE_TEST: %s %s steering=%.3f/%.3f spin=%.3f/%.3f/%.3f/%.3f delta=%.3f wheel=%.3f forwardVelocity=%.3f spinDirection=%.3f"),
		Label,
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		FrontLeftSteerYaw,
		FrontRightSteerYaw,
		FrontLeftSpin,
		FrontRightSpin,
		RearLeftSpin,
		RearRightSpin,
		WheelTopDirectionX(TestVehicle->WheelFL_Spin),
		SteeringWheelRoll,
		ForwardVelocity,
		TestVehicle->WheelSpinDirection);
}
