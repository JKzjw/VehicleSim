// Copyright Epic Games, Inc. All Rights Reserved.

#include "VehicleSimGameModeBase.h"

#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Blueprint/UserWidget.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Data/VehicleSceneRegistryDataAsset.h"
#include "Engine/GameInstance.h"
#include "GameFramework/PlayerController.h"
#include "Player/VehicleDemoPlayerController.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "TimerManager.h"
#include "UI/VehiclePhysicsPanelWidget.h"
#include "Vehicles/VehicleActor.h"
#include "Verification/VehicleS03Stage5AcceptanceRunner.h"
#include "Verification/VehicleV04HeadOnRunner.h"
#include "Verification/VehicleV04EnvironmentRunner.h"
#include "Verification/VehicleV04ParameterResponseRunner.h"
#include "Verification/VehicleV04PhysicsBridgeRunner.h"
#include "Verification/VehicleRuntimePerformanceRunner.h"
#include "Verification/VehicleSceneObstacleRunner.h"
#include "Verification/VehicleSceneSwitchRunner.h"
#include "Verification/VehicleSimS03CollisionRunner.h"

AVehicleSimGameModeBase::AVehicleSimGameModeBase()
{
	PlayerControllerClass = AVehicleDemoPlayerController::StaticClass();
	DefaultPawnClass = nullptr;
}

void AVehicleSimGameModeBase::BeginPlay()
{
	Super::BeginPlay();

	if (IConsoleVariable* ConstraintSuspension = IConsoleManager::Get()
		.FindConsoleVariable(TEXT("p.Vehicle.DisableConstraintSuspension")))
	{
		ConstraintSuspension->Set(1, ECVF_SetByGameSetting);
	}

	const TCHAR* CommandLine = FCommandLine::Get();
	if (FParse::Param(CommandLine, TEXT("RunS03CollisionAcceptance"))
		|| FParse::Param(CommandLine, TEXT("VisualizeS03CollisionAcceptance")))
	{
		GetWorld()->SpawnActor<AVehicleSimS03CollisionRunner>();
	}
	if (FParse::Param(CommandLine, TEXT("RunS03Stage5Acceptance")))
	{
		GetWorld()->SpawnActor<AVehicleS03Stage5AcceptanceRunner>();
	}
	if (FParse::Param(CommandLine, TEXT("RunCPhysicsAcceptance")))
	{
		GetWorld()->SpawnActor<AVehicleV04PhysicsBridgeRunner>();
	}
	if (FParse::Param(CommandLine, TEXT("RunCHeadOnAcceptance")))
	{
		GetWorld()->SpawnActor<AVehicleV04HeadOnRunner>();
	}
	if (FParse::Param(CommandLine, TEXT("RunCEnvironmentAcceptance")))
	{
		GetWorld()->SpawnActor<AVehicleV04EnvironmentRunner>();
	}
	if (FParse::Param(CommandLine, TEXT("RunCParameterAcceptance")))
	{
		GetWorld()->SpawnActor<AVehicleV04ParameterResponseRunner>();
	}
	if (FParse::Param(CommandLine, TEXT("RunCVehiclePerformanceAcceptance")))
	{
		GetWorld()->SpawnActor<AVehicleRuntimePerformanceRunner>();
	}
	if (FParse::Param(CommandLine, TEXT("RunCSceneObstacleAcceptance")))
	{
		GetWorld()->SpawnActor<AVehicleSceneObstacleRunner>();
	}
	if (FParse::Param(CommandLine, TEXT("RunCSceneSwitchAcceptance")))
	{
		GetWorld()->SpawnActor<AVehicleSceneSwitchRunner>();
	}
	if (FParse::Param(CommandLine, TEXT("ShowCPhysicsUI"))
		|| FParse::Param(CommandLine, TEXT("RunCParameterUIAcceptance")))
	{
		if (UGameInstance* GameInstance = GetGameInstance())
		{
			if (UVehicleSceneManagerSubsystem* Manager =
				GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>())
			{
				FString RegistryPath;
				if (FParse::Value(
					CommandLine,
					TEXT("CRegistryPath="),
					RegistryPath)
					&& !RegistryPath.IsEmpty())
				{
					if (UVehicleSceneRegistryDataAsset* AuditRegistry =
						Cast<UVehicleSceneRegistryDataAsset>(
							StaticLoadObject(
								UVehicleSceneRegistryDataAsset::StaticClass(),
								nullptr,
								*RegistryPath)))
					{
						Manager->SetRegistry(AuditRegistry);
					}
				}
				FString ConfiguredSceneId;
				FParse::Value(
					CommandLine,
					TEXT("CSceneId="),
					ConfiguredSceneId);
				const FName SceneId = ConfiguredSceneId.IsEmpty()
					? FName(TEXT("S03"))
					: FName(*ConfiguredSceneId.ToUpper());
				FString ConfiguredVehicleId;
				FParse::Value(
					CommandLine,
					TEXT("CVehicleId="),
					ConfiguredVehicleId);
				const FName VehicleId = ConfiguredVehicleId.IsEmpty()
					? FName(TEXT("V04"))
					: FName(*ConfiguredVehicleId.ToUpper());
				FString Message;
				const TArray<FName> VehicleIds = { VehicleId };
				Manager->ActivateSceneInCurrentWorld(SceneId, VehicleIds, Message);
			}
		}
		GetWorld()->GetTimerManager().SetTimer(
			PhysicsPanelTimer,
			this,
			&AVehicleSimGameModeBase::ShowPhysicsPanel,
			0.2f,
			false);
	}
}

void AVehicleSimGameModeBase::ShowPhysicsPanel()
{
	APlayerController* PlayerController = GetWorld()
		? GetWorld()->GetFirstPlayerController()
		: nullptr;
	if (!PlayerController)
	{
		GetWorld()->GetTimerManager().SetTimer(
			PhysicsPanelTimer,
			this,
			&AVehicleSimGameModeBase::ShowPhysicsPanel,
			0.2f,
			false);
		return;
	}

	FActorSpawnParameters CameraSpawnParameters;
	CameraSpawnParameters.SpawnCollisionHandlingOverride =
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	FVector CameraTarget(620.0f, 0.0f, 80.0f);
	float CameraDistance = 1500.0f;
	if (UGameInstance* GameInstance = GetGameInstance())
	{
		if (UVehicleSceneManagerSubsystem* Manager =
			GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>())
		{
			const TArray<AVehicleActor*> Vehicles =
				Manager->GetSpawnedVehicles();
			if (Vehicles.Num() > 0 && IsValid(Vehicles[0]))
			{
				CameraTarget =
					Vehicles[0]->GetActorLocation()
					+ FVector(0.0f, 0.0f, 80.0f);
				const FBox Bounds =
					Vehicles[0]->GetComponentsBoundingBox(true);
				if (Bounds.IsValid)
				{
					CameraDistance = FMath::Max(
						static_cast<float>(
							Bounds.GetExtent().Size()) * 2.5f,
						1000.0f);
				}
			}
		}
	}
	const FVector CameraDirection =
		FVector(0.8f, 0.8f, 0.35f).GetSafeNormal();
	const FVector CameraLocation =
		CameraTarget + CameraDirection * CameraDistance;
	if (ACameraActor* Camera = GetWorld()->SpawnActor<ACameraActor>(
		ACameraActor::StaticClass(),
		CameraLocation,
		(CameraTarget - CameraLocation).Rotation(),
		CameraSpawnParameters))
	{
#if WITH_EDITOR
		Camera->SetActorLabel(TEXT("C_PhysicsUI_Camera"));
#endif
		UCameraComponent* CameraComponent = Camera->GetCameraComponent();
		CameraComponent->SetFieldOfView(58.0f);
		FPostProcessSettings& PostProcess = CameraComponent->PostProcessSettings;
		PostProcess.bOverride_AutoExposureBias = true;
		PostProcess.AutoExposureBias = -3.0f;
		PostProcess.bOverride_MotionBlurAmount = true;
		PostProcess.MotionBlurAmount = 0.0f;
		PostProcess.bOverride_BloomIntensity = true;
		PostProcess.BloomIntensity = 0.25f;
		PlayerController->SetViewTargetWithBlend(Camera, 0.0f);
	}

	PhysicsPanel = CreateWidget<UVehiclePhysicsPanelWidget>(
		PlayerController,
		UVehiclePhysicsPanelWidget::StaticClass());
	if (PhysicsPanel)
	{
		PhysicsPanel->AddToViewport(20);
		FInputModeGameAndUI InputMode;
		InputMode.SetWidgetToFocus(PhysicsPanel->TakeWidget());
		InputMode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		InputMode.SetHideCursorDuringCapture(false);
		PlayerController->SetInputMode(InputMode);
		PlayerController->bShowMouseCursor = true;
	}
}
