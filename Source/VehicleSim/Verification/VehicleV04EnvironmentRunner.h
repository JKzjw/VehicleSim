#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VehicleV04EnvironmentRunner.generated.h"

class AVehicleActor;
class UPrimitiveComponent;
class UStaticMeshComponent;
struct FHitResult;

/** Validates real V04 impacts against S03 walls and the showroom podium. */
UCLASS()
class VEHICLESIM_API AVehicleV04EnvironmentRunner : public AActor
{
	GENERATED_BODY()

public:
	AVehicleV04EnvironmentRunner();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	FName GetTargetVehicleId() const;
	void StartScene();
	void FinishAcceptance();
	bool FindWallAndPodium();
	bool FindPodiumSide(
		const FBox& EnvironmentBounds,
		FVector& OutIncomingDirection,
		FVector& OutImpactPoint,
		float& OutPodiumTopZ);
	FTransform BuildImpactStart(
		const FVector& ImpactPoint,
		const FVector& IncomingDirection,
		float ImpactGapCm);
	void LaunchVehicle(float SpeedCmPerSecond);
	void StopVehicle();

	UFUNCTION()
	void HandleVehicleHit(
		UPrimitiveComponent* HitComponent,
		AActor* OtherActor,
		UPrimitiveComponent* OtherComponent,
		FVector NormalImpulse,
		const FHitResult& Hit);

	UPROPERTY(Transient)
	TObjectPtr<AVehicleActor> TestVehicle;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> CollisionProxyComponent;

	int32 Phase = 0;
	FName TargetVehicleId = NAME_None;
	double PhaseElapsedSeconds = 0.0;
	bool bCompleted = false;
	bool bWallHit = false;
	bool bPodiumHit = false;
	bool bWallDeformation = false;
	bool bPodiumDeformation = false;
	bool bWallResetPassed = false;
	bool bPodiumResetPassed = false;

	FVector WallIncomingDirection = FVector::ForwardVector;
	FVector PodiumIncomingDirection = FVector::ForwardVector;
	FVector WallImpactPoint = FVector::ZeroVector;
	FVector PodiumImpactPoint = FVector::ZeroVector;
	float PodiumTopZ = 0.0f;
	FTransform WallStart = FTransform::Identity;
	FTransform PodiumStart = FTransform::Identity;

	float WallImpactLocalX = 0.0f;
	float PodiumImpactLocalX = 0.0f;
	float WallImpulse = 0.0f;
	float PodiumImpulse = 0.0f;
	float WallSpeedBeforeKmh = 0.0f;
	float PodiumSpeedBeforeKmh = 0.0f;
	float WallSpeedAfterKmh = 0.0f;
	float PodiumSpeedAfterKmh = 0.0f;
	float WallFrontGapCm = 0.0f;
	float PodiumFrontGapCm = 0.0f;
	float PodiumFrontGapAfterCm = 0.0f;
	FVector WallResetDelta = FVector::ZeroVector;
	FVector PodiumResetDelta = FVector::ZeroVector;
};
