#include "Verification/VehicleS03Stage5AcceptanceRunner.h"

#include "Core/Interfaces/VehicleControlInterface.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "TimerManager.h"
#include "Vehicles/VehicleActor.h"

DEFINE_LOG_CATEGORY_STATIC(LogS03Stage5Acceptance, Log, All);

AVehicleS03Stage5AcceptanceRunner::AVehicleS03Stage5AcceptanceRunner()
{
	PrimaryActorTick.bCanEverTick = false;
}

void AVehicleS03Stage5AcceptanceRunner::BeginPlay()
{
	Super::BeginPlay();
	GetWorld()->GetTimerManager().SetTimerForNextTick(
		FTimerDelegate::CreateUObject(
			this,
			&AVehicleS03Stage5AcceptanceRunner::RunAcceptance));
}

void AVehicleS03Stage5AcceptanceRunner::RunAcceptance()
{
	UWorld* World = GetWorld();
	UGameInstance* GameInstance = GetGameInstance();
	UVehicleSceneManagerSubsystem* Manager =
		GameInstance
			? GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>()
			: nullptr;
	if (!World || !Manager || !Manager->GetRegistry())
	{
		UE_LOG(LogS03Stage5Acceptance, Error,
			TEXT("S03_STAGE5_ACCEPTANCE: FAIL missing world, manager or registry"));
		return;
	}

	TArray<AActor*> SpawnA;
	TArray<AActor*> SpawnB;
	UGameplayStatics::GetAllActorsWithTag(
		World,
		TEXT("S03_Spawn_Vehicle_A"),
		SpawnA);
	UGameplayStatics::GetAllActorsWithTag(
		World,
		TEXT("S03_Spawn_Vehicle_B"),
		SpawnB);
	if (SpawnA.IsEmpty() || SpawnB.IsEmpty())
	{
		UE_LOG(LogS03Stage5Acceptance, Error,
			TEXT("S03_STAGE5_ACCEPTANCE: FAIL spawn markers missing"));
		return;
	}

	const FName V04(TEXT("V04"));
	const TArray<FName> VehicleIds = { V04, V04 };
	FString Message;
	const EVehicleSceneOperationResult LoadResult =
		Manager->ActivateSceneInCurrentWorld(
			TEXT("S03"),
			VehicleIds,
			Message);
	TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
	const bool bSpawnPassed =
		LoadResult == EVehicleSceneOperationResult::Success
		&& Vehicles.Num() == 2
		&& Vehicles[0]->GetActorLocation().Equals(
			SpawnA[0]->GetActorLocation(),
			0.5f)
		&& Vehicles[1]->GetActorLocation().Equals(
			SpawnB[0]->GetActorLocation(),
			0.5f);

	TArray<FTransform> CameraTransforms;
	if (Vehicles.Num() == 2)
	{
		CameraTransforms.Add(
			Vehicles[0]->CameraRoot->GetComponentTransform());
		CameraTransforms.Add(
			Vehicles[1]->CameraRoot->GetComponentTransform());
		for (int32 Index = 0; Index < Vehicles.Num(); ++Index)
		{
			Vehicles[Index]->SetActorLocation(
				Vehicles[Index]->GetActorLocation() +
				FVector(250.0f, (Index == 0 ? 150.0f : -150.0f), 30.0f));
			Vehicles[Index]->GetRootComponent()->ComponentVelocity =
				FVector(Index == 0 ? 450.0f : -450.0f, 0.0f, 0.0f);
			IVehicleControlInterface::Execute_SetDriveInput(
				Vehicles[Index],
				0.5f,
				0.0f,
				Index == 0 ? 1.0f : -1.0f,
				false);
		}
	}

	const EVehicleSceneOperationResult ResetResult =
		Manager->ResetVehicles(Message);
	Vehicles = Manager->GetSpawnedVehicles();
	if (Vehicles.Num() != 2 || CameraTransforms.Num() != 2)
	{
		UE_LOG(LogS03Stage5Acceptance, Error,
			TEXT("S03_STAGE5_ACCEPTANCE: FAIL expected two spawned V04 vehicles after reset"));
		return;
	}
	const bool bResetPassed =
		ResetResult == EVehicleSceneOperationResult::Success
		&& Vehicles[0]->GetActorLocation().Equals(
			SpawnA[0]->GetActorLocation(),
			0.5f)
		&& Vehicles[1]->GetActorLocation().Equals(
			SpawnB[0]->GetActorLocation(),
			0.5f)
		&& Vehicles[0]->GetVelocity().IsNearlyZero(0.5f)
		&& Vehicles[1]->GetVelocity().IsNearlyZero(0.5f)
		&& Vehicles[0]->CameraRoot->GetComponentTransform().Equals(
			CameraTransforms[0],
			0.5f)
		&& Vehicles[1]->CameraRoot->GetComponentTransform().Equals(
			CameraTransforms[1],
			0.5f);

	const FVehicleTelemetry TelemetryA =
		IVehicleControlInterface::Execute_GetVehicleTelemetry(Vehicles[0]);
	const FVehicleTelemetry TelemetryB =
		IVehicleControlInterface::Execute_GetVehicleTelemetry(Vehicles[1]);
	const bool bCollisionStateReset =
		TelemetryA.LastImpactSpeedKmh <= 0.01f
		&& TelemetryB.LastImpactSpeedKmh <= 0.01f
		&& TelemetryA.LastImpactImpulse <= 0.01f
		&& TelemetryB.LastImpactImpulse <= 0.01f
		&& TelemetryA.LastImpactObject == nullptr
		&& TelemetryB.LastImpactObject == nullptr;

	const EVehicleSceneOperationResult SwitchResult =
		Manager->SwitchScene(TEXT("S03"), VehicleIds, Message);
	Vehicles = Manager->GetSpawnedVehicles();
	const bool bSwitchPassed =
		SwitchResult == EVehicleSceneOperationResult::Success
		&& Vehicles.Num() == 2;

	const EVehicleSceneOperationResult ResetSceneResult =
		Manager->ResetScene(Message);
	Vehicles = Manager->GetSpawnedVehicles();
	const bool bSceneResetPassed =
		ResetSceneResult == EVehicleSceneOperationResult::Success
		&& Vehicles.Num() == 2;
	const bool bPassed =
		bSpawnPassed
		&& bResetPassed
		&& bCollisionStateReset
		&& bSwitchPassed
		&& bSceneResetPassed;

	const FString ReportPath = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TEXT("S03"),
		TEXT("A_Stage5SceneReset.json"));
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(ReportPath), true);
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"sceneSpawn\": %s,\n")
		TEXT("  \"vehicleReset\": %s,\n")
		TEXT("  \"collisionStateReset\": %s,\n")
		TEXT("  \"sceneSwitch\": %s,\n")
		TEXT("  \"sceneReset\": %s,\n")
		TEXT("  \"spawnedVehicles\": %d,\n")
		TEXT("  \"message\": \"%s\"\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		bSpawnPassed ? TEXT("true") : TEXT("false"),
		bResetPassed ? TEXT("true") : TEXT("false"),
		bCollisionStateReset ? TEXT("true") : TEXT("false"),
		bSwitchPassed ? TEXT("true") : TEXT("false"),
		bSceneResetPassed ? TEXT("true") : TEXT("false"),
		Vehicles.Num(),
		*Message.Replace(TEXT("\""), TEXT("'")));
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogS03Stage5Acceptance, Display,
		TEXT("S03_STAGE5_ACCEPTANCE: %s spawn=%d reset=%d collisionState=%d switch=%d sceneReset=%d report=%s message=%s"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		bSpawnPassed,
		bResetPassed,
		bCollisionStateReset,
		bSwitchPassed,
		bSceneResetPassed,
		*ReportPath,
		*Message);
}
