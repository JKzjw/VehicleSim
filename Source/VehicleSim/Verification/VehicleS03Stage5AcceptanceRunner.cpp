#include "Verification/VehicleS03Stage5AcceptanceRunner.h"

#include "Core/Interfaces/VehicleControlInterface.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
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

	const FVector ExpectedSpawnA(-650.0f, -850.0f, 10.0f);
	const FVector ExpectedSpawnB(650.0f, 850.0f, 10.0f);
	const bool bSpawnMarkersPassed =
		SpawnA[0]->GetActorLocation().Equals(ExpectedSpawnA, 0.5f)
		&& SpawnB[0]->GetActorLocation().Equals(ExpectedSpawnB, 0.5f)
		&& FMath::Abs(FRotator::NormalizeAxis(
			SpawnA[0]->GetActorRotation().Yaw - 90.0f)) <= 0.1f
		&& FMath::Abs(FRotator::NormalizeAxis(
			SpawnB[0]->GetActorRotation().Yaw - 270.0f)) <= 0.1f;

	AStaticMeshActor* SimpleFloor = nullptr;
	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		if (It->GetActorNameOrLabel() == TEXT("S03_COL_SimpleFloorActor"))
		{
			SimpleFloor = *It;
			break;
		}
	}
	FHitResult FloorHit;
	FCollisionQueryParams FloorQuery(
		SCENE_QUERY_STAT(S03Stage5SimpleFloor), false);
	FloorQuery.AddIgnoredActor(this);
	const bool bFloorTraceHit = World->LineTraceSingleByChannel(
		FloorHit,
		FVector(0.0f, 0.0f, 100.0f),
		FVector(0.0f, 0.0f, -100.0f),
		ECC_Visibility,
		FloorQuery);
	const UStaticMeshComponent* FloorComponent = SimpleFloor
		? SimpleFloor->GetStaticMeshComponent()
		: nullptr;
	const bool bSimpleFloorPassed =
		SimpleFloor
		&& FloorComponent
		&& bFloorTraceHit
		&& FloorHit.GetActor() == SimpleFloor
		&& FMath::Abs(FloorHit.ImpactPoint.Z) <= 0.1f
		&& FloorComponent->GetCollisionProfileName()
			== FName(TEXT("BlockAll"))
		&& FloorComponent->GetCollisionEnabled()
			== ECollisionEnabled::QueryAndPhysics
		&& SimpleFloor->GetActorEnableCollision();

	bool bVisualCollisionPassed = false;
	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		if (!It->GetActorNameOrLabel().EndsWith(
			TEXT("_Showroom_Visual")))
		{
			continue;
		}
		const UStaticMeshComponent* VisualComponent =
			It->GetStaticMeshComponent();
		bVisualCollisionPassed =
			VisualComponent
			&& VisualComponent->GetCollisionEnabled()
				== ECollisionEnabled::NoCollision
			&& VisualComponent->GetCollisionProfileName()
				== FName(TEXT("NoCollision"));
		break;
	}

	const TArray<FName> DefaultVehicleIds;
	FString Message;
	const EVehicleSceneOperationResult LoadResult =
		Manager->ActivateSceneInCurrentWorld(
			TEXT("S03"),
			DefaultVehicleIds,
			Message);
	TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
	const bool bDefaultV04Vehicles =
		Vehicles.Num() == 2
		&& Vehicles[0]->Tags.Contains(
			FName(TEXT("VehicleProfile_V04")))
		&& Vehicles[1]->Tags.Contains(
			FName(TEXT("VehicleProfile_V04")))
		&& Vehicles[0]->GetClass()->GetName().Contains(
			TEXT("BP_Vehicle_V04"))
		&& Vehicles[1]->GetClass()->GetName().Contains(
			TEXT("BP_Vehicle_V04"));
	const bool bSpawnPassed =
		LoadResult == EVehicleSceneOperationResult::Success
		&& bSpawnMarkersPassed
		&& bSimpleFloorPassed
		&& bVisualCollisionPassed
		&& bDefaultV04Vehicles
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
		Manager->SwitchScene(TEXT("S03"), DefaultVehicleIds, Message);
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
		TEXT("  \"spawnMarkers\": %s,\n")
		TEXT("  \"simpleFloor\": %s,\n")
		TEXT("  \"visualCollisionDisabled\": %s,\n")
		TEXT("  \"defaultV04Vehicles\": %s,\n")
		TEXT("  \"vehicleReset\": %s,\n")
		TEXT("  \"collisionStateReset\": %s,\n")
		TEXT("  \"sceneSwitch\": %s,\n")
		TEXT("  \"sceneReset\": %s,\n")
		TEXT("  \"spawnedVehicles\": %d,\n")
		TEXT("  \"message\": \"%s\"\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		bSpawnPassed ? TEXT("true") : TEXT("false"),
		bSpawnMarkersPassed ? TEXT("true") : TEXT("false"),
		bSimpleFloorPassed ? TEXT("true") : TEXT("false"),
		bVisualCollisionPassed ? TEXT("true") : TEXT("false"),
		bDefaultV04Vehicles ? TEXT("true") : TEXT("false"),
		bResetPassed ? TEXT("true") : TEXT("false"),
		bCollisionStateReset ? TEXT("true") : TEXT("false"),
		bSwitchPassed ? TEXT("true") : TEXT("false"),
		bSceneResetPassed ? TEXT("true") : TEXT("false"),
		Vehicles.Num(),
		*Message.Replace(TEXT("\""), TEXT("'")));
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogS03Stage5Acceptance, Display,
		TEXT("S03_STAGE5_ACCEPTANCE: %s spawn=%d markers=%d floor=%d visualCollision=%d defaults=%d reset=%d collisionState=%d switch=%d sceneReset=%d report=%s message=%s"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		bSpawnPassed,
		bSpawnMarkersPassed,
		bSimpleFloorPassed,
		bVisualCollisionPassed,
		bDefaultV04Vehicles,
		bResetPassed,
		bCollisionStateReset,
		bSwitchPassed,
		bSceneResetPassed,
		*ReportPath,
		*Message);

	if (FParse::Param(
		FCommandLine::Get(),
		TEXT("ExitAfterS03Stage5Acceptance")))
	{
		FTimerHandle ExitTimerHandle;
		World->GetTimerManager().SetTimer(
			ExitTimerHandle,
			FTimerDelegate::CreateLambda([]()
			{
				FPlatformMisc::RequestExit(false);
			}),
			1.0f,
			false);
	}
}
