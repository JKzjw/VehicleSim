#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VehicleSceneSwitchRunner.generated.h"

class AVehicleActor;
class UVehicleSceneManagerSubsystem;

/** Exercises the registered S01 -> S02 -> S03 -> S04 -> S05 -> S01 path. */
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
	FString GetMarkerPath() const;
	int32 CountSceneCameras(FName SceneId) const;
	int32 CountActorsWithTag(FName Tag) const;
	int32 CountActorsWithScenePrefix(FName SceneId) const;
	FName ReadPreviousScene() const;
	void SavePreviousScene(FName SceneId) const;
	void WriteStageReport(FName SceneId, bool bPassed, const FString& Detail);
	void Finish(bool bPassed, const FString& Detail);

	bool bRequested = false;
	bool bInitialActivationRequested = false;
	bool bCompleted = false;
	double ElapsedSeconds = 0.0;
	int32 LastCameraCount = 0;
	int32 LastSpawnCount = 0;
	int32 LastResidualCount = 0;
};
