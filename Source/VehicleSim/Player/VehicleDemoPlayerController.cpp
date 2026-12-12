#include "Player/VehicleDemoPlayerController.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Data/SceneProfileDataAsset.h"
#include "Data/VehicleProfileDataAsset.h"
#include "Data/VehicleSceneRegistryDataAsset.h"
#include "Core/Interfaces/VehicleControlInterface.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "Engine/PointLight.h"
#include "InputCoreTypes.h"
#include "Components/InputComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "TimerManager.h"
#include "UI/VehicleInteractiveHUD.h"
#include "Vehicles/VehicleActor.h"
#include "Vehicles/VehicleChaosPhysicsComponent.h"
#include "Vehicles/VehiclePartController.h"

namespace
{
	constexpr int32 MaxDemoVehicles = 2;
}

AVehicleDemoPlayerController::AVehicleDemoPlayerController()
{
	bShowMouseCursor = true;
	PrimaryActorTick.bCanEverTick = true;
}

void AVehicleDemoPlayerController::BeginPlay()
{
	Super::BeginPlay();

	FInputModeGameAndUI InputMode;
	InputMode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	InputMode.SetHideCursorDuringCapture(false);
	SetInputMode(InputMode);
	bShowMouseCursor = true;

	if (!IsAutomationMode())
	{
		GetWorldTimerManager().SetTimerForNextTick(
			this,
			&AVehicleDemoPlayerController::StartInteractiveDemo);
	}
}

void AVehicleDemoPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	if (!InputComponent)
	{
		return;
	}
	InputComponent->BindKey(
		EKeys::W, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleForwardPressed);
	InputComponent->BindKey(
		EKeys::W, IE_Released, this,
		&AVehicleDemoPlayerController::HandleForwardReleased);
	InputComponent->BindKey(
		EKeys::S, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleReversePressed);
	InputComponent->BindKey(
		EKeys::S, IE_Released, this,
		&AVehicleDemoPlayerController::HandleReverseReleased);
	InputComponent->BindKey(
		EKeys::A, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleLeftPressed);
	InputComponent->BindKey(
		EKeys::A, IE_Released, this,
		&AVehicleDemoPlayerController::HandleLeftReleased);
	InputComponent->BindKey(
		EKeys::D, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleRightPressed);
	InputComponent->BindKey(
		EKeys::D, IE_Released, this,
		&AVehicleDemoPlayerController::HandleRightReleased);
	InputComponent->BindKey(
		EKeys::SpaceBar, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleHandbrakePressed);
	InputComponent->BindKey(
		EKeys::SpaceBar, IE_Released, this,
		&AVehicleDemoPlayerController::HandleHandbrakeReleased);
	InputComponent->BindKey(
		EKeys::Tab, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleCyclePressed);
	InputComponent->BindKey(
		EKeys::R, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleResetPressed);
	InputComponent->BindKey(
		EKeys::G, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleDoorFlPressed);
	InputComponent->BindKey(
		EKeys::H, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleDoorFrPressed);
	InputComponent->BindKey(
		EKeys::J, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleDoorRlPressed);
	InputComponent->BindKey(
		EKeys::K, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleDoorRrPressed);
	InputComponent->BindKey(
		EKeys::E, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleHoodPressed);
	InputComponent->BindKey(
		EKeys::F, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleTrunkPressed);
	InputComponent->BindKey(
		EKeys::Q, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleCameraOrbitLeftPressed);
	InputComponent->BindKey(
		EKeys::Q, IE_Released, this,
		&AVehicleDemoPlayerController::HandleCameraOrbitLeftReleased);
	InputComponent->BindKey(
		EKeys::C, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleCameraOrbitRightPressed);
	InputComponent->BindKey(
		EKeys::C, IE_Released, this,
		&AVehicleDemoPlayerController::HandleCameraOrbitRightReleased);
	InputComponent->BindKey(
		EKeys::Z, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleCameraZoomInPressed);
	InputComponent->BindKey(
		EKeys::Z, IE_Released, this,
		&AVehicleDemoPlayerController::HandleCameraZoomInReleased);
	InputComponent->BindKey(
		EKeys::X, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleCameraZoomOutPressed);
	InputComponent->BindKey(
		EKeys::X, IE_Released, this,
		&AVehicleDemoPlayerController::HandleCameraZoomOutReleased);
	InputComponent->BindKey(
		EKeys::PageUp, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleCameraHeightUpPressed);
	InputComponent->BindKey(
		EKeys::PageUp, IE_Released, this,
		&AVehicleDemoPlayerController::HandleCameraHeightUpReleased);
	InputComponent->BindKey(
		EKeys::PageDown, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleCameraHeightDownPressed);
	InputComponent->BindKey(
		EKeys::PageDown, IE_Released, this,
		&AVehicleDemoPlayerController::HandleCameraHeightDownReleased);
	InputComponent->BindKey(
		EKeys::V, IE_Pressed, this,
		&AVehicleDemoPlayerController::HandleCameraResetPressed);
}

bool AVehicleDemoPlayerController::IsAutomationMode() const
{
	const TCHAR* CommandLine = FCommandLine::Get();
	return FParse::Param(CommandLine, TEXT("RunS03CollisionAcceptance"))
		|| FParse::Param(CommandLine, TEXT("VisualizeS03CollisionAcceptance"))
		|| FParse::Param(CommandLine, TEXT("RunS03Stage5Acceptance"))
		|| FParse::Param(CommandLine, TEXT("RunCPhysicsAcceptance"))
		|| FParse::Param(CommandLine, TEXT("RunCHeadOnAcceptance"))
		|| FParse::Param(CommandLine, TEXT("RunCEnvironmentAcceptance"))
		|| FParse::Param(CommandLine, TEXT("RunCParameterAcceptance"))
		|| FParse::Param(CommandLine, TEXT("RunCParameterUIAcceptance"))
		|| FParse::Param(CommandLine, TEXT("RunCVehiclePerformanceAcceptance"))
		|| FParse::Param(CommandLine, TEXT("RunCSceneObstacleAcceptance"))
		|| FParse::Param(CommandLine, TEXT("RunCSceneSwitchAcceptance"))
		|| FParse::Param(CommandLine, TEXT("ShowCPhysicsUI"));
}

UVehicleSceneManagerSubsystem*
AVehicleDemoPlayerController::GetSceneManager() const
{
	UGameInstance* GameInstance = GetGameInstance();
	return GameInstance
		? GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>()
		: nullptr;
}

void AVehicleDemoPlayerController::StartInteractiveDemo()
{
	if (bInteractiveStarted)
	{
		return;
	}
	bInteractiveStarted = true;

	CreateInteractiveHUD();

	if (GetWorld()->GetMapName().Contains(TEXT("L_V05_SportsCarPreview")))
	{
		for (TActorIterator<AVehicleActor> It(GetWorld()); It; ++It)
		{
			AVehicleActor* PreviewVehicle = *It;
			if (!IsValid(PreviewVehicle))
			{
				continue;
			}

			ActiveVehicleIds.Reset();
			VehicleRestTransforms.Reset();
			if (PreviewVehicle->VehicleProfile)
			{
				ActiveVehicleIds.Add(PreviewVehicle->VehicleProfile->AssetId);
			}
			VehicleRestTransforms.Add(
				PreviewVehicle,
				PreviewVehicle->GetActorTransform());
			SetControlledVehicle(PreviewVehicle);
			ShowStatus(TEXT("Loaded V05 preview vehicle."));
			return;
		}
	}

	UVehicleSceneManagerSubsystem* Manager = GetSceneManager();
	if (!Manager)
	{
		ShowStatus(TEXT("Scene manager is unavailable."));
		return;
	}

	FString UrlSceneId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("scene_id="),
		UrlSceneId);
	if (!UrlSceneId.IsEmpty())
	{
		ActiveSceneId = FName(*UrlSceneId.ToUpper());
		PendingSceneAdoptAttempts = 0;
		GetWorldTimerManager().SetTimer(
			PendingSceneAdoptTimer,
			this,
			&AVehicleDemoPlayerController::TryAdoptPendingSceneVehicles,
			0.1f,
			true);
		return;
	}

	FString ConfiguredSceneId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CSceneId="),
		ConfiguredSceneId);
	if (!ConfiguredSceneId.IsEmpty())
	{
		ActiveSceneId = FName(*ConfiguredSceneId.ToUpper());
	}

	FString ConfiguredVehicleId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CVehicleId="),
		ConfiguredVehicleId);
	const FName InitialVehicleId = ConfiguredVehicleId.IsEmpty()
		? FName(TEXT("V08"))
		: FName(*ConfiguredVehicleId.ToUpper());
	const TArray<FName> InitialVehicles = { InitialVehicleId };
	if (!SetVehicleRoster(InitialVehicles))
	{
		ShowStatus(FString::Printf(
			TEXT("Unable to spawn the initial %s vehicle."),
			*InitialVehicleId.ToString()));
	}
}

bool AVehicleDemoPlayerController::IsSceneAvailable(FName SceneId) const
{
	UVehicleSceneManagerSubsystem* Manager = GetSceneManager();
	UVehicleSceneRegistryDataAsset* Registry =
		Manager ? Manager->GetRegistry() : nullptr;
	if (!Registry)
	{
		return false;
	}
	for (const TSoftObjectPtr<USceneProfileDataAsset>& SoftScene
		: Registry->SceneProfiles)
	{
		const USceneProfileDataAsset* Scene = SoftScene.LoadSynchronous();
		if (Scene && Scene->SceneId == SceneId)
		{
			return true;
		}
	}
	return false;
}

void AVehicleDemoPlayerController::SwitchScene(FName SceneId)
{
	UVehicleSceneManagerSubsystem* Manager = GetSceneManager();
	if (!Manager)
	{
		ShowStatus(TEXT("Scene manager is unavailable."));
		return;
	}
	if (!IsSceneAvailable(SceneId))
	{
		ShowStatus(FString::Printf(
			TEXT("Scene profile is not registered: %s"),
			*SceneId.ToString()));
		return;
	}
	FString Message;
	const EVehicleSceneOperationResult Result = Manager->LoadScene(
		SceneId,
		ActiveVehicleIds,
		Message);
	ShowStatus(Message);
	if (Result == EVehicleSceneOperationResult::Success)
	{
		ActiveSceneId = SceneId;
	}
}

void AVehicleDemoPlayerController::TryAdoptPendingSceneVehicles()
{
	UVehicleSceneManagerSubsystem* Manager = GetSceneManager();
	if (Manager && Manager->GetCurrentSceneId() == ActiveSceneId)
	{
		const TArray<AVehicleActor*> Vehicles =
			Manager->GetSpawnedVehicles();
		if (!Vehicles.IsEmpty())
		{
			GetWorldTimerManager().ClearTimer(PendingSceneAdoptTimer);
			ActiveVehicleIds.Reset();
			VehicleRestTransforms.Reset();
			for (AVehicleActor* Vehicle : Vehicles)
			{
				if (!IsValid(Vehicle))
				{
					continue;
				}
				if (Vehicle->VehicleProfile)
				{
					ActiveVehicleIds.Add(Vehicle->VehicleProfile->AssetId);
				}
				VehicleRestTransforms.Add(
					Vehicle,
					Vehicle->GetActorTransform());
			}
			SetControlledVehicle(Vehicles[0]);
			ShowStatus(FString::Printf(
				TEXT("Loaded scene %s with %d vehicle(s)."),
				*ActiveSceneId.ToString(),
				Vehicles.Num()));
			return;
		}
	}
	if (++PendingSceneAdoptAttempts >= 40)
	{
		GetWorldTimerManager().ClearTimer(PendingSceneAdoptTimer);
		ShowStatus(FString::Printf(
			TEXT("Timed out adopting scene %s vehicles."),
			*ActiveSceneId.ToString()));
	}
}

void AVehicleDemoPlayerController::CreateInteractiveHUD()
{
	if (InteractiveHUD)
	{
		return;
	}
	InteractiveHUD = CreateWidget<UVehicleInteractiveHUD>(
		this,
		UVehicleInteractiveHUD::StaticClass());
	if (!InteractiveHUD)
	{
		return;
	}
	InteractiveHUD->SetDemoController(this);
	InteractiveHUD->AddToViewport(10);

	FInputModeGameAndUI InputMode;
	InputMode.SetWidgetToFocus(InteractiveHUD->TakeWidget());
	InputMode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	InputMode.SetHideCursorDuringCapture(false);
	SetInputMode(InputMode);
	bShowMouseCursor = true;
}

bool AVehicleDemoPlayerController::SetVehicleRoster(
	const TArray<FName>& VehicleIds)
{
	if (VehicleIds.IsEmpty() || VehicleIds.Num() > MaxDemoVehicles)
	{
		return false;
	}

	UVehicleSceneManagerSubsystem* Manager = GetSceneManager();
	if (!Manager)
	{
		return false;
	}

	FString Message;
	const EVehicleSceneOperationResult Result =
		Manager->ActivateSceneInCurrentWorld(
			ActiveSceneId,
			VehicleIds,
			Message);
	if (Result != EVehicleSceneOperationResult::Success)
	{
		ShowStatus(Message);
		return false;
	}

	ActiveVehicleIds = VehicleIds;
	VehicleRestTransforms.Reset();
	GetWorldTimerManager().SetTimerForNextTick(
		this,
		&AVehicleDemoPlayerController::ArrangeVehicles);

	const TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
	SetControlledVehicle(Vehicles.IsEmpty() ? nullptr : Vehicles[0]);
	ShowStatus(Message);
	return true;
}

void AVehicleDemoPlayerController::ArrangeVehicles()
{
	UVehicleSceneManagerSubsystem* Manager = GetSceneManager();
	if (!Manager)
	{
		return;
	}

	const TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
	for (int32 Index = 0; Index < Vehicles.Num(); ++Index)
	{
		AVehicleActor* Vehicle = Vehicles[Index];
		if (!IsValid(Vehicle))
		{
			continue;
		}
		// Keep the two validated S03 spawn transforms. Rebuilding a grid here
		// placed the initial car inside an entrance column.
		VehicleRestTransforms.Add(Vehicle, Vehicle->GetActorTransform());
	}
}

void AVehicleDemoPlayerController::SetControlledVehicle(
	AVehicleActor* Vehicle)
{
	if (ControlledVehicle && ControlledVehicle != Vehicle)
	{
		IVehicleControlInterface::Execute_SetDriveInput(
			ControlledVehicle,
			0.0f,
			0.0f,
			0.0f,
			false);
	}
	ControlledVehicle = Vehicle;
	bReverseRequested = false;
	if (ControlledVehicle)
	{
		UpdateChaseCamera();
	}
}

bool AVehicleDemoPlayerController::UseSingleVehicle(FName VehicleId)
{
	return SetVehicleRoster({ VehicleId });
}

bool AVehicleDemoPlayerController::AddVehicle(FName VehicleId)
{
	if (ActiveVehicleIds.Num() >= MaxDemoVehicles)
	{
		ShowStatus(TEXT("Interactive demo currently supports two vehicles."));
		return false;
	}
	TArray<FName> Updated = ActiveVehicleIds;
	Updated.Add(VehicleId);
	if (!SetVehicleRoster(Updated))
	{
		return false;
	}
	if (UVehicleSceneManagerSubsystem* Manager = GetSceneManager())
	{
		const TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
		if (!Vehicles.IsEmpty())
		{
			SetControlledVehicle(Vehicles.Last());
		}
	}
	return true;
}

bool AVehicleDemoPlayerController::RemoveLastVehicle()
{
	if (ActiveVehicleIds.Num() <= 1)
	{
		ShowStatus(TEXT("At least one vehicle must remain."));
		return false;
	}
	TArray<FName> Updated = ActiveVehicleIds;
	Updated.Pop();
	return SetVehicleRoster(Updated);
}

void AVehicleDemoPlayerController::RespawnCurrentScene()
{
	SetVehicleRoster(ActiveVehicleIds);
}

void AVehicleDemoPlayerController::CycleControlledVehicle()
{
	UVehicleSceneManagerSubsystem* Manager = GetSceneManager();
	if (!Manager)
	{
		return;
	}
	const TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
	if (Vehicles.IsEmpty())
	{
		return;
	}
	int32 CurrentIndex = Vehicles.IndexOfByKey(ControlledVehicle);
	const int32 NextIndex = (CurrentIndex + 1) % Vehicles.Num();
	SetControlledVehicle(Vehicles[NextIndex]);
}

void AVehicleDemoPlayerController::ResetControlledVehicle()
{
	if (!ControlledVehicle)
	{
		return;
	}
	const FTransform* RestTransform =
		VehicleRestTransforms.Find(ControlledVehicle);
	IVehicleControlInterface::Execute_ResetVehicle(
		ControlledVehicle,
		RestTransform ? *RestTransform : ControlledVehicle->GetActorTransform());
	bReverseRequested = false;
}

void AVehicleDemoPlayerController::TogglePart(EVehiclePartId PartId)
{
	if (!ControlledVehicle || !ControlledVehicle->VehiclePartController)
	{
		return;
	}
	UVehiclePartController* Parts =
		ControlledVehicle->VehiclePartController;
	const bool bOpen = Parts->GetPartTargetValue(PartId) > 0.5f;
	IVehicleControlInterface::Execute_SetPartTarget(
		ControlledVehicle,
		PartId,
		bOpen ? 0.0f : 1.0f,
		false);
}

void AVehicleDemoPlayerController::EnsureDriveGear(int32 Gear)
{
	if (!ControlledVehicle || !ControlledVehicle->ChaosVehicleMovement)
	{
		return;
	}
	UVehicleChaosPhysicsComponent* Chaos =
		ControlledVehicle->ChaosVehicleMovement;
	if (Chaos->GetTargetGear() == Gear && Chaos->GetCurrentGear() == Gear)
	{
		return;
	}
	Chaos->SetTargetGear(0, true);
	Chaos->SetTargetGear(Gear, true);
}

void AVehicleDemoPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	if (!ControlledVehicle)
	{
		if (UVehicleSceneManagerSubsystem* Manager = GetSceneManager())
		{
			const TArray<AVehicleActor*> Vehicles =
				Manager->GetSpawnedVehicles();
			if (!Vehicles.IsEmpty())
			{
				SetControlledVehicle(Vehicles[0]);
			}
		}
		return;
	}

	if (FParse::Param(FCommandLine::Get(), TEXT("CVehicleWheelCheck")))
	{
		WheelCheckElapsedSeconds += DeltaTime;
		float Throttle = 0.0f;
		float Brake = 0.0f;
		float Steering = 0.0f;
		if (WheelCheckElapsedSeconds < 4.0f)
		{
			Throttle = 0.45f;
			Steering = FMath::Sin(WheelCheckElapsedSeconds * 1.5f) * 0.6f;
		}
		else if (WheelCheckElapsedSeconds < 6.0f)
		{
			Brake = 1.0f;
		}
		IVehicleControlInterface::Execute_SetDriveInput(
			ControlledVehicle,
			Throttle,
			Brake,
			Steering,
			false);
		UpdateChaseCamera();
		return;
	}

	const float SignedForwardSpeed =
		FVector::DotProduct(
			ControlledVehicle->GetVelocity(),
			ControlledVehicle->GetActorForwardVector())
		* 0.036f;
	float Throttle = 0.0f;
	float Brake = 0.0f;
	if (bForwardDown)
	{
		bReverseRequested = false;
		EnsureDriveGear(1);
		Throttle = 1.0f;
	}
	else if (bReverseDown)
	{
		if (bReverseRequested || SignedForwardSpeed <= 0.5f)
		{
			bReverseRequested = true;
			EnsureDriveGear(-1);
			Throttle = -0.72f;
		}
		else
		{
			Brake = 1.0f;
		}
	}
	const bool bHandbrake = bHandbrakeDown;
	if (bHandbrake)
	{
		Throttle = 0.0f;
		Brake = 1.0f;
	}
	float Steering = 0.0f;
	if (bLeftDown)
	{
		Steering -= 1.0f;
	}
	if (bRightDown)
	{
		Steering += 1.0f;
	}
	if (bCameraOrbitLeftDown)
	{
		CameraOrbitYawDegrees -= 60.0f * DeltaTime;
	}
	if (bCameraOrbitRightDown)
	{
		CameraOrbitYawDegrees += 60.0f * DeltaTime;
	}
	CameraOrbitYawDegrees = FMath::UnwindDegrees(CameraOrbitYawDegrees);
	if (bCameraZoomInDown)
	{
		CameraOrbitDistance -= 450.0f * DeltaTime;
	}
	if (bCameraZoomOutDown)
	{
		CameraOrbitDistance += 450.0f * DeltaTime;
	}
	if (bCameraHeightUpDown)
	{
		CameraOrbitHeight += 200.0f * DeltaTime;
	}
	if (bCameraHeightDownDown)
	{
		CameraOrbitHeight -= 200.0f * DeltaTime;
	}
	CameraOrbitDistance = FMath::Clamp(CameraOrbitDistance, 400.0f, 1800.0f);
	CameraOrbitHeight = FMath::Clamp(CameraOrbitHeight, 80.0f, 900.0f);
	IVehicleControlInterface::Execute_SetDriveInput(
		ControlledVehicle,
		Throttle,
		Brake,
		Steering,
		bHandbrake);
	UpdateChaseCamera();
}

void AVehicleDemoPlayerController::HandleForwardPressed()
{
	bForwardDown = true;
}
void AVehicleDemoPlayerController::HandleForwardReleased()
{
	bForwardDown = false;
}
void AVehicleDemoPlayerController::HandleReversePressed()
{
	bReverseDown = true;
}
void AVehicleDemoPlayerController::HandleReverseReleased()
{
	bReverseDown = false;
}
void AVehicleDemoPlayerController::HandleLeftPressed()
{
	bLeftDown = true;
}
void AVehicleDemoPlayerController::HandleLeftReleased()
{
	bLeftDown = false;
}
void AVehicleDemoPlayerController::HandleRightPressed()
{
	bRightDown = true;
}
void AVehicleDemoPlayerController::HandleRightReleased()
{
	bRightDown = false;
}
void AVehicleDemoPlayerController::HandleHandbrakePressed()
{
	bHandbrakeDown = true;
}
void AVehicleDemoPlayerController::HandleHandbrakeReleased()
{
	bHandbrakeDown = false;
}
void AVehicleDemoPlayerController::HandleCyclePressed()
{
	CycleControlledVehicle();
}
void AVehicleDemoPlayerController::HandleResetPressed()
{
	ResetControlledVehicle();
}
void AVehicleDemoPlayerController::HandleDoorFlPressed()
{
	TogglePart(EVehiclePartId::DoorFl);
}
void AVehicleDemoPlayerController::HandleDoorFrPressed()
{
	TogglePart(EVehiclePartId::DoorFr);
}
void AVehicleDemoPlayerController::HandleDoorRlPressed()
{
	TogglePart(EVehiclePartId::DoorRl);
}
void AVehicleDemoPlayerController::HandleDoorRrPressed()
{
	TogglePart(EVehiclePartId::DoorRr);
}
void AVehicleDemoPlayerController::HandleHoodPressed()
{
	TogglePart(EVehiclePartId::Hood);
}
void AVehicleDemoPlayerController::HandleTrunkPressed()
{
	TogglePart(EVehiclePartId::Trunk);
}
void AVehicleDemoPlayerController::HandleCameraOrbitLeftPressed()
{
	CameraOrbitYawDegrees = FMath::UnwindDegrees(CameraOrbitYawDegrees - 10.0f);
	UpdateChaseCamera();
}
void AVehicleDemoPlayerController::HandleCameraOrbitLeftReleased()
{
}
void AVehicleDemoPlayerController::HandleCameraOrbitRightPressed()
{
	CameraOrbitYawDegrees = FMath::UnwindDegrees(CameraOrbitYawDegrees + 10.0f);
	UpdateChaseCamera();
}
void AVehicleDemoPlayerController::HandleCameraOrbitRightReleased()
{
}
void AVehicleDemoPlayerController::HandleCameraZoomInPressed()
{
	CameraOrbitDistance = FMath::Clamp(CameraOrbitDistance - 80.0f, 400.0f, 1800.0f);
	UpdateChaseCamera();
}
void AVehicleDemoPlayerController::HandleCameraZoomInReleased()
{
}
void AVehicleDemoPlayerController::HandleCameraZoomOutPressed()
{
	CameraOrbitDistance = FMath::Clamp(CameraOrbitDistance + 80.0f, 400.0f, 1800.0f);
	UpdateChaseCamera();
}
void AVehicleDemoPlayerController::HandleCameraZoomOutReleased()
{
}
void AVehicleDemoPlayerController::HandleCameraHeightUpPressed()
{
	CameraOrbitHeight = FMath::Clamp(CameraOrbitHeight + 40.0f, 80.0f, 900.0f);
	UpdateChaseCamera();
}
void AVehicleDemoPlayerController::HandleCameraHeightUpReleased()
{
}
void AVehicleDemoPlayerController::HandleCameraHeightDownPressed()
{
	CameraOrbitHeight = FMath::Clamp(CameraOrbitHeight - 40.0f, 80.0f, 900.0f);
	UpdateChaseCamera();
}
void AVehicleDemoPlayerController::HandleCameraHeightDownReleased()
{
}
void AVehicleDemoPlayerController::HandleCameraResetPressed()
{
	CameraOrbitYawDegrees = 0.0f;
	CameraOrbitDistance = 820.0f;
	CameraOrbitHeight = 300.0f;
	UpdateChaseCamera();
}

void AVehicleDemoPlayerController::UpdateChaseCamera()
{
	if (!ControlledVehicle || !GetWorld())
	{
		return;
	}
	if (!ChaseCamera)
	{
		FActorSpawnParameters SpawnParameters;
		SpawnParameters.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ChaseCamera = GetWorld()->SpawnActor<ACameraActor>(
			ACameraActor::StaticClass(),
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			SpawnParameters);
		if (ChaseCamera)
		{
			ChaseCamera->GetCameraComponent()->SetFieldOfView(64.0f);
			FPostProcessSettings& PostProcess =
				ChaseCamera->GetCameraComponent()->PostProcessSettings;
			PostProcess.bOverride_AutoExposureBias = true;
			PostProcess.AutoExposureBias = 3.0f;
			PostProcess.bOverride_MotionBlurAmount = true;
			PostProcess.MotionBlurAmount = 0.0f;
			PostProcess.bOverride_BloomIntensity = true;
			PostProcess.BloomIntensity = 0.1f;
			SetViewTargetWithBlend(ChaseCamera, 0.25f);
		}
	}
	if (!ChaseLight)
	{
		FActorSpawnParameters SpawnParameters;
		SpawnParameters.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ChaseLight = GetWorld()->SpawnActor<APointLight>(
			APointLight::StaticClass(),
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			SpawnParameters);
		if (ChaseLight)
		{
			if (UPointLightComponent* LightComponent =
				Cast<UPointLightComponent>(ChaseLight->GetLightComponent()))
			{
				LightComponent->SetMobility(EComponentMobility::Movable);
				LightComponent->SetIntensity(8000.0f);
				LightComponent->SetAttenuationRadius(2500.0f);
				LightComponent->SetLightColor(FLinearColor::White);
			}
		}
	}
	if (!ChaseCamera)
	{
		return;
	}

	const FVector VehicleLocation = ControlledVehicle->GetActorLocation();
	const FVector Forward = ControlledVehicle->GetActorForwardVector();
	const FVector OrbitForward =
		Forward.RotateAngleAxis(CameraOrbitYawDegrees, FVector::UpVector);
	const FVector CameraLocation =
		VehicleLocation
		+ OrbitForward * CameraOrbitDistance
		+ FVector(0.0f, 0.0f, CameraOrbitHeight);
	const FVector CameraTarget =
		VehicleLocation + FVector(0.0f, 0.0f, 75.0f);
	ChaseCamera->SetActorLocation(CameraLocation);
	ChaseCamera->SetActorRotation(
		(CameraTarget - CameraLocation).Rotation());
	if (ChaseLight)
	{
		ChaseLight->SetActorLocation(
			VehicleLocation + FVector(0.0f, 0.0f, 260.0f));
	}
}

void AVehicleDemoPlayerController::ShowStatus(const FString& Message)
{
	StatusMessage = Message;
	UE_LOG(LogTemp, Display, TEXT("Interactive Demo: %s"), *Message);
}
