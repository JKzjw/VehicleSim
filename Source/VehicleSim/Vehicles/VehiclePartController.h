#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/Types/VehicleTypes.h"
#include "VehiclePartController.generated.h"

class USceneComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(
	FOnVehiclePartChanged,
	EVehiclePartId,
	PartId,
	float,
	CurrentValue);

struct FVehiclePartRuntimeState
{
	FVehiclePartDefinition Definition;
	TWeakObjectPtr<USceneComponent> PivotComponent;
	TWeakObjectPtr<USceneComponent> MeshComponent;
	FTransform RestTransform = FTransform::Identity;
	float CurrentValue = 0.0f;
	float TargetValue = 0.0f;
	bool bLocked = false;
};

/**
 * Owns normalized part state and applies it to the fixed pivot hierarchy.
 *
 * Part target is clamped to [0, 1]. Hinge and rotate parts map target to
 * MaxAngleDegrees from the vehicle profile; slider parts map target to the
 * same value as a local-space offset. Wheel steer/spin motion is reserved for
 * the driving layer and is intentionally not driven by SetPartTarget.
 */
UCLASS(ClassGroup = (VehicleSim), meta = (BlueprintSpawnableComponent))
class VEHICLESIM_API UVehiclePartController : public UActorComponent
{
	GENERATED_BODY()

public:
	UVehiclePartController();

	void InitializeParts(const TArray<FVehiclePartDefinition>& InDefinitions);

	UFUNCTION(BlueprintCallable, Category = "Vehicle|Parts")
	bool SetPartTarget(EVehiclePartId PartId, float Target, bool bSnap);

	UFUNCTION(BlueprintCallable, Category = "Vehicle|Parts")
	bool SetPartLocked(EVehiclePartId PartId, bool bLocked);

	UFUNCTION(BlueprintCallable, Category = "Vehicle|Parts")
	void SnapAllParts();

	UFUNCTION(BlueprintCallable, Category = "Vehicle|Parts")
	void ResetAllParts();

	UFUNCTION(BlueprintPure, Category = "Vehicle|Parts")
	float GetPartCurrentValue(EVehiclePartId PartId) const;

	UFUNCTION(BlueprintPure, Category = "Vehicle|Parts")
	float GetPartTargetValue(EVehiclePartId PartId) const;

	UFUNCTION(BlueprintPure, Category = "Vehicle|Parts")
	bool IsPartLocked(EVehiclePartId PartId) const;

	UFUNCTION(BlueprintPure, Category = "Vehicle|Parts")
	bool HasPart(EVehiclePartId PartId) const;

	UPROPERTY(BlueprintAssignable, Category = "Vehicle|Parts")
	FOnVehiclePartChanged OnPartChanged;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Parts",
		meta = (ClampMin = "0.0"))
	float InterpolationSpeed = 4.0f;

protected:
	virtual void BeginPlay() override;
	virtual void TickComponent(
		float DeltaTime,
		ELevelTick TickType,
		FActorComponentTickFunction* ThisTickFunction) override;

private:
	USceneComponent* FindSceneComponentByName(FName ComponentName) const;
	USceneComponent* ResolvePivotForPart(EVehiclePartId PartId) const;
	FName ResolveMeshName(const FVehiclePartDefinition& Definition) const;
	void ApplyPartTransform(FVehiclePartRuntimeState& State);
	void BroadcastPartChanged(const FVehiclePartRuntimeState& State);
	bool UsesNormalizedTarget(EVehiclePartMotionType MotionType) const;
	FVector AxisToVector(EVehicleMotionAxis Axis) const;
	int32 FindPartIndex(EVehiclePartId PartId) const;

	TArray<FVehiclePartRuntimeState> RuntimeStates;
};
