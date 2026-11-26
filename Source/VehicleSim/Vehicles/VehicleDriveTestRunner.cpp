#include "Vehicles/VehicleDriveTestRunner.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "Vehicles/VehicleActor.h"

DEFINE_LOG_CATEGORY_STATIC(LogVehicleDriveTest, Display, All);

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

	IVehicleControlInterface::Execute_SetDriveInput(
		TestVehicle,
		0.0f,
		0.0f,
		0.0f,
		false);
	UE_LOG(LogVehicleDriveTest, Display, TEXT("PIE_TEST: started"));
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
		UE_LOG(LogVehicleDriveTest, Display, TEXT("PIE_TEST: completed"));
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
		TEXT("PIE_TEST: %s %s steering=%.3f/%.3f spin=%.3f/%.3f/%.3f/%.3f delta=%.3f wheel=%.3f"),
		Label,
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		FrontLeftSteerYaw,
		FrontRightSteerYaw,
		FrontLeftSpin,
		FrontRightSpin,
		RearLeftSpin,
		RearRightSpin,
		WheelTopDirectionX(TestVehicle->WheelFL_Spin),
		SteeringWheelRoll);
}
