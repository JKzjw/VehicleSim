#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VehicleDriveTestRunner.generated.h"

class AVehicleActor;

/**
 * Development-only PIE harness used to verify steering and wheel animation.
 * Spawn this actor before PIE; it creates BP_Vehicle_Test on BeginPlay.
 */
UCLASS()
class VEHICLESIM_API AVehicleDriveTestRunner : public AActor
{
	GENERATED_BODY()

public:
	AVehicleDriveTestRunner();

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void AdvanceTest(float DeltaSeconds);
	void CaptureSnapshot(const TCHAR* Label);

	UPROPERTY(Transient)
	TObjectPtr<AVehicleActor> TestVehicle;

	float PhaseElapsedSeconds = 0.0f;
	int32 Phase = 0;
	bool bCompleted = false;
};
