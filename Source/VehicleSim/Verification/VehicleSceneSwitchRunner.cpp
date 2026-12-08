#include "Verification/VehicleSceneSwitchRunner.h"

#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "Vehicles/VehicleActor.h"

DEFINE_LOG_CATEGORY_STATIC(LogVehicleSceneSwitch, Log, All);

AVehicleSceneSwitchRunner::AVehicleSceneSwitchRunner()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AVehicleSceneSwitchRunner::BeginPlay()
{
	Super::BeginPlay();
}

UVehicleSceneManagerSubsystem*
AVehicleSceneSwitchRunner::GetSceneManager() const
{
	UGameInstance* GameInstance = GetGameInstance();
	return GameInstance
		? GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>()
		: nullptr;
}

FString AVehicleSceneSwitchRunner::GetCurrentMapName() const
{
	const UWorld* World = GetWorld();
	return World
		? FPackageName::GetShortName(
			UWorld::RemovePIEPrefix(World->GetMapName()))
		: FString();
}

void AVehicleSceneSwitchRunner::WriteStageReport(
	FName SceneId,
	bool bPassed,
	const FString& Detail)
{
	const FString ReportDirectory = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TEXT("SceneSwitch"));
	IFileManager::Get().MakeDirectory(*ReportDirectory, true);
	const FString ReportPath = FPaths::Combine(
		ReportDirectory,
		FString::Printf(
			TEXT("C_%sSceneSwitchStage.json"),
			*SceneId.ToString()));
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"sceneId\": \"%s\",\n")
		TEXT("  \"map\": \"%s\",\n")
		TEXT("  \"detail\": \"%s\"\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*SceneId.ToString(),
		*GetCurrentMapName(),
		*Detail.Replace(TEXT("\\"), TEXT("\\\\"))
			.Replace(TEXT("\""), TEXT("\\\"")));
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogVehicleSceneSwitch, Display,
		TEXT("C_SCENE_SWITCH_STAGE: scene=%s %s map=%s detail=%s report=%s"),
		*SceneId.ToString(),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*GetCurrentMapName(),
		*Detail,
		*ReportPath);
}

void AVehicleSceneSwitchRunner::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bCompleted)
	{
		return;
	}
	ElapsedSeconds += DeltaSeconds;
	UVehicleSceneManagerSubsystem* Manager = GetSceneManager();
	if (!Manager)
	{
		Finish(false, TEXT("Scene manager unavailable."));
		return;
	}

	const FString MapName = GetCurrentMapName();
	const TArray<FName> VehicleIds = { FName(TEXT("V04")) };
	if (MapName.Contains(TEXT("S03")))
	{
		if (!bRequested)
		{
			FString Message;
			const EVehicleSceneOperationResult Result =
				Manager->LoadScene(TEXT("S04"), VehicleIds, Message);
			bRequested = true;
			if (Result != EVehicleSceneOperationResult::Success)
			{
				Finish(false, Message);
			}
		}
		return;
	}

	if (MapName.Contains(TEXT("S04")))
	{
		if (Manager->GetCurrentSceneId() == TEXT("S04")
			&& Manager->GetSpawnedVehicles().Num() == 1)
		{
			WriteStageReport(
				TEXT("S04"),
				true,
				TEXT("Registered profile opened and one vehicle spawned."));
			FString Message;
			const EVehicleSceneOperationResult Result =
				Manager->LoadScene(TEXT("S05"), VehicleIds, Message);
			if (Result != EVehicleSceneOperationResult::Success)
			{
				Finish(false, Message);
			}
			else
			{
				bRequested = true;
			}
		}
		else if (ElapsedSeconds > 10.0)
		{
			Finish(false, TEXT("S04 did not activate with one vehicle."));
		}
		return;
	}

	if (MapName.Contains(TEXT("S05")))
	{
		if (Manager->GetCurrentSceneId() == TEXT("S05")
			&& Manager->GetSpawnedVehicles().Num() == 1)
		{
			WriteStageReport(
				TEXT("S05"),
				true,
				TEXT("Registered profile opened and one vehicle spawned."));
			Finish(true, TEXT("S03 -> S04 -> S05 scene switching passed."));
		}
		else if (ElapsedSeconds > 10.0)
		{
			Finish(false, TEXT("S05 did not activate with one vehicle."));
		}
		return;
	}

	if (ElapsedSeconds > 10.0)
	{
		Finish(false, TEXT("Unexpected map during scene switch test."));
	}
}

void AVehicleSceneSwitchRunner::Finish(
	bool bPassed,
	const FString& Detail)
{
	if (bCompleted)
	{
		return;
	}
	bCompleted = true;
	const FString ReportPath = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TEXT("SceneSwitch"),
		TEXT("C_SceneSwitchAcceptance.json"));
	IFileManager::Get().MakeDirectory(
		*FPaths::GetPath(ReportPath),
		true);
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"data_driven_scene_switch\",\n")
		TEXT("  \"route\": [\"S03\", \"S04\", \"S05\"],\n")
		TEXT("  \"vehicleId\": \"V04\",\n")
		TEXT("  \"detail\": \"%s\"\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*Detail.Replace(TEXT("\""), TEXT("\\\"")));
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogVehicleSceneSwitch, Display,
		TEXT("C_SCENE_SWITCH: %s detail=%s report=%s"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*Detail,
		*ReportPath);
	if (FParse::Param(
		FCommandLine::Get(),
		TEXT("ExitAfterCSceneSwitchAcceptance")))
	{
		FPlatformMisc::RequestExit(false);
	}
}
