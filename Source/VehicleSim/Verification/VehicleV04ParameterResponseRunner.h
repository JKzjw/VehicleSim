#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VehicleV04ParameterResponseRunner.generated.h"

class AVehicleActor;
class AStaticMeshActor;
class UPhysicalMaterial;
class UPrimitiveComponent;
struct FHitResult;

/** Compares real V04 behavior after changing C's physics parameters. */
UCLASS()
class VEHICLESIM_API AVehicleV04ParameterResponseRunner : public AActor
{
	GENERATED_BODY()

public:
	AVehicleV04ParameterResponseRunner();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	FName GetTargetVehicleId() const;
	void StartScene();
	void PrepareTestSpace();
	void PrepareStage(int32 NewStage);
	void ResetAtStart();
	void SetDriveInput(float Throttle, float Brake, float Steering);
	void SetParameter(FName ParameterId, float Value);
	void FinishAcceptance();
	float ForwardSpeedKmh() const;
	float LateralSpeedKmh() const;
	float WheelTangentialSpeedKmh() const;
	void LogWheelResponse(const TCHAR* Phase) const;

	UPROPERTY(Transient)
	TObjectPtr<AVehicleActor> TestVehicle;

	UPROPERTY(Transient)
	TObjectPtr<AStaticMeshActor> TestFloor;

	UPROPERTY(Transient)
	TObjectPtr<UPhysicalMaterial> TestFloorPhysicalMaterial;

	FName TargetVehicleId = NAME_None;
	FTransform StartTransform = FTransform::Identity;
	int32 Stage = 0;
	double StageElapsedSeconds = 0.0;
	double ActionElapsedSeconds = -1.0;
	bool bActionStarted = false;
	bool bBrakeEngaged = false;
	bool bCompleted = false;
	float MinVehicleZAfterDrop = BIG_NUMBER;

	float MassLowSpeedKmh = 0.0f;
	float MassHighSpeedKmh = 0.0f;
	float TorqueLowSpeedKmh = 0.0f;
	float TorqueHighSpeedKmh = 0.0f;
	float BrakeLowSpeedKmh = 0.0f;
	float BrakeHighSpeedKmh = 0.0f;
	float BrakeLowEntrySpeedKmh = 0.0f;
	float BrakeHighEntrySpeedKmh = 0.0f;
	float FrictionLowSlideKmh = 0.0f;
	float FrictionHighSlideKmh = 0.0f;
	float SuspensionLowMinZ = 0.0f;
	float SuspensionHighMinZ = 0.0f;
	float SuspensionLowFinalZ = 0.0f;
	float SuspensionHighFinalZ = 0.0f;
	float SuspensionLowPeakSpringForce = 0.0f;
	float SuspensionHighPeakSpringForce = 0.0f;
	float SuspensionLowMinLength = 1.0f;
	float SuspensionHighMinLength = 1.0f;
	float SuspensionLowAppliedSpringRate = 0.0f;
	float SuspensionHighAppliedSpringRate = 0.0f;
};
