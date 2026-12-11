#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VehicleRuntimePerformanceRunner.generated.h"

UCLASS()
class VEHICLESIM_API AVehicleRuntimePerformanceRunner : public AActor
{
	GENERATED_BODY()

public:
	AVehicleRuntimePerformanceRunner();

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void StartScene();
	void BeginSampling();
	void FinishSampling();
	void ProbeViewport();

	FName TargetVehicleId;
	FName TargetSceneId;
	TArray<double> FrameTimes;
	double WarmupStartTime = 0.0;
	double MeasurementStartTime = 0.0;
	int32 ViewportWidth = 0;
	int32 ViewportHeight = 0;
	bool bSceneReady = false;
	bool bSampling = false;
	bool bFinished = false;
};
