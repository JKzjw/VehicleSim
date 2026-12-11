#pragma once

#include "CoreMinimal.h"
#include "ChaosVehicleWheel.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Core/Interfaces/VehiclePhysicsProviderInterface.h"
#include "VehicleChaosPhysicsComponent.generated.h"

class UVehiclePhysicsProfileDataAsset;

UCLASS()
class VEHICLESIM_API UVehicleChaosWheelFront : public UChaosVehicleWheel
{
	GENERATED_BODY()

public:
	UVehicleChaosWheelFront();
};

UCLASS()
class VEHICLESIM_API UVehicleChaosWheelRear : public UChaosVehicleWheel
{
	GENERATED_BODY()

public:
	UVehicleChaosWheelRear();
};

/** C-owned provider that turns AVehicleActor into a real Chaos wheeled pawn. */
UCLASS(ClassGroup = (Physics), meta = (BlueprintSpawnableComponent))
class VEHICLESIM_API UVehicleChaosPhysicsComponent
	: public UChaosWheeledVehicleMovementComponent
	, public IVehiclePhysicsProviderInterface
{
	GENERATED_BODY()

public:
	UVehicleChaosPhysicsComponent();

	virtual void BeginPlay() override;

	void ApplyVehicleProfile(const UVehiclePhysicsProfileDataAsset* Profile);
	void ApplyDriveInput(float Throttle, float Brake, float Steering, bool bHandbrake);
	void PrepareForAcceptanceDrive();
	void ResetVehiclePhysics(const FVector& LinearVelocity = FVector::ZeroVector);
	void GetPowertrainOutput(
		float& OutEngineTorque,
		float& OutTransmissionTorque,
		float& OutEngineRpm) const;
	const FWheelsOutput* GetWheelOutput(int32 WheelIndex) const;
	void LogRuntimeWheelDynamics(const TCHAR* Stage) const;
	float GetRuntimeSuspensionSpringRate(int32 WheelIndex) const;

	virtual FVehiclePhysicsTelemetry GetPhysicsTelemetry_Implementation() override;
	virtual bool SetPhysicsParameter_Implementation(
		FName ParameterId,
		float Value) override;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Physics")
	TObjectPtr<UVehiclePhysicsProfileDataAsset> PhysicsProfile;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Physics", meta = (ClampMin = "0.0"))
	float FrontSuspensionStiffness = 340.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Physics", meta = (ClampMin = "0.0"))
	float RearSuspensionStiffness = 380.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Physics", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float FrontSuspensionDamping = 0.62f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Physics", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float RearSuspensionDamping = 0.66f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Physics", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float WheelLoadRatio = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Physics", meta = (ClampMin = "0.0"))
	float FrontTireFriction = 1.8f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Physics", meta = (ClampMin = "0.0"))
	float RearTireFriction = 1.8f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Physics", meta = (ClampMin = "0.0"))
	float MaxBrakeTorqueNm = 2200.0f;

private:
	virtual void CreateVehicle() override;
	void ConfigureWheelSetups();
	void ApplyWheelDimensions();
	void ConfigureEngineTorqueCurve();
	void EnsureDriveGearEngaged();
	bool ApplyRuntimeWheelTuning();
	void RetryRuntimeWheelTuning();
	bool SetWheelParameterByAxle(FName ParameterId, float Value, bool bFront);
	bool HasReadyRuntimeWheelState() const;
	void ApplyWheelFriction(int32 WheelIndex, float Value);
	void ApplyWheelSuspension(
		int32 WheelIndex,
		float Stiffness,
		float Damping,
		float LoadRatio,
		float Preload,
		float MaxRaise,
		float MaxDrop);
	void ApplyWheelBrakeTorque(int32 WheelIndex, float Value);
	void ApplyWheelSteeringAngle(int32 WheelIndex, float Value);
	virtual FVector GetWheelRestingPosition(
		const FChaosWheelSetup& WheelSetup) override;

	bool bUsingWheelPositionsRelativeToCOM = false;
	int32 RuntimeWheelTuningAttempts = 0;
};
