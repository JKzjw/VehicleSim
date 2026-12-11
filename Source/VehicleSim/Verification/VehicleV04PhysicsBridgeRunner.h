#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VehicleV04PhysicsBridgeRunner.generated.h"

class AVehicleActor;
class AStaticMeshActor;

/** Runtime smoke acceptance for the real V04 Chaos vehicle and UI-facing bridge. */
UCLASS()
class VEHICLESIM_API AVehicleV04PhysicsBridgeRunner : public AActor
{
	GENERATED_BODY()

public:
	AVehicleV04PhysicsBridgeRunner();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	FName GetTargetVehicleId() const;
	FName GetTargetSceneId() const;
	void StartScene();
	void FinishAcceptance();
	void SaveStageReports();
	void SetDriveInput(float Throttle, float Brake, float Steering, bool bHandbrake);
	bool ApplyProviderParameter(FName ParameterId, float Value);
	float GetForwardSpeedKmh() const;
	int32 GetGroundedWheelCount() const;
	void SampleMotionEnvelope();
	bool PlaceVehicleInsideS03Floor();
	float ResolveGroundZAtVehicle() const;
	void LogS03CollisionDiagnostics() const;
	void LogVehiclePhysicsDiagnostics(const TCHAR* Stage);

	UPROPERTY(Transient)
	TObjectPtr<AVehicleActor> TestVehicle;

	UPROPERTY(Transient)
	TObjectPtr<AStaticMeshActor> DebugFloor;

	UPROPERTY(Transient)
	TObjectPtr<AStaticMeshActor> ControlCube;

	int32 Phase = 0;
	FName TargetVehicleId = NAME_None;
	FName TargetSceneId = NAME_None;
	FName RequestedSpawnTag = NAME_None;
	double PhaseElapsedSeconds = 0.0;
	double TotalElapsedSeconds = 0.0;
	double NextDriveTraceSeconds = 0.0;
	int32 StageTickCount = 0;
	int32 DriveWarmupResetCount = 0;
	bool bCompleted = false;
	bool bTraceDriveSamples = false;

	bool bSceneSpawned = false;
	bool bSpawnInsideSceneBounds = false;
	bool bPhysicsReady = false;
	bool bMassTelemetryPassed = false;
	bool bFrictionTelemetryPassed = false;
	bool bTorqueAccepted = false;
	bool bBrakeAccepted = false;
	bool bSuspensionAccepted = false;
	bool bDrivePassed = false;
	bool bBrakePassed = false;
	bool bSteerPassed = false;
	bool bReversePassed = false;
	bool bResetPassed = false;
	bool bGroundContactPassed = false;
	bool bPoseStabilityPassed = false;
	bool bInitialGroundContactPassed = false;
	bool bControlCubeSpawned = false;
	bool bControlCubeLanded = false;

	float InitialActorZ = 0.0f;
	float ControlCubeZ = 0.0f;
	float ControlCubeVelocityZ = 0.0f;
	FTransform InitialActorTransform = FTransform::Identity;
	FTransform ResetReferenceTransform = FTransform::Identity;
	float DriveSpeedKmh = 0.0f;
	float SpeedBeforeBrakeKmh = 0.0f;
	float SpeedAfterBrakeKmh = 0.0f;
	float ReverseSpeedKmh = 0.0f;
	float PeakReverseSpeedKmh = 0.0f;
	float PeakDriveSpeedKmh = 0.0f;
	float DriveDistanceCm = 0.0f;
	float ResetGroundZ = 0.0f;
	float ResetMaxContactDeltaZ = 0.0f;
	float ResetYawErrorDeg = 0.0f;
	float ResetSpeedKmh = 0.0f;
	int32 ResetGroundedWheels = 0;
	FVector ResetLocationDelta = FVector::ZeroVector;
	float StartYawDegrees = 0.0f;
	float EndYawDegrees = 0.0f;
	int32 InitialGroundedWheels = 0;
	int32 MinimumGroundedWheels = 4;
	float MaximumBodyPitchDegrees = 0.0f;
	float MaximumBodyRollDegrees = 0.0f;
	float MaximumVerticalDriftCm = 0.0f;
	float MaximumAngularSpeedDegreesPerSecond = 0.0f;
};
