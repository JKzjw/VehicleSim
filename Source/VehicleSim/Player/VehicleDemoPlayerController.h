#pragma once

#include "CoreMinimal.h"
#include "Core/Types/VehicleTypes.h"
#include "GameFramework/PlayerController.h"
#include "VehicleDemoPlayerController.generated.h"

class ACameraActor;
class APointLight;
class AVehicleActor;
class UVehicleInteractiveHUD;
class UVehicleSceneManagerSubsystem;

UCLASS()
class VEHICLESIM_API AVehicleDemoPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AVehicleDemoPlayerController();

	virtual void BeginPlay() override;
	virtual void SetupInputComponent() override;
	virtual void PlayerTick(float DeltaTime) override;

	void StartInteractiveDemo();
	void ShowStatus(const FString& Message);

	bool UseSingleVehicle(FName VehicleId);
	bool AddVehicle(FName VehicleId);
	bool RemoveLastVehicle();
	void RespawnCurrentScene();
	void SwitchScene(FName SceneId);
	bool IsSceneAvailable(FName SceneId) const;
	void CycleControlledVehicle();
	void ResetControlledVehicle();
	void TogglePart(EVehiclePartId PartId);

	AVehicleActor* GetControlledVehicle() const { return ControlledVehicle; }
	const TArray<FName>& GetActiveVehicleIds() const { return ActiveVehicleIds; }
	FString GetStatusMessage() const { return StatusMessage; }
	FName GetActiveSceneId() const { return ActiveSceneId; }

private:
	bool IsAutomationMode() const;
	UVehicleSceneManagerSubsystem* GetSceneManager() const;
	bool SetVehicleRoster(const TArray<FName>& VehicleIds);
	void ArrangeVehicles();
	void SetControlledVehicle(AVehicleActor* Vehicle);
	void EnsureDriveGear(int32 Gear);
	void UpdateChaseCamera();
	void CreateInteractiveHUD();
	void TryAdoptPendingSceneVehicles();
	void HandleForwardPressed();
	void HandleForwardReleased();
	void HandleReversePressed();
	void HandleReverseReleased();
	void HandleLeftPressed();
	void HandleLeftReleased();
	void HandleRightPressed();
	void HandleRightReleased();
	void HandleHandbrakePressed();
	void HandleHandbrakeReleased();
	void HandleCyclePressed();
	void HandleResetPressed();
	void HandleDoorFlPressed();
	void HandleDoorFrPressed();
	void HandleDoorRlPressed();
	void HandleDoorRrPressed();
	void HandleHoodPressed();
	void HandleTrunkPressed();
	void HandleCameraOrbitLeftPressed();
	void HandleCameraOrbitLeftReleased();
	void HandleCameraOrbitRightPressed();
	void HandleCameraOrbitRightReleased();
	void HandleCameraZoomInPressed();
	void HandleCameraZoomInReleased();
	void HandleCameraZoomOutPressed();
	void HandleCameraZoomOutReleased();
	void HandleCameraHeightUpPressed();
	void HandleCameraHeightUpReleased();
	void HandleCameraHeightDownPressed();
	void HandleCameraHeightDownReleased();
	void HandleCameraResetPressed();

	UPROPERTY(Transient)
	TObjectPtr<AVehicleActor> ControlledVehicle;

	UPROPERTY(Transient)
	TObjectPtr<ACameraActor> ChaseCamera;

	UPROPERTY(Transient)
	TObjectPtr<APointLight> ChaseLight;

	UPROPERTY(Transient)
	TObjectPtr<UVehicleInteractiveHUD> InteractiveHUD;

	TArray<FName> ActiveVehicleIds;
	FName ActiveSceneId = TEXT("S03");
	FString StatusMessage;
	TMap<TWeakObjectPtr<AVehicleActor>, FTransform> VehicleRestTransforms;
	bool bInteractiveStarted = false;
	bool bReverseRequested = false;
	bool bForwardDown = false;
	bool bReverseDown = false;
	bool bLeftDown = false;
	bool bRightDown = false;
	bool bHandbrakeDown = false;
	bool bCameraOrbitLeftDown = false;
	bool bCameraOrbitRightDown = false;
	bool bCameraZoomInDown = false;
	bool bCameraZoomOutDown = false;
	bool bCameraHeightUpDown = false;
	bool bCameraHeightDownDown = false;
	float CameraOrbitYawDegrees = 0.0f;
	float CameraOrbitDistance = 820.0f;
	float CameraOrbitHeight = 300.0f;
	float WheelCheckElapsedSeconds = 0.0f;
	int32 PendingSceneAdoptAttempts = 0;
	FTimerHandle PendingSceneAdoptTimer;
};
