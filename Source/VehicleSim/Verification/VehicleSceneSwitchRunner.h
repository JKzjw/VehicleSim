#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VehicleSceneSwitchRunner.generated.h"

class AVehicleActor;
class UVehicleSceneManagerSubsystem;

/** Exercises the registered S03 -> S04 -> S05 travel path. */
UCLASS()
class VEHICLESIM_API AVehicleSceneSwitchRunner : public AActor
{
	GENERATED_BODY()

public:
	AVehicleSceneSwitchRunner();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	UVehicleSceneManagerSubsystem* GetSceneManager() const;
	FString GetCurrentMapName() const;
	void WriteStageReport(FName SceneId, bool bPassed, const FString& Detail);
	void Finish(bool bPassed, const FString& Detail);

	bool bRequested = false;
	bool bCompleted = false;
	double ElapsedSeconds = 0.0;
};
