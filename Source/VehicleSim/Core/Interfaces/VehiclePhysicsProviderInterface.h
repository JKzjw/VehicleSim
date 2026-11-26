#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "VehiclePhysicsProviderInterface.generated.h"

/**
 * Partial physics telemetry supplied by the component that owns vehicle
 * physics. AVehicleActor layers shared input, speed and collision telemetry
 * over this provider snapshot.
 */
USTRUCT(BlueprintType)
struct VEHICLESIM_API FVehiclePhysicsTelemetry
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Physics")
	bool bAvailable = false;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Physics")
	float EngineRpm = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Physics")
	int32 Gear = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Physics")
	float MassKg = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Physics")
	float CurrentFriction = 0.0f;
};

UINTERFACE(MinimalAPI, Blueprintable)
class UVehiclePhysicsProviderInterface : public UInterface
{
	GENERATED_BODY()
};

/**
 * Optional bridge implemented by C's physics component.
 * A does not depend on C's concrete component type.
 */
class VEHICLESIM_API IVehiclePhysicsProviderInterface
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "Vehicle|Physics")
	FVehiclePhysicsTelemetry GetPhysicsTelemetry();

	/**
	 * Applies a shared physics parameter. Return false when ParameterId is
	 * unsupported or Value is invalid so the vehicle can report the failure.
	 */
	UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "Vehicle|Physics")
	bool SetPhysicsParameter(FName ParameterId, float Value);
};
