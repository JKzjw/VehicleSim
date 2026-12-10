#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VehicleV04HeadOnRunner.generated.h"

class AVehicleActor;
class UPrimitiveComponent;
struct FHitResult;

/** Runs a real dual-V04 head-on collision and reset check inside S03. */
UCLASS()
class VEHICLESIM_API AVehicleV04HeadOnRunner : public AActor
{
	GENERATED_BODY()

public:
	AVehicleV04HeadOnRunner();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	FName GetTargetVehicleId(const TCHAR* ParameterName) const;
	FString GetReportPath() const;
	void StartScene();
	void FinishAcceptance();
	void CaptureImpactScreenshot();

	UFUNCTION()
	void HandleVehicleAHit(
		UPrimitiveComponent* HitComponent,
		AActor* OtherActor,
		UPrimitiveComponent* OtherComponent,
		FVector NormalImpulse,
		const FHitResult& Hit);

	UFUNCTION()
	void HandleVehicleBHit(
		UPrimitiveComponent* HitComponent,
		AActor* OtherActor,
		UPrimitiveComponent* OtherComponent,
		FVector NormalImpulse,
		const FHitResult& Hit);

	UPROPERTY(Transient)
	TObjectPtr<AVehicleActor> VehicleA;

	UPROPERTY(Transient)
	TObjectPtr<AVehicleActor> VehicleB;

	int32 Phase = 0;
	FName TargetVehicleIdA = TEXT("V04");
	FName TargetVehicleIdB = TEXT("V04");
	FName TargetSceneId = TEXT("S03");
	double PhaseElapsedSeconds = 0.0;
	int32 CollisionEvents = 0;
	bool bCompleted = false;
	bool bVisualizationMode = false;
	bool bScreenshotRequested = false;
	bool bVehicleANotified = false;
	bool bVehicleBNotified = false;
	bool bVisualDeformationA = false;
	bool bVisualDeformationB = false;
	FTimerHandle ImpactScreenshotTimer;

	FTransform InitialA = FTransform::Identity;
	FTransform InitialB = FTransform::Identity;
	float ImpactLocalXA = 0.0f;
	float ImpactLocalXB = 0.0f;
	float ImpactImpulseA = 0.0f;
	float ImpactImpulseB = 0.0f;
	float SpeedBeforeImpactA = 0.0f;
	float SpeedBeforeImpactB = 0.0f;
	float SpeedAfterImpactA = 0.0f;
	float SpeedAfterImpactB = 0.0f;
	float ResetImmediateSpeedAKmh = 0.0f;
	float ResetImmediateSpeedBKmh = 0.0f;
};
