#pragma once

#include "CoreMinimal.h"
#include "Core/Interfaces/VehicleControlInterface.h"
#include "GameFramework/Pawn.h"
#include "VehicleActor.generated.h"

class UActorComponent;
class UStaticMeshComponent;
class USceneComponent;
class UProceduralMeshComponent;
class UVehiclePartController;
class UVehicleProfileDataAsset;
class UVehicleChaosPhysicsComponent;

/**
 * Native base for BP_Vehicle_VXX.
 *
 * This actor owns the fixed component hierarchy from the shared interface
 * specification. Vehicle-specific meshes are assigned to the named mesh
 * components by a Blueprint child, while motion remains centralized in
 * UVehiclePartController.
 */
UCLASS(Blueprintable)
class VEHICLESIM_API AVehicleActor : public APawn, public IVehicleControlInterface
{
	GENERATED_BODY()

public:
	AVehicleActor();

	virtual void OnConstruction(const FTransform& Transform) override;

	void EnsurePhysicsReadyForAcceptance();

	UFUNCTION(BlueprintCallable, Category = "Vehicle|Hierarchy")
	bool ValidateFixedHierarchy(TArray<FString>& OutErrors) const;

	UFUNCTION(BlueprintCallable, Category = "Vehicle|Parts")
	void RefreshPartBindings();

	UFUNCTION(BlueprintCallable, Category = "Vehicle|Physics")
	void RefreshVehiclePhysicsComponent();

	UFUNCTION(BlueprintCallable, Category = "Vehicle|Physics")
	void SetVehiclePhysicsComponent(UActorComponent* InPhysicsComponent);

	UFUNCTION(BlueprintPure, Category = "Vehicle|Physics")
	UActorComponent* GetVehiclePhysicsComponent() const;

	UFUNCTION(BlueprintPure, Category = "Vehicle|Collision")
	bool HasImpactDeformation() const;

	UFUNCTION(BlueprintCallable, Category = "Vehicle|Collision")
	void ApplyCollisionDamage(float ImpactSpeedKmh, float ImpactImpulseNs);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Config")
	TObjectPtr<UVehicleProfileDataAsset> VehicleProfile;

	/** Optional C-owned component implementing VehiclePhysicsProviderInterface. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle|Physics")
	TObjectPtr<UActorComponent> VehiclePhysicsComponent;

	/** Maximum visual steering angle of each front wheel, in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Drive",
		meta = (ClampMin = "0.0", ClampMax = "90.0"))
	float MaxFrontWheelSteerAngleDegrees = 35.0f;

	/** Physical wheel radius used to convert travel distance into spin angle. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Drive",
		meta = (ClampMin = "0.05"))
	float WheelRadiusMeters = 0.35f;

	/** Steering wheel visual rotation per degree of front-wheel rotation. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Drive",
		meta = (ClampMin = "0.0"))
	float SteeringWheelRotationMultiplier = 10.0f;

	/** Default matches Unreal X-forward/Z-up rolling; set to 1 to invert an asset. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Drive",
		meta = (ClampMin = "-1.0", ClampMax = "1.0"))
	float WheelSpinDirection = -1.0f;

	/** How quickly the visual steering value follows the requested input. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Drive",
		meta = (ClampMin = "0.0"))
	float SteeringVisualInterpolationSpeed = 8.0f;

	/** Prevent editor hitches from producing large, visually meaningless wheel jumps. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Drive",
		meta = (ClampMin = "0.001", ClampMax = "0.25", Units = "s"))
	float MaxDriveVisualDeltaSeconds = 0.1f;

	/** Same actor contacts inside this window are reported only once. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Collision",
		meta = (ClampMin = "0.0", Units = "s"))
	float ImpactEventCooldownSeconds = 0.15f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Collision",
		meta = (ClampMin = "0.0", Units = "km/h"))
	float VisualDeformationMinSpeedKmh = 10.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Collision",
		meta = (ClampMin = "0.0"))
	float VisualDeformationMinImpulseNs = 2000.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Collision",
		meta = (ClampMin = "0.0", Units = "cm"))
	float VisualCrushDepthCm = 24.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Collision",
		meta = (ClampMin = "0.0", Units = "cm"))
	float VisualCrushLiftCm = 10.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Collision",
		meta = (ClampMin = "0.0", Units = "deg"))
	float VisualHoodLiftDegrees = 24.0f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Hierarchy")
	TObjectPtr<UStaticMeshComponent> VehicleRoot;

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

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Physics")
	TObjectPtr<UVehicleChaosPhysicsComponent> ChaosVehicleMovement;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle|Parts")
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> FrontPlateVisual;

	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> RearPlateVisual;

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
	virtual void BeginPlay() override;
	virtual void PostInitializeComponents() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void NotifyHit(
		UPrimitiveComponent* MyComp,
		AActor* Other,
		UPrimitiveComponent* OtherComp,
		bool bSelfMoved,
		FVector HitLocation,
		FVector HitNormal,
		FVector NormalImpulse,
		const FHitResult& Hit) override;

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

	UFUNCTION()
	void HandleRootHit(
		UPrimitiveComponent* HitComponent,
		AActor* OtherActor,
		UPrimitiveComponent* OtherComponent,
		FVector NormalImpulse,
		const FHitResult& Hit);

private:
	TArray<FVehiclePartDefinition> BuildDefaultPartDefinitions() const;
	void ConfigureChaosPhysics();
	void EnsureRootPhysicsState();
	void CacheDriveRestTransforms();
	void CreateV05PlateVisuals();
	void ApplyDriveVisuals(float DeltaSeconds);
	void ResetDriveVisuals();
	void ApplyRotationFromRest(
		USceneComponent* Pivot,
		const FTransform& RestTransform,
		const FVector& Axis,
		float AngleDegrees);
	void ApplyImpactDeformation(float ImpactSpeedKmh, float ImpactImpulseNs);
	void RestoreImpactDeformation();
	void FinalizeVehicleResetCorrection();

	float ThrottleInput = 0.0f;
	float BrakeInput = 0.0f;
	float SteeringInput = 0.0f;
	bool bHandbrakeInput = false;
	float SmoothedSteeringInput = 0.0f;
	float AccumulatedWheelSpinDegrees = 0.0f;
	float CurrentFrontWheelAngleDegrees = 0.0f;
	float WheelVisualLogElapsed = 0.0f;
	float PreparedChassisFloorClearanceCm = 30.0f;
	float PreparedChassisCollisionCenterXCm = 0.0f;
	bool bCenterPreparedChassisCollisionX = false;
	bool bChaosPhysicsPrepared = false;

	FTransform WheelFLSteerRestTransform = FTransform::Identity;
	FTransform WheelFRSteerRestTransform = FTransform::Identity;
	FTransform WheelFLSpinRestTransform = FTransform::Identity;
	FTransform WheelFRSpinRestTransform = FTransform::Identity;
	FTransform WheelRLSpinRestTransform = FTransform::Identity;
	FTransform WheelRRSpinRestTransform = FTransform::Identity;
	FTransform WheelFLVisualRestTransform = FTransform::Identity;
	FTransform WheelFRVisualRestTransform = FTransform::Identity;
	FTransform WheelRLVisualRestTransform = FTransform::Identity;
	FTransform WheelRRVisualRestTransform = FTransform::Identity;
	FTransform SteeringWheelRestTransform = FTransform::Identity;
	FTransform BodyImpactRestTransform = FTransform::Identity;
	FTransform HoodHingeImpactRestTransform = FTransform::Identity;
	float ImpactDeformationAlpha = 0.0f;
	bool bImpactDeformationApplied = false;
	bool bResetCorrectionPending = false;
	FTimerHandle ResetCorrectionTimer;
	FTransform PendingResetTransform = FTransform::Identity;

	UPROPERTY(Transient)
	TObjectPtr<AActor> LastImpactActor;

	float LastImpactSpeedKmh = 0.0f;
	float LastImpactImpulseNewtonSeconds = 0.0f;
	FString LastImpactObjectName;
	double LastImpactEventTime = -1.0e9;
};
