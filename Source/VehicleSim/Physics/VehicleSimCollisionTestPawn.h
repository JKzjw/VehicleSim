#pragma once

#include "CoreMinimal.h"
#include "Core/Interfaces/VehicleControlInterface.h"
#include "GameFramework/Pawn.h"
#include "VehicleSimCollisionTestPawn.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

UCLASS()
class VEHICLESIM_API AVehicleSimCollisionTestPawn
	: public APawn
	, public IVehicleControlInterface
{
	GENERATED_BODY()

public:
	AVehicleSimCollisionTestPawn();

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

	void SetInitialTransform(const FTransform& InTransform);
	void SetPhysicsVelocity(const FVector& Velocity);
	void SetVisualizationEnabled(const FColor& InDebugColor);
	FVector GetPhysicsVelocity() const;
	class UBoxComponent* GetPhysicsBody() const { return PhysicsBody; }

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void BuildVehicleVisuals();

	UFUNCTION()
	void HandleHit(
		UPrimitiveComponent* HitComponent,
		AActor* OtherActor,
		UPrimitiveComponent* OtherComponent,
		FVector NormalImpulse,
		const FHitResult& Hit);

	UPROPERTY(VisibleAnywhere, Category = "Physics")
	TObjectPtr<UBoxComponent> PhysicsBody;

	UPROPERTY(VisibleAnywhere, Category = "Visual")
	TObjectPtr<UStaticMeshComponent> CollisionPreview;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> VehicleVisualParts;

	FTransform InitialTransform;
	float ThrottleInput = 0.0f;
	float BrakeInput = 0.0f;
	float SteeringInput = 0.0f;
	float LastImpactSpeedKmh = 0.0f;
	float LastImpactImpulse = 0.0f;
	TObjectPtr<AActor> LastImpactObject = nullptr;
	FColor DebugColor = FColor::White;
	bool bVisualizationEnabled = false;
	bool bVehicleVisualsBuilt = false;
};
