#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/Interfaces/VehiclePhysicsProviderInterface.h"
#include "GameFramework/Actor.h"
#include "VehicleDriveTestRunner.generated.h"

class AVehicleActor;

UCLASS()
class UVehiclePhysicsBridgeTestProvider
	: public UActorComponent
	, public IVehiclePhysicsProviderInterface
{
	GENERATED_BODY()

public:
	UVehiclePhysicsBridgeTestProvider();

	virtual FVehiclePhysicsTelemetry GetPhysicsTelemetry_Implementation() override;
	virtual bool SetPhysicsParameter_Implementation(
		FName ParameterId,
		float Value) override;

private:
	float MassKg = 1650.0f;
	float FrontFriction = 0.9f;
	float RearFriction = 0.8f;
	float EngineTorqueNm = 420.0f;
	float BrakeTorqueNm = 680.0f;
	float SuspensionStiffnessFront = 3200.0f;
	float SuspensionStiffnessRear = 3500.0f;
	float SuspensionDampingFront = 280.0f;
	float SuspensionDampingRear = 300.0f;
	float MaxSteeringAngleDegrees = 35.0f;
};

/**
 * Development-only PIE harness used to verify steering and wheel animation.
 * Spawn this actor before PIE; it creates BP_Vehicle_Test on BeginPlay.
 */
UCLASS()
class VEHICLESIM_API AVehicleDriveTestRunner : public AActor
{
	GENERATED_BODY()

public:
	AVehicleDriveTestRunner();

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void AdvanceTest(float DeltaSeconds);
	void CaptureSnapshot(const TCHAR* Label);
	void RunPhysicsBridgeTest();

	UPROPERTY(Transient)
	TObjectPtr<AVehicleActor> TestVehicle;

	UPROPERTY(Transient)
	TObjectPtr<UVehiclePhysicsBridgeTestProvider> PhysicsTestProvider;

	float PhaseElapsedSeconds = 0.0f;
	int32 Phase = 0;
	bool bPhysicsBridgePassed = false;
	bool bCompleted = false;
};
