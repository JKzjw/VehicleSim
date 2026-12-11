#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VehicleSceneObstacleRunner.generated.h"

class AVehicleActor;
class UPrimitiveComponent;
struct FHitResult;

/** Launches a real Chaos vehicle into a C-audited scene obstacle. */
UCLASS()
class VEHICLESIM_API AVehicleSceneObstacleRunner : public AActor
{
	GENERATED_BODY()

public:
	AVehicleSceneObstacleRunner();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	FName GetTargetVehicleId() const;
	FName GetTargetSceneId() const;
	void StartScene();
	void RetryObstacleSetup();
	void BeginObstacleSetup();
	void ConfigureEnvironmentCollision();
	float ResolveGroundZ(const FVector& Location) const;
	bool FindObstacle();
	FTransform BuildImpactStart(
		const FVector& ImpactPoint,
		const FVector& IncomingDirection,
		float GroundZ) const;
	float ComputeForwardExtent(const FVector& Direction) const;
	void LaunchVehicle();
	void StopVehicle();
	void FinishAcceptance();

	UFUNCTION()
	void HandleVehicleHit(
		UPrimitiveComponent* HitComponent,
		AActor* OtherActor,
		UPrimitiveComponent* OtherComponent,
		FVector NormalImpulse,
		const FHitResult& Hit);

	UPROPERTY(Transient)
	TObjectPtr<AVehicleActor> TestVehicle;

	FName TargetVehicleId = NAME_None;
	FName TargetSceneId = NAME_None;
	FName ForcedObstacleActorLabel = NAME_None;
	FVector ForcedImpactPoint = FVector::ZeroVector;
	FString TargetCategory;
	bool bHasForcedImpactPoint = false;
	FTransform SceneSpawnTransform = FTransform::Identity;
	FTransform ImpactStartTransform = FTransform::Identity;
	FVector ImpactPoint = FVector::ZeroVector;
	FVector IncomingDirection = FVector::ForwardVector;
	FString TargetActorName;
	FString TargetComponentName;

	int32 Phase = 0;
	double PhaseElapsedSeconds = 0.0;
	bool bCompleted = false;
	bool bHit = false;
	bool bDeformation = false;
	bool bResetPassed = false;
	bool bGroundValidated = false;
	int32 ResetGroundedWheels = 0;
	int32 SetupAttempts = 0;
	FTimerHandle SetupTimer;

	float SpeedBeforeKmh = 0.0f;
	float SpeedAfterKmh = 0.0f;
	float Impulse = 0.0f;
	float ImpactLocalX = 0.0f;
	float ForwardExtentCm = 0.0f;
	float GroundZ = 0.0f;
	float ResetGroundZ = 0.0f;
	float ResetMaxContactDeltaZ = 0.0f;
	float ResetYawErrorDeg = 0.0f;
	float ResetSpeedKmh = 0.0f;
	FVector ResetLocationDelta = FVector::ZeroVector;
	float ForcedTargetHitErrorCm = 0.0f;
	float ForcedTargetHitHorizontalErrorCm = 0.0f;
};
