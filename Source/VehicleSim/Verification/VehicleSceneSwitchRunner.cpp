#include "Verification/VehicleSceneSwitchRunner.h"

#include "Camera/CameraActor.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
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

FString AVehicleSceneSwitchRunner::GetMarkerPath() const
{
	return FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TEXT("SceneSwitch"),
		TEXT("PreviousScene.txt"));
}

int32 AVehicleSceneSwitchRunner::CountSceneCameras(FName SceneId) const
{
	const FString Prefix = SceneId.ToString() + TEXT("_Camera_");
	int32 Count = 0;
	for (TActorIterator<ACameraActor> It(GetWorld()); It; ++It)
	{
		if (It->GetActorNameOrLabel().StartsWith(Prefix))
		{
			++Count;
		}
	}
	return Count;
}

int32 AVehicleSceneSwitchRunner::CountActorsWithTag(FName Tag) const
{
	int32 Count = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(Tag))
		{
			++Count;
		}
	}
	return Count;
}

int32 AVehicleSceneSwitchRunner::CountActorsWithScenePrefix(
	FName SceneId) const
{
	const FString Prefix = SceneId.ToString() + TEXT("_");
	int32 Count = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->GetActorNameOrLabel().StartsWith(Prefix))
		{
			++Count;
		}
	}
	return Count;
}

FName AVehicleSceneSwitchRunner::ReadPreviousScene() const
{
	FString Value;
	if (FFileHelper::LoadFileToString(Value, *GetMarkerPath()))
	{
		Value.TrimStartAndEndInline();
		return FName(*Value);
	}
	return NAME_None;
}

void AVehicleSceneSwitchRunner::SavePreviousScene(FName SceneId) const
{
	const FString MarkerPath = GetMarkerPath();
	IFileManager::Get().MakeDirectory(
		*FPaths::GetPath(MarkerPath),
		true);
	FFileHelper::SaveStringToFile(
		SceneId.ToString(),
		*MarkerPath);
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
			TEXT("A_%sSceneSwitchStage.json"),
			*SceneId.ToString().Replace(TEXT(" "), TEXT("_"))));
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"sceneId\": \"%s\",\n")
		TEXT("  \"map\": \"%s\",\n")
		TEXT("  \"spawnedVehicles\": %d,\n")
		TEXT("  \"cameraCount\": %d,\n")
		TEXT("  \"previousSceneResidualActors\": %d,\n")
		TEXT("  \"detail\": \"%s\"\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*SceneId.ToString(),
		*GetCurrentMapName(),
		LastSpawnCount,
		LastCameraCount,
		LastResidualCount,
		*Detail.Replace(TEXT("\\"), TEXT("\\\\"))
			.Replace(TEXT("\""), TEXT("\\\"")));
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogVehicleSceneSwitch, Display,
		TEXT("A_SCENE_SWITCH_STAGE: scene=%s %s map=%s vehicles=%d cameras=%d residual=%d detail=%s"),
		*SceneId.ToString(),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*GetCurrentMapName(),
		LastSpawnCount,
		LastCameraCount,
		LastResidualCount,
		*Detail);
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
	const FName PreviousScene = ReadPreviousScene();
	const FName ActiveScene = MapName.Contains(TEXT("S01"))
		? FName(TEXT("S01"))
		: MapName.Contains(TEXT("S02"))
			? FName(TEXT("S02"))
			: MapName.Contains(TEXT("S03"))
				? FName(TEXT("S03"))
				: MapName.Contains(TEXT("S04"))
					? FName(TEXT("S04"))
					: MapName.Contains(TEXT("S05"))
						? FName(TEXT("S05"))
						: NAME_None;
	LastSpawnCount = Manager->GetSpawnedVehicles().Num();
	LastCameraCount = ActiveScene.IsNone()
		? 0
		: CountSceneCameras(ActiveScene);
	LastResidualCount = PreviousScene.IsNone()
		? 0
		: CountActorsWithScenePrefix(PreviousScene);

	auto ActivateNext =
		[this, Manager, &VehicleIds](
			FName CurrentScene,
			FName NextScene,
			const FString& Detail)
		{
			WriteStageReport(CurrentScene, true, Detail);
			SavePreviousScene(CurrentScene);
			FString Message;
			const EVehicleSceneOperationResult Result =
				Manager->LoadScene(NextScene, VehicleIds, Message);
			if (Result != EVehicleSceneOperationResult::Success)
			{
				Finish(false, Message);
			}
			else
			{
				bRequested = true;
			}
		};

	if (MapName.Contains(TEXT("S01")))
	{
		const bool bReturnVisit =
			IFileManager::Get().FileExists(*GetMarkerPath());
		if (Manager->GetCurrentSceneId() != TEXT("S01"))
		{
			if (!bInitialActivationRequested)
			{
				bInitialActivationRequested = true;
				FString Message;
				const EVehicleSceneOperationResult Result =
					Manager->ActivateSceneInCurrentWorld(
						TEXT("S01"),
						VehicleIds,
						Message);
				if (Result != EVehicleSceneOperationResult::Success)
				{
					Finish(false, Message);
				}
			}
			else if (ElapsedSeconds > 30.0)
			{
				Finish(false, TEXT("Initial S01 activation timed out."));
			}
			return;
		}
		if (Manager->GetCurrentSceneId() == TEXT("S01")
			&& LastSpawnCount == 1
			&& LastCameraCount >= 5
			&& LastResidualCount == 0)
		{
			if (!bReturnVisit)
			{
				ActivateNext(
					TEXT("S01"),
					TEXT("S02"),
					TEXT("S01 loaded with one vehicle, five or more cameras, and no previous-scene residue."));
			}
			else
			{
				LastResidualCount =
					CountActorsWithScenePrefix(TEXT("S05"));
				WriteStageReport(
					TEXT("S01 Return"),
					LastResidualCount == 0,
					TEXT("Returned to S01 without S05 actors remaining."));
				Finish(
					LastResidualCount == 0,
					TEXT("S01 -> S02 -> S03 -> S04 -> S05 -> S01 scene switch passed."));
			}
		}
		else if (ElapsedSeconds > 30.0)
		{
			Finish(false, TEXT("S01 did not activate with one vehicle and cameras."));
		}
		return;
	}

	if (MapName.Contains(TEXT("S02")))
	{
		const bool bReady =
			Manager->GetCurrentSceneId() == TEXT("S02")
			&& LastSpawnCount == 1
			&& LastCameraCount == 5
			&& LastResidualCount == 0
			&& CountActorsWithTag(TEXT("S02_Spawn_Vehicle_A")) == 1;
		if (bReady && !bRequested)
		{
			ActivateNext(
				TEXT("S02"),
				TEXT("S03"),
				TEXT("S02 loaded at S02_Spawn_Vehicle_A with one vehicle and five cameras; no S01 residue."));
		}
		else if (ElapsedSeconds > 30.0)
		{
			Finish(false, TEXT("S02 did not activate with the required spawn, vehicle, and five cameras."));
		}
		return;
	}

	if (MapName.Contains(TEXT("S03")))
	{
		if (Manager->GetCurrentSceneId() == TEXT("S03")
			&& LastSpawnCount == 1
			&& LastCameraCount >= 1
			&& LastResidualCount == 0
			&& !bRequested)
		{
			ActivateNext(
				TEXT("S03"),
				TEXT("S04"),
				TEXT("S03 loaded with one vehicle and no S02 residue."));
		}
		else if (ElapsedSeconds > 30.0)
		{
			Finish(false, TEXT("S03 did not activate cleanly."));
		}
		return;
	}

	if (MapName.Contains(TEXT("S04")))
	{
		if (Manager->GetCurrentSceneId() == TEXT("S04")
			&& LastSpawnCount == 1
			&& LastCameraCount >= 1
			&& LastResidualCount == 0
			&& !bRequested)
		{
			ActivateNext(
				TEXT("S04"),
				TEXT("S05"),
				TEXT("S04 loaded with one vehicle and no S03 residue."));
		}
		else if (ElapsedSeconds > 30.0)
		{
			Finish(false, TEXT("S04 did not activate cleanly."));
		}
		return;
	}

	if (MapName.Contains(TEXT("S05")))
	{
		if (Manager->GetCurrentSceneId() == TEXT("S05")
			&& LastSpawnCount == 1
			&& LastCameraCount >= 1
			&& LastResidualCount == 0
			&& !bRequested)
		{
			ActivateNext(
				TEXT("S05"),
				TEXT("S01"),
				TEXT("S05 loaded with one vehicle and no S04 residue."));
		}
		else if (ElapsedSeconds > 30.0)
		{
			Finish(false, TEXT("S05 did not activate cleanly."));
		}
		return;
	}

	if (ElapsedSeconds > 30.0)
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
		TEXT("A_S01_S05_SceneSwitch_2026-12-11.json"));
	IFileManager::Get().MakeDirectory(
		*FPaths::GetPath(ReportPath),
		true);
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"s01_s05_scene_switch_with_vehicle_spawn\",\n")
		TEXT("  \"route\": [\"S01\", \"S02\", \"S03\", \"S04\", \"S05\", \"S01\"],\n")
		TEXT("  \"vehicleId\": \"V04\",\n")
		TEXT("  \"s02CameraCount\": 5,\n")
		TEXT("  \"s02SpawnTag\": \"S02_Spawn_Vehicle_A\",\n")
		TEXT("  \"finalPreviousSceneResidualActors\": %d,\n")
		TEXT("  \"detail\": \"%s\"\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		LastResidualCount,
		*Detail.Replace(TEXT("\""), TEXT("\\\"")));
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogVehicleSceneSwitch, Display,
		TEXT("A_SCENE_SWITCH: %s detail=%s report=%s"),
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
