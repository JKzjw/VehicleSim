// Copyright Epic Games, Inc. All Rights Reserved.

#include "VehicleSimGameModeBase.h"

#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Blueprint/UserWidget.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/GameInstance.h"
#include "GameFramework/PlayerController.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "TimerManager.h"
#include "UI/VehiclePhysicsPanelWidget.h"
#include "Verification/VehicleS03Stage5AcceptanceRunner.h"
#include "Verification/VehicleV04HeadOnRunner.h"
#include "Verification/VehicleV04EnvironmentRunner.h"
#include "Verification/VehicleV04ParameterResponseRunner.h"
#include "Verification/VehicleV04PhysicsBridgeRunner.h"
#include "Verification/VehicleSimS03CollisionRunner.h"

void AVehicleSimGameModeBase::BeginPlay()
{
	Super::BeginPlay();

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
	if (FParse::Param(CommandLine, TEXT("ShowCPhysicsUI"))
		|| FParse::Param(CommandLine, TEXT("RunCParameterUIAcceptance")))
	{
		if (UGameInstance* GameInstance = GetGameInstance())
		{
			if (UVehicleSceneManagerSubsystem* Manager =
				GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>())
			{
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
				Manager->ActivateSceneInCurrentWorld(TEXT("S03"), VehicleIds, Message);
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
	const FVector CameraLocation(1100.0f, -700.0f, 360.0f);
	const FRotator CameraRotation =
		(FVector(620.0f, 0.0f, 80.0f) - CameraLocation).Rotation();
	if (ACameraActor* Camera = GetWorld()->SpawnActor<ACameraActor>(
		ACameraActor::StaticClass(),
		CameraLocation,
		CameraRotation,
		CameraSpawnParameters))
	{
		Camera->SetActorLabel(TEXT("C_PhysicsUI_Camera"));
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
