#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "Core/Types/VehicleTypes.h"
#include "VehicleControlInterface.generated.h"

UINTERFACE(MinimalAPI, Blueprintable)
class UVehicleControlInterface : public UInterface
{
	GENERATED_BODY()
};

class VEHICLESIM_API IVehicleControlInterface
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "Vehicle|Control",
		meta = (Throttle = "-1..1", Brake = "0..1", Steering = "-1..1"))
	void SetDriveInput(float Throttle, float Brake, float Steering, bool bHandbrake);

	UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "Vehicle|Control",
		meta = (Target = "0..1; 0=closed, 1=maximum opening"))
	void SetPartTarget(EVehiclePartId PartId, float Target, bool bSnap);

	UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "Vehicle|Control")
	void SetPartLocked(EVehiclePartId PartId, bool bLocked);

	UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "Vehicle|Control")
	void ResetVehicle(const FTransform& WorldTransform);

	UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "Vehicle|Physics")
	void SetPhysicsParameter(FName ParameterId, float Value);

	UFUNCTION(BlueprintCallable, BlueprintNativeEvent, Category = "Vehicle|Telemetry")
	FVehicleTelemetry GetVehicleTelemetry();

	UFUNCTION(BlueprintImplementableEvent, Category = "Vehicle|Events")
	void OnPartChanged(EVehiclePartId PartId, float CurrentValue);

	UFUNCTION(BlueprintImplementableEvent, Category = "Vehicle|Events")
	void OnVehicleImpact(AActor* OtherActor, float ImpactSpeed, float ImpactImpulse, FVector HitLocation);

	UFUNCTION(BlueprintImplementableEvent, Category = "Vehicle|Events")
	void OnVehicleReset();

	UFUNCTION(BlueprintImplementableEvent, Category = "Vehicle|Events")
	void OnPhysicsParameterChanged(FName ParameterId, float Value);
};

