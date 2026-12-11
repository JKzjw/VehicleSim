#include "Vehicles/VehicleChaosPhysicsComponent.h"

#include "ChaosVehicleMovementComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Curves/CurveFloat.h"
#include "Data/VehiclePhysicsProfileDataAsset.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "TimerManager.h"
#include "UObject/UnrealType.h"
#include "VehicleUtility.h"

namespace
{
	constexpr int32 FrontLeftWheel = 0;
	constexpr int32 FrontRightWheel = 1;
	constexpr int32 RearLeftWheel = 2;
	constexpr int32 RearRightWheel = 3;
	constexpr float DefaultSuspensionPreload = 50.0f;
	constexpr float DefaultSuspensionMaxRaise = 10.0f;
	constexpr float DefaultSuspensionMaxDrop = 10.0f;

	void ConfigureRoadWheel(
		UChaosVehicleWheel& Wheel,
		EAxleType Axle,
		float Friction)
	{
		Wheel.AxleType = Axle;
		Wheel.WheelRadius = 47.686f;
		Wheel.WheelWidth = 30.0f;
		Wheel.WheelMass = 42.0f;
		Wheel.FrictionForceMultiplier = Friction;
		Wheel.CorneringStiffness = 1200.0f;
		Wheel.SideSlipModifier = 1.4f;
		Wheel.SlipThreshold = 18.0f;
		Wheel.SkidThreshold = 18.0f;
		Wheel.bAffectedBySteering = Axle == EAxleType::Front;
		Wheel.bAffectedByBrake = true;
		Wheel.bAffectedByHandbrake = Axle == EAxleType::Rear;
		Wheel.MaxSteerAngle = 35.0f;
		Wheel.MaxBrakeTorque = 2200.0f;
		Wheel.MaxHandBrakeTorque = 3600.0f;
		Wheel.SpringRate = Axle == EAxleType::Front ? 340.0f : 380.0f;
		Wheel.SpringPreload = DefaultSuspensionPreload;
		Wheel.SuspensionMaxRaise = DefaultSuspensionMaxRaise;
		Wheel.SuspensionMaxDrop = DefaultSuspensionMaxDrop;
		Wheel.SuspensionDampingRatio =
			Axle == EAxleType::Front ? 0.62f : 0.66f;
		Wheel.SuspensionAxis = FVector(0.0f, 0.0f, -1.0f);
		Wheel.SuspensionForceOffset = FVector::ZeroVector;
		Wheel.WheelLoadRatio = 0.5f;
		Wheel.RollbarScaling = 0.25f;
		Wheel.bABSEnabled = true;
		Wheel.bTractionControlEnabled = true;
	}
}

UVehicleChaosWheelFront::UVehicleChaosWheelFront()
{
	ConfigureRoadWheel(*this, EAxleType::Front, 1.8f);
}

UVehicleChaosWheelRear::UVehicleChaosWheelRear()
{
	ConfigureRoadWheel(*this, EAxleType::Rear, 1.8f);
}

UVehicleChaosPhysicsComponent::UVehicleChaosPhysicsComponent()
{
	bMechanicalSimEnabled = true;
	bSuspensionEnabled = true;
	bWheelFrictionEnabled = true;
	bLegacyWheelFrictionPosition = false;

	Mass = 2700.0f;
	bEnableCenterOfMassOverride = true;
	CenterOfMassOverride = FVector(-180.0f, 0.0f, 50.0f);
	ChassisWidth = 190.0f;
	ChassisHeight = 155.0f;
	DragCoefficient = 0.42f;
	DownforceCoefficient = 0.12f;
	InertiaTensorScale = FVector(1.2f, 1.2f, 1.0f);
	SleepThreshold = 5.0f;

	EngineSetup.MaxTorque = 420.0f;
	EngineSetup.MaxRPM = 4500.0f;
	EngineSetup.EngineIdleRPM = 900.0f;
	ConfigureEngineTorqueCurve();
	TransmissionSetup.bUseAutomaticGears = true;
	TransmissionSetup.bUseAutoReverse = false;
	if (FBoolProperty* ReverseAsBrake = FindFProperty<FBoolProperty>(
		UChaosVehicleMovementComponent::StaticClass(),
		TEXT("bReverseAsBrake")))
	{
		ReverseAsBrake->SetPropertyValue_InContainer(this, false);
	}
	if (FBoolProperty* ThrottleAsBrake = FindFProperty<FBoolProperty>(
		UChaosVehicleMovementComponent::StaticClass(),
		TEXT("bThrottleAsBrake")))
	{
		ThrottleAsBrake->SetPropertyValue_InContainer(this, false);
	}
	DifferentialSetup.DifferentialType = EVehicleDifferential::AllWheelDrive;
	DifferentialSetup.FrontRearSplit = 0.45f;
	SteeringSetup.SteeringType = ESteeringType::Ackermann;

	SetRequiresControllerForInputs(false);
	ConfigureWheelSetups();
}

void UVehicleChaosPhysicsComponent::BeginPlay()
{
	// StaticMesh vehicles have no wheel bodies for FixupSkeletalMesh to attach
	// suspension constraints to. Use Chaos' force-based path for this chassis.
	if (IConsoleVariable* ConstraintSuspension = IConsoleManager::Get()
		.FindConsoleVariable(TEXT("p.Vehicle.DisableConstraintSuspension")))
	{
		ConstraintSuspension->Set(1, ECVF_SetByGameSetting);
	}
	Super::BeginPlay();
	ApplyVehicleProfile(PhysicsProfile);
	if (HasValidPhysicsState())
	{
		// Chaos can create its first vehicle state before the actor applies the
		// profile. Recreate it once so the runtime wheel layout and tuning match
		// the profile instead of the component's placeholder defaults.
		ResetVehicle();
	}
	ApplyWheelDimensions();
	SetSleeping(false);
	const bool bLegacyWheelTuning = FParse::Param(
		FCommandLine::Get(),
		TEXT("CPhysicsLegacyWheelTuning"));
	if (bLegacyWheelTuning)
	{
		SetTargetGear(1, true);
	}
	else
	{
		EnsureDriveGearEngaged();
	}
	RuntimeWheelTuningAttempts = 0;
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().SetTimerForNextTick(
			this,
			&UVehicleChaosPhysicsComponent::RetryRuntimeWheelTuning);
	}
}

void UVehicleChaosPhysicsComponent::ConfigureWheelSetups()
{
	WheelSetups.Reset();

	auto AddWheel =
		[this](
			TSubclassOf<UChaosVehicleWheel> WheelClass,
			FName BoneName,
			const FVector& Offset)
		{
			FChaosWheelSetup Setup;
			Setup.WheelClass = WheelClass;
			Setup.BoneName = BoneName;
			Setup.AdditionalOffset = Offset;
			WheelSetups.Add(Setup);
		};

	AddWheel(
		UVehicleChaosWheelFront::StaticClass(),
		TEXT("Wheel_FL"),
		PhysicsProfile
			? PhysicsProfile->FrontLeftWheelOffset
			: FVector(-0.246f, -90.609f, 47.686f));
	AddWheel(
		UVehicleChaosWheelFront::StaticClass(),
		TEXT("Wheel_FR"),
		PhysicsProfile
			? PhysicsProfile->FrontRightWheelOffset
			: FVector(-0.246f, 90.609f, 47.686f));
	AddWheel(
		UVehicleChaosWheelRear::StaticClass(),
		TEXT("Wheel_RL"),
		PhysicsProfile
			? PhysicsProfile->RearLeftWheelOffset
			: FVector(-374.867f, -90.633f, 47.686f));
	AddWheel(
		UVehicleChaosWheelRear::StaticClass(),
		TEXT("Wheel_RR"),
		PhysicsProfile
			? PhysicsProfile->RearRightWheelOffset
			: FVector(-374.867f, 90.623f, 47.686f));
}

void UVehicleChaosPhysicsComponent::CreateVehicle()
{
	// Chaos computes sprung masses as if the supplied spring positions are
	// relative to the center of mass, but the same positions initialize the
	// runtime suspension traces. Feed COM-relative positions during setup so
	// the mass distribution is valid, then restore body-local positions for
	// the actual wheel/ground contact path.
	bUsingWheelPositionsRelativeToCOM = true;
	Super::CreateVehicle();
	bUsingWheelPositionsRelativeToCOM = false;

	if (!VehicleSimulationPT.IsValid()
		|| !VehicleSimulationPT->PVehicle)
	{
		return;
	}

	Chaos::FSimpleWheeledVehicle& Vehicle =
		*VehicleSimulationPT->PVehicle;
	const int32 SuspensionCount = FMath::Min(
		WheelSetups.Num(),
		Vehicle.Suspension.Num());
	for (int32 WheelIndex = 0;
		WheelIndex < SuspensionCount;
		++WheelIndex)
	{
		const FVector BodyLocalPosition =
			Super::GetWheelRestingPosition(WheelSetups[WheelIndex]);
		Vehicle.Suspension[WheelIndex].SetLocalRestingPosition(
			BodyLocalPosition);
	}
	ApplyWheelDimensions();
}

void UVehicleChaosPhysicsComponent::ApplyWheelDimensions()
{
	if (!PhysicsProfile || Wheels.IsEmpty())
	{
		return;
	}

	for (int32 WheelIndex = 0; WheelIndex < Wheels.Num(); ++WheelIndex)
	{
		if (UChaosVehicleWheel* Wheel = Wheels[WheelIndex])
		{
			Wheel->WheelRadius =
				FMath::Max(PhysicsProfile->WheelRadiusCm, 1.0f);
			Wheel->WheelWidth =
				FMath::Max(PhysicsProfile->WheelWidthCm, 1.0f);
			Wheel->WheelMass =
				FMath::Max(PhysicsProfile->WheelMassKg, 1.0f);
		}
		SetWheelRadius(
			WheelIndex,
			FMath::Max(PhysicsProfile->WheelRadiusCm, 1.0f));
	}
}

void UVehicleChaosPhysicsComponent::ApplyVehicleProfile(
	const UVehiclePhysicsProfileDataAsset* Profile)
{
	if (!Profile)
	{
		return;
	}

	PhysicsProfile = const_cast<UVehiclePhysicsProfileDataAsset*>(Profile);
	Mass = FMath::Max(Profile->MassKg, 1.0f);
	CenterOfMassOverride = Profile->CenterOfMass;
	int32 CenterOfMassZOverrideCm = 0;
	if (FParse::Value(
		FCommandLine::Get(),
		TEXT("CPhysicsCenterOfMassZCm="),
		CenterOfMassZOverrideCm))
	{
		CenterOfMassOverride.Z = static_cast<float>(CenterOfMassZOverrideCm);
	}
	ChassisWidth = FMath::Max(Profile->ChassisWidthCm, 1.0f);
	ChassisHeight = FMath::Max(Profile->ChassisHeightCm, 1.0f);
	DragCoefficient = FMath::Max(Profile->DragCoefficient, 0.0f);
	DownforceCoefficient = FMath::Max(Profile->DownforceCoefficient, 0.0f);
	EngineSetup.MaxTorque = FMath::Max(Profile->MaxEngineTorqueNm, 0.0f);
	EngineSetup.MaxRPM = FMath::Max(Profile->MaxEngineRpm, 1.0f);
	EngineSetup.EngineIdleRPM = FMath::Clamp(
		Profile->EngineIdleRpm,
		1.0f,
		EngineSetup.MaxRPM);
	ConfigureEngineTorqueCurve();
	FrontTireFriction = FMath::Max(Profile->FrontTireFriction, 0.0f);
	RearTireFriction = FMath::Max(Profile->RearTireFriction, 0.0f);
	MaxBrakeTorqueNm = FMath::Max(Profile->MaxBrakeTorqueNm, 0.0f);
	FrontSuspensionStiffness = FMath::Max(Profile->FrontSuspensionStiffness, 0.0f);
	RearSuspensionStiffness = FMath::Max(Profile->RearSuspensionStiffness, 0.0f);
	FrontSuspensionDamping = FMath::Clamp(Profile->FrontSuspensionDamping, 0.0f, 1.0f);
	RearSuspensionDamping = FMath::Clamp(Profile->RearSuspensionDamping, 0.0f, 1.0f);
	WheelLoadRatio = FMath::Clamp(Profile->WheelLoadRatio, 0.0f, 1.0f);
	int32 WheelLoadRatioPermille = 0;
	if (FParse::Value(
		FCommandLine::Get(),
		TEXT("CPhysicsWheelLoadRatioPermille="),
		WheelLoadRatioPermille))
	{
		WheelLoadRatio = FMath::Clamp(
			static_cast<float>(WheelLoadRatioPermille) / 1000.0f,
			0.0f,
			1.0f);
	}
	const bool bLegacyWheelTuning = FParse::Param(
		FCommandLine::Get(),
		TEXT("CPhysicsLegacyWheelTuning"));
	if (!bLegacyWheelTuning)
	{
		ConfigureWheelSetups();
	}

	if (!bLegacyWheelTuning && Wheels.Num() == WheelSetups.Num())
	{
		for (int32 WheelIndex = 0; WheelIndex < Wheels.Num(); ++WheelIndex)
		{
			if (UChaosVehicleWheel* Wheel = Wheels[WheelIndex])
			{
				Wheel->WheelRadius = FMath::Max(Profile->WheelRadiusCm, 1.0f);
				Wheel->WheelWidth = FMath::Max(Profile->WheelWidthCm, 1.0f);
				Wheel->WheelMass = FMath::Max(Profile->WheelMassKg, 1.0f);
			}
		}
	}
}

void UVehicleChaosPhysicsComponent::ConfigureEngineTorqueCurve()
{
	FRichCurve* Curve = EngineSetup.TorqueCurve.GetRichCurve();
	Curve->Reset();

	const float MaxRpm = FMath::Max(EngineSetup.MaxRPM, 1.0f);
	const float IdleRpm = FMath::Clamp(EngineSetup.EngineIdleRPM, 0.0f, MaxRpm);
	Curve->AddKey(0.0f, 0.50f);
	Curve->AddKey(IdleRpm, 0.62f);
	Curve->AddKey(MaxRpm * 0.40f, 0.88f);
	Curve->AddKey(MaxRpm * 0.60f, 1.00f);
	Curve->AddKey(MaxRpm * 0.78f, 0.91f);
	Curve->AddKey(MaxRpm, 0.68f);
}

void UVehicleChaosPhysicsComponent::EnsureDriveGearEngaged()
{
	if (GetCurrentGear() == 1)
	{
		if (GetTargetGear() != 1)
		{
			SetTargetGear(1, true);
		}
		return;
	}

	// SetTargetGear is a no-op when TargetGear already equals the requested
	// gear. Passing through neutral guarantees the physical transmission is
	// synchronized even when the component starts with TargetGear=1/CurrentGear=0.
	SetTargetGear(0, true);
	SetTargetGear(1, true);
}

bool UVehicleChaosPhysicsComponent::ApplyRuntimeWheelTuning()
{
	if (!HasReadyRuntimeWheelState())
	{
		return false;
	}

	for (int32 WheelIndex = 0; WheelIndex < Wheels.Num(); ++WheelIndex)
	{
		const bool bFront =
			WheelIndex == FrontLeftWheel || WheelIndex == FrontRightWheel;
		const bool bLegacyWheelTuning = FParse::Param(
			FCommandLine::Get(),
			TEXT("CPhysicsLegacyWheelTuning"));
		if (!bLegacyWheelTuning)
		{
			SetWheelRadius(
				WheelIndex,
				PhysicsProfile
					? FMath::Max(PhysicsProfile->WheelRadiusCm, 1.0f)
					: 47.686f);
		}
		ApplyWheelFriction(
			WheelIndex,
			bFront ? FrontTireFriction : RearTireFriction);
		ApplyWheelSuspension(
			WheelIndex,
			bFront ? FrontSuspensionStiffness : RearSuspensionStiffness,
			bFront ? FrontSuspensionDamping : RearSuspensionDamping,
			WheelLoadRatio,
			DefaultSuspensionPreload,
			DefaultSuspensionMaxRaise,
			DefaultSuspensionMaxDrop);
		ApplyWheelBrakeTorque(WheelIndex, MaxBrakeTorqueNm);
		if (bFront && !bLegacyWheelTuning)
		{
			ApplyWheelSteeringAngle(
				WheelIndex,
				PhysicsProfile
					? PhysicsProfile->MaxSteeringAngleDegrees
					: 35.0f);
		}
	}
	return true;
}

void UVehicleChaosPhysicsComponent::RetryRuntimeWheelTuning()
{
	if (ApplyRuntimeWheelTuning())
	{
		return;
	}

	constexpr int32 MaxRuntimeWheelTuningAttempts = 120;
	if (++RuntimeWheelTuningAttempts < MaxRuntimeWheelTuningAttempts)
	{
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().SetTimerForNextTick(
				this,
				&UVehicleChaosPhysicsComponent::RetryRuntimeWheelTuning);
		}
		return;
	}

	UE_LOG(LogTemp, Warning,
		TEXT("Vehicle runtime wheel tuning did not become available for %s after %d attempts."),
		*GetNameSafe(GetOwner()),
		MaxRuntimeWheelTuningAttempts);
}

bool UVehicleChaosPhysicsComponent::HasReadyRuntimeWheelState() const
{
	return HasValidPhysicsState()
		&& Wheels.Num() >= 4
		&& VehicleSimulationPT.IsValid()
		&& VehicleSimulationPT->PVehicle
		&& VehicleSimulationPT->PVehicle->Wheels.Num() >= 4
		&& VehicleSimulationPT->PVehicle->Suspension.Num() >= 4;
}

void UVehicleChaosPhysicsComponent::ApplyWheelFriction(
	int32 WheelIndex,
	float Value)
{
	UChaosVehicleWheel* Wheel = Wheels[WheelIndex];
	Wheel->FrictionForceMultiplier = Value;
	VehicleSimulationPT->PVehicle->Wheels[WheelIndex].FrictionMultiplier = Value;
}

void UVehicleChaosPhysicsComponent::ApplyWheelSuspension(
	int32 WheelIndex,
	float Stiffness,
	float Damping,
	float LoadRatio,
	float Preload,
	float MaxRaise,
	float MaxDrop)
{
	UChaosVehicleWheel* Wheel = Wheels[WheelIndex];
	Wheel->SpringRate = Stiffness;
	Wheel->SuspensionDampingRatio = Damping;
	Wheel->WheelLoadRatio = LoadRatio;
	Wheel->SpringPreload = Preload;
	Wheel->SuspensionMaxRaise = MaxRaise;
	Wheel->SuspensionMaxDrop = MaxDrop;

	Chaos::FSimpleSuspensionConfig* Setup = const_cast<
		Chaos::FSimpleSuspensionConfig*>(
			VehicleSimulationPT->PVehicle->Suspension[WheelIndex].SetupPtr);
	Setup->SpringRate = Chaos::MToCm(Stiffness);
	Setup->DampingRatio = Damping;
	Setup->WheelLoadRatio = LoadRatio;
	Setup->SpringPreload = Chaos::MToCm(Preload);
	Setup->SuspensionMaxRaise = MaxRaise;
	Setup->SuspensionMaxDrop = MaxDrop;
	Setup->MaxLength = FMath::Abs(MaxRaise) + FMath::Abs(MaxDrop);
}

void UVehicleChaosPhysicsComponent::ApplyWheelBrakeTorque(
	int32 WheelIndex,
	float Value)
{
	UChaosVehicleWheel* Wheel = Wheels[WheelIndex];
	Wheel->MaxBrakeTorque = Value;
	VehicleSimulationPT->PVehicle->Wheels[WheelIndex].MaxBrakeTorque = Value;
}

void UVehicleChaosPhysicsComponent::ApplyWheelSteeringAngle(
	int32 WheelIndex,
	float Value)
{
	UChaosVehicleWheel* Wheel = Wheels[WheelIndex];
	Wheel->MaxSteerAngle = Value;
	VehicleSimulationPT->PVehicle->Wheels[WheelIndex].MaxSteeringAngle = Value;
}

FVector UVehicleChaosPhysicsComponent::GetWheelRestingPosition(
	const FChaosWheelSetup& WheelSetup)
{
	const FVector BodyLocalPosition =
		Super::GetWheelRestingPosition(WheelSetup);
	if (bUsingWheelPositionsRelativeToCOM)
	{
		return BodyLocalPosition - CenterOfMassOverride;
	}
	return BodyLocalPosition;
}

void UVehicleChaosPhysicsComponent::ApplyDriveInput(
	float Throttle,
	float Brake,
	float Steering,
	bool bHandbrake)
{
	SetThrottleInput(FMath::Clamp(Throttle, 0.0f, 1.0f));
	SetBrakeInput(FMath::Clamp(Brake, 0.0f, 1.0f));
	SetSteeringInput(FMath::Clamp(Steering, -1.0f, 1.0f));
	SetHandbrakeInput(bHandbrake);

	const bool bHasActiveInput =
		Throttle > KINDA_SMALL_NUMBER
		|| Brake > KINDA_SMALL_NUMBER
		|| FMath::Abs(Steering) > KINDA_SMALL_NUMBER
		|| bHandbrake;
	if (bHasActiveInput)
	{
		if (Throttle > KINDA_SMALL_NUMBER
			&& GetCurrentGear() == 0
			&& !FParse::Param(
				FCommandLine::Get(),
				TEXT("CPhysicsLegacyWheelTuning")))
		{
			EnsureDriveGearEngaged();
		}
		if (UPrimitiveComponent* Primitive = GetOwner()
			? Cast<UPrimitiveComponent>(GetOwner()->GetRootComponent())
			: nullptr)
		{
			Primitive->WakeAllRigidBodies();
		}
	}
}

void UVehicleChaosPhysicsComponent::PrepareForAcceptanceDrive()
{
	SetHandbrakeInput(false);
	SetBrakeInput(0.0f);
	SetThrottleInput(0.0f);
	SetSteeringInput(0.0f);
	EnsureDriveGearEngaged();
	if (UPrimitiveComponent* Primitive = GetOwner()
		? Cast<UPrimitiveComponent>(GetOwner()->GetRootComponent())
		: nullptr)
	{
		Primitive->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
		Primitive->WakeAllRigidBodies();
	}
}

void UVehicleChaosPhysicsComponent::GetPowertrainOutput(
	float& OutEngineTorque,
	float& OutTransmissionTorque,
	float& OutEngineRpm) const
{
	OutEngineTorque = PVehicleOutput ? PVehicleOutput->EngineTorque : -1.0f;
	OutTransmissionTorque =
		PVehicleOutput ? PVehicleOutput->TransmissionTorque : -1.0f;
	OutEngineRpm = PVehicleOutput ? PVehicleOutput->EngineRPM : -1.0f;
}

const FWheelsOutput* UVehicleChaosPhysicsComponent::GetWheelOutput(
	int32 WheelIndex) const
{
	return PVehicleOutput
		&& PVehicleOutput->Wheels.IsValidIndex(WheelIndex)
		? &PVehicleOutput->Wheels[WheelIndex]
		: nullptr;
}

float UVehicleChaosPhysicsComponent::GetRuntimeSuspensionSpringRate(
	int32 WheelIndex) const
{
	if (!VehicleSimulationPT
		|| !VehicleSimulationPT->PVehicle
		|| !VehicleSimulationPT->PVehicle->Suspension.IsValidIndex(
			WheelIndex))
	{
		return 0.0f;
	}
	const Chaos::FSimpleSuspensionConfig* Setup =
		VehicleSimulationPT
			->PVehicle
			->Suspension[WheelIndex]
			.SetupPtr;
	return Setup ? Setup->SpringRate : 0.0f;
}

void UVehicleChaosPhysicsComponent::LogRuntimeWheelDynamics(
	const TCHAR* Stage) const
{
	if (!HasReadyRuntimeWheelState())
	{
		UE_LOG(LogTemp, Warning,
			TEXT("CHAOS_WHEEL_INTERNAL: stage=%s unavailable"),
			Stage);
		return;
	}

	for (int32 WheelIndex = 0;
		WheelIndex < VehicleSimulationPT->PVehicle->Wheels.Num();
		++WheelIndex)
	{
		const Chaos::FSimpleWheelSim& Wheel =
			VehicleSimulationPT->PVehicle->Wheels[WheelIndex];
		const FVector FrictionForce = Wheel.GetForceFromFriction();
		const UChaosVehicleWheel* WheelObject =
			Wheels.IsValidIndex(WheelIndex) ? Wheels[WheelIndex] : nullptr;
		const FVector SetupOffset =
			WheelSetups.IsValidIndex(WheelIndex)
				? WheelSetups[WheelIndex].AdditionalOffset
				: FVector::ZeroVector;
		UE_LOG(LogTemp, Display,
			TEXT("CHAOS_WHEEL_INTERNAL: stage=%s index=%d setupOffset=%s objectRadius=%.3f effectiveRadius=%.3f contact=%d load=%.3f surfaceFriction=%.3f driveTorque=%.3f brakeTorque=%.3f angularVelocity=%.5f roadSpeed=%.5f wheelSpeed=%.5f slip=%.5f frictionForce=%s"),
			Stage,
			WheelIndex,
			*SetupOffset.ToCompactString(),
			WheelObject ? WheelObject->WheelRadius : -1.0f,
			Wheel.GetEffectiveRadius(),
			Wheel.InContact(),
			Wheel.GetWheelLoadForce(),
			Wheel.GetSurfaceFriction(),
			Wheel.GetDriveTorque(),
			Wheel.GetBrakeTorque(),
			Wheel.GetAngularVelocity(),
			Wheel.GetRoadSpeed(),
			Wheel.GetWheelGroundSpeed(),
			Wheel.GetNormalizedLongitudinalSlip(),
			*FrictionForce.ToCompactString());
	}
}

void UVehicleChaosPhysicsComponent::ResetVehiclePhysics(
	const FVector& LinearVelocity)
{
	ApplyDriveInput(0.0f, 0.0f, 0.0f, false);
	if (HasValidPhysicsState())
	{
		ResetVehicle();
	}
	SetSleeping(false);
	// Keep the transmission neutral after a reset. Engaging first gear here
	// makes the idle engine creep the vehicle during stationary acceptance.
	// ApplyDriveInput re-engages first gear as soon as throttle is requested.

	if (UPrimitiveComponent* Primitive = GetOwner()
		? Cast<UPrimitiveComponent>(GetOwner()->GetRootComponent())
		: nullptr)
	{
		Primitive->WakeAllRigidBodies();
		Primitive->SetPhysicsLinearVelocity(LinearVelocity);
		Primitive->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	}
}

FVehiclePhysicsTelemetry
UVehicleChaosPhysicsComponent::GetPhysicsTelemetry_Implementation()
{
	FVehiclePhysicsTelemetry Telemetry;
	Telemetry.bAvailable = HasValidPhysicsState();
	Telemetry.MassKg = Mass;
	Telemetry.CurrentFriction = (FrontTireFriction + RearTireFriction) * 0.5f;
	if (Telemetry.bAvailable)
	{
		Telemetry.EngineRpm = GetEngineRotationSpeed();
		Telemetry.Gear = GetCurrentGear();
	}
	return Telemetry;
}

bool UVehicleChaosPhysicsComponent::SetWheelParameterByAxle(
	FName ParameterId,
	float Value,
	bool bFront)
{
	if (!HasReadyRuntimeWheelState() || Value < 0.0f)
	{
		return false;
	}

	const int32 FirstWheel = bFront ? FrontLeftWheel : RearLeftWheel;
	const int32 LastWheel = bFront ? FrontRightWheel : RearRightWheel;
	for (int32 WheelIndex = FirstWheel; WheelIndex <= LastWheel; ++WheelIndex)
	{
		if (ParameterId == TEXT("tire_friction_front")
			|| ParameterId == TEXT("tire_friction_rear"))
		{
			ApplyWheelFriction(WheelIndex, Value);
		}
		else if (ParameterId == TEXT("suspension_stiffness_front")
			|| ParameterId == TEXT("suspension_stiffness_rear"))
		{
			ApplyWheelSuspension(
				WheelIndex,
				Value,
				bFront ? FrontSuspensionDamping : RearSuspensionDamping,
				WheelLoadRatio,
				DefaultSuspensionPreload,
				DefaultSuspensionMaxRaise,
				DefaultSuspensionMaxDrop);
		}
		else if (ParameterId == TEXT("suspension_damping_front")
			|| ParameterId == TEXT("suspension_damping_rear"))
		{
			ApplyWheelSuspension(
				WheelIndex,
				bFront ? FrontSuspensionStiffness : RearSuspensionStiffness,
				FMath::Clamp(Value, 0.0f, 1.0f),
				WheelLoadRatio,
				DefaultSuspensionPreload,
				DefaultSuspensionMaxRaise,
				DefaultSuspensionMaxDrop);
		}
		else if (ParameterId == TEXT("max_brake_torque_nm"))
		{
			ApplyWheelBrakeTorque(WheelIndex, Value);
		}
		else if (ParameterId == TEXT("max_steering_angle_deg") && bFront)
		{
			ApplyWheelSteeringAngle(WheelIndex, Value);
		}
		else
		{
			return false;
		}
	}

	return true;
}

bool UVehicleChaosPhysicsComponent::SetPhysicsParameter_Implementation(
	FName ParameterId,
	float Value)
{
	if (ParameterId == TEXT("mass_kg"))
	{
		if (Value < 1.0f)
		{
			return false;
		}
		Mass = Value;
		if (UPrimitiveComponent* Primitive = GetOwner()
			? Cast<UPrimitiveComponent>(GetOwner()->GetRootComponent())
			: nullptr)
		{
			Primitive->SetMassOverrideInKg(NAME_None, Value, true);
		}
		return true;
	}
	if (ParameterId == TEXT("tire_friction_front"))
	{
		FrontTireFriction = Value;
		return SetWheelParameterByAxle(ParameterId, Value, true);
	}
	if (ParameterId == TEXT("tire_friction_rear"))
	{
		RearTireFriction = Value;
		return SetWheelParameterByAxle(ParameterId, Value, false);
	}
	if (ParameterId == TEXT("max_engine_torque_nm"))
	{
		if (Value < 0.0f)
		{
			return false;
		}
		EngineSetup.MaxTorque = Value;
		SetMaxEngineTorque(Value);
		return true;
	}
	if (ParameterId == TEXT("max_brake_torque_nm"))
	{
		MaxBrakeTorqueNm = Value;
		return SetWheelParameterByAxle(ParameterId, Value, true)
			&& SetWheelParameterByAxle(ParameterId, Value, false);
	}
	if (ParameterId == TEXT("suspension_stiffness_front"))
	{
		FrontSuspensionStiffness = Value;
		return SetWheelParameterByAxle(ParameterId, Value, true);
	}
	if (ParameterId == TEXT("suspension_stiffness_rear"))
	{
		RearSuspensionStiffness = Value;
		return SetWheelParameterByAxle(ParameterId, Value, false);
	}
	if (ParameterId == TEXT("suspension_damping_front"))
	{
		FrontSuspensionDamping = FMath::Clamp(Value, 0.0f, 1.0f);
		return SetWheelParameterByAxle(ParameterId, Value, true);
	}
	if (ParameterId == TEXT("suspension_damping_rear"))
	{
		RearSuspensionDamping = FMath::Clamp(Value, 0.0f, 1.0f);
		return SetWheelParameterByAxle(ParameterId, Value, false);
	}
	if (ParameterId == TEXT("wheel_load_ratio"))
	{
		if (Value < 0.0f || Value > 1.0f)
		{
			return false;
		}
		WheelLoadRatio = Value;
		for (int32 WheelIndex = 0; WheelIndex < Wheels.Num(); ++WheelIndex)
		{
			const bool bFront =
				WheelIndex == FrontLeftWheel
				|| WheelIndex == FrontRightWheel;
			ApplyWheelSuspension(
				WheelIndex,
				bFront ? FrontSuspensionStiffness : RearSuspensionStiffness,
				bFront ? FrontSuspensionDamping : RearSuspensionDamping,
				WheelLoadRatio,
				DefaultSuspensionPreload,
				DefaultSuspensionMaxRaise,
				DefaultSuspensionMaxDrop);
		}
		return true;
	}
	if (ParameterId == TEXT("max_steering_angle_deg"))
	{
		if (Value <= 0.0f || Value > 90.0f)
		{
			return false;
		}
		return SetWheelParameterByAxle(ParameterId, Value, true);
	}
	if (ParameterId == TEXT("center_of_mass_x"))
	{
		CenterOfMassOverride.X = Value;
		return true;
	}
	if (ParameterId == TEXT("center_of_mass_y"))
	{
		CenterOfMassOverride.Y = Value;
		return true;
	}
	if (ParameterId == TEXT("center_of_mass_z"))
	{
		CenterOfMassOverride.Z = Value;
		return true;
	}
	if (ParameterId == TEXT("drag_coefficient"))
	{
		if (Value < 0.0f)
		{
			return false;
		}
		DragCoefficient = Value;
		SetDragCoefficient(Value);
		return true;
	}
	if (ParameterId == TEXT("downforce_coefficient"))
	{
		if (Value < 0.0f)
		{
			return false;
		}
		DownforceCoefficient = Value;
		SetDownforceCoefficient(Value);
		return true;
	}

	return false;
}
