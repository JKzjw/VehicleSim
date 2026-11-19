#pragma once

#include "CoreMinimal.h"
#include "Core/Interfaces/VehicleControlInterface.h"
#include "GameFramework/Actor.h"
#include "VehicleActor.generated.h"

class UStaticMeshComponent;
class USceneComponent;
class UVehiclePartController;
class UVehicleProfileDataAsset;

/**
 * Native base for BP_Vehicle_VXX.
 *
 * This actor owns the fixed component hierarchy from the shared interface
 * specification. Vehicle-specific meshes are assigned to the named mesh
 * components by a Blueprint child, while motion remains centralized in
 * UVehiclePartController.
 */
UCLASS(Blueprintable)
class VEHICLESIM_API AVehicleActor : public AActor, public IVehicleControlInterface
{
	GENERATED_BODY()

public:
	AVehicleActor();

	UFUNCTION(BlueprintCallable, Category = "Vehicle|Hierarchy")
	bool ValidateFixedHierarchy(TArray<FString>& OutErrors) const;

	UFUNCTION(BlueprintCallable, Category = "Vehicle|Parts")
	void RefreshPartBindings();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Config")
	TObjectPtr<UVehicleProfileDataAsset> VehicleProfile;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Hierarchy")
	TObjectPtr<USceneComponent> VehicleRoot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Hierarchy")
	TObjectPtr<USceneComponent> VisualRoot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Hierarchy")
	TObjectPtr<USceneComponent> PhysicsRoot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Hierarchy")
	TObjectPtr<USceneComponent> CameraRoot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Hierarchy")
	TObjectPtr<USceneComponent> AudioRoot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UVehiclePartController> VehiclePartController;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> Hinge_Door_FL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Door_FL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> Hinge_Door_FR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Door_FR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> Hinge_Door_RL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Door_RL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> Hinge_Door_RR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Door_RR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> Hinge_Hood;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Hood;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> Hinge_Trunk;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Trunk;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> SteeringWheelPivot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> SteeringWheel;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> WheelFL_Steer;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> WheelFL_Spin;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Wheel_FL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> WheelFR_Steer;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> WheelFR_Spin;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Wheel_FR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> WheelRL_Spin;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Wheel_RL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<USceneComponent> WheelRR_Spin;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Wheel_RR;

protected:
	virtual void PostInitializeComponents() override;

	virtual void SetDriveInput_Implementation(
		float Throttle,
		float Brake,
		float Steering,
		bool bHandbrake) override;
	virtual void SetPartTarget_Implementation(
		EVehiclePartId PartId,
		float Target,
		bool bSnap) override;
	virtual void SetPartLocked_Implementation(
		EVehiclePartId PartId,
		bool bLocked) override;
	virtual void ResetVehicle_Implementation(
		const FTransform& WorldTransform) override;
	virtual void SetPhysicsParameter_Implementation(
		FName ParameterId,
		float Value) override;
	virtual FVehicleTelemetry GetVehicleTelemetry_Implementation() override;

	UFUNCTION()
	void HandlePartChanged(EVehiclePartId PartId, float CurrentValue);

private:
	TArray<FVehiclePartDefinition> BuildDefaultPartDefinitions() const;

	float ThrottleInput = 0.0f;
	float BrakeInput = 0.0f;
	float SteeringInput = 0.0f;
	bool bHandbrakeInput = false;
};
