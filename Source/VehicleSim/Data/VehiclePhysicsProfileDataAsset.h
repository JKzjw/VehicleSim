#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "VehiclePhysicsProfileDataAsset.generated.h"

class UStaticMesh;

/** Data-driven tuning for C's Chaos wheeled vehicle provider. */
UCLASS(BlueprintType)
class VEHICLESIM_API UVehiclePhysicsProfileDataAsset : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mass", meta = (ClampMin = "1.0"))
	float MassKg = 2700.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mass")
	FVector CenterOfMass = FVector(-180.0f, 0.0f, 50.0f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chassis", meta = (ClampMin = "1.0"))
	float ChassisWidthCm = 190.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chassis", meta = (ClampMin = "1.0"))
	float ChassisHeightCm = 155.0f;

	/** Lower face of the main chassis proxy above the wheel contact plane. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chassis", meta = (ClampMin = "0.0"))
	float ChassisFloorClearanceCm = 60.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chassis")
	bool bCenterChassisCollisionX = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chassis")
	float ChassisCollisionCenterXCm = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chassis")
	TSoftObjectPtr<UStaticMesh> ChassisCollisionMesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aerodynamics", meta = (ClampMin = "0.0"))
	float DragCoefficient = 0.42f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aerodynamics", meta = (ClampMin = "0.0"))
	float DownforceCoefficient = 0.12f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Engine", meta = (ClampMin = "0.0"))
	float MaxEngineTorqueNm = 420.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Engine", meta = (ClampMin = "1.0"))
	float MaxEngineRpm = 4500.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Engine", meta = (ClampMin = "1.0"))
	float EngineIdleRpm = 900.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Brakes", meta = (ClampMin = "0.0"))
	float MaxBrakeTorqueNm = 2200.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Brakes", meta = (ClampMin = "0.0"))
	float MaxHandbrakeTorqueNm = 3600.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Tires", meta = (ClampMin = "0.0"))
	float FrontTireFriction = 1.8f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Tires", meta = (ClampMin = "0.0"))
	float RearTireFriction = 1.8f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Suspension", meta = (ClampMin = "0.0"))
	float FrontSuspensionStiffness = 340.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Suspension", meta = (ClampMin = "0.0"))
	float RearSuspensionStiffness = 380.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Suspension", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float FrontSuspensionDamping = 0.62f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Suspension", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float RearSuspensionDamping = 0.66f;

	/** Fraction of dynamic wheel-load transfer used by Chaos' force suspension. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Suspension", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float WheelLoadRatio = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Steering", meta = (ClampMin = "0.1", ClampMax = "90.0"))
	float MaxSteeringAngleDegrees = 35.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wheels")
	FVector FrontLeftWheelOffset = FVector(-0.246f, -90.609f, 47.686f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wheels")
	FVector FrontRightWheelOffset = FVector(-0.246f, 90.609f, 47.686f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wheels")
	FVector RearLeftWheelOffset = FVector(-374.867f, -90.633f, 47.686f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wheels")
	FVector RearRightWheelOffset = FVector(-374.867f, 90.623f, 47.686f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wheels", meta = (ClampMin = "1.0"))
	float WheelRadiusCm = 47.686f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wheels", meta = (ClampMin = "1.0"))
	float WheelWidthCm = 30.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wheels", meta = (ClampMin = "1.0"))
	float WheelMassKg = 42.0f;
};
