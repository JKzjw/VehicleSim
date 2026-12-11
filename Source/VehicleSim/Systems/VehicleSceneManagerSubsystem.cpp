#include "Systems/VehicleSceneManagerSubsystem.h"

#include "Core/Interfaces/VehicleControlInterface.h"
#include "Data/SceneProfileDataAsset.h"
#include "Data/VehicleProfileDataAsset.h"
#include "Data/VehicleSceneRegistryDataAsset.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PhysicsEngine/BodySetup.h"
#include "TimerManager.h"
#include "UObject/UObjectGlobals.h"
#include "Vehicles/VehicleActor.h"

DEFINE_LOG_CATEGORY_STATIC(LogVehicleSceneManager, Log, All);

void UVehicleSceneManagerSubsystem::Initialize(
	FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	if (IConsoleVariable* ConstraintSuspension = IConsoleManager::Get()
		.FindConsoleVariable(TEXT("p.Vehicle.DisableConstraintSuspension")))
	{
		ConstraintSuspension->Set(1, ECVF_SetByGameSetting);
	}

	FString CommandLineRegistryPath;
	if (FParse::Value(
		FCommandLine::Get(),
		TEXT("CRegistryPath="),
		CommandLineRegistryPath)
		&& !CommandLineRegistryPath.IsEmpty())
	{
		RegistryAssetPath = FSoftObjectPath(CommandLineRegistryPath);
	}
	if (RegistryAssetPath.IsNull())
	{
		RegistryAssetPath = FSoftObjectPath(
			TEXT("/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry.DA_VehicleSceneRegistry"));
	}
	if (!RegistryAssetPath.IsNull())
	{
		Registry = Cast<UVehicleSceneRegistryDataAsset>(
			RegistryAssetPath.TryLoad());
	}

	PostLoadMapHandle =
		FCoreUObjectDelegates::PostLoadMapWithWorld.AddUObject(
			this,
			&UVehicleSceneManagerSubsystem::HandlePostLoadMap);
}

void UVehicleSceneManagerSubsystem::Deinitialize()
{
	FCoreUObjectDelegates::PostLoadMapWithWorld.Remove(PostLoadMapHandle);
	PostLoadMapHandle.Reset();
	ClearSpawnedVehicles();
	Registry = nullptr;
	Super::Deinitialize();
}

void UVehicleSceneManagerSubsystem::SetRegistry(
	UVehicleSceneRegistryDataAsset* InRegistry)
{
	Registry = InRegistry;
}

UVehicleSceneRegistryDataAsset*
UVehicleSceneManagerSubsystem::GetRegistry() const
{
	return Registry;
}

EVehicleSceneOperationResult UVehicleSceneManagerSubsystem::LoadScene(
	FName SceneId,
	const TArray<FName>& VehicleIds,
	FString& OutMessage)
{
	USceneProfileDataAsset* Scene = nullptr;
	const EVehicleSceneOperationResult ResolveResult =
		ResolveScene(SceneId, Scene, OutMessage);
	if (ResolveResult != EVehicleSceneOperationResult::Success)
	{
		return Report(SceneId, ResolveResult, OutMessage);
	}

	if (Scene->Level.IsNull())
	{
		OutMessage = FString::Printf(
			TEXT("Scene %s has no registered level."),
			*SceneId.ToString());
		return Report(
			SceneId,
			EVehicleSceneOperationResult::MissingLevel,
			OutMessage);
	}

	UGameInstance* GameInstance = GetGameInstance();
	UWorld* CurrentWorld = GameInstance ? GameInstance->GetWorld() : nullptr;
	const FString CurrentMapName = CurrentWorld
		? FPackageName::GetShortName(
			UWorld::RemovePIEPrefix(CurrentWorld->GetMapName()))
		: FString();
	const FString TargetMapName = FPackageName::GetShortName(
		Scene->Level.ToSoftObjectPath().GetLongPackageName());
	if (!CurrentMapName.IsEmpty() && CurrentMapName == TargetMapName)
	{
		return ActivateSceneInCurrentWorld(SceneId, VehicleIds, OutMessage);
	}

	PendingSceneId = SceneId;
	PendingVehicleIds = VehicleIds;
	const FString Options = FString::Printf(
		TEXT("scene_id=%s"),
		*SceneId.ToString());
	UGameplayStatics::OpenLevelBySoftObjectPtr(
		GameInstance,
		Scene->Level,
		true,
		Options);

	OutMessage = FString::Printf(
		TEXT("Scene %s load requested."),
		*SceneId.ToString());
	return EVehicleSceneOperationResult::Success;
}

EVehicleSceneOperationResult
UVehicleSceneManagerSubsystem::ActivateSceneInCurrentWorld(
	FName SceneId,
	const TArray<FName>& VehicleIds,
	FString& OutMessage)
{
	USceneProfileDataAsset* Scene = nullptr;
	const EVehicleSceneOperationResult ResolveResult =
		ResolveScene(SceneId, Scene, OutMessage);
	if (ResolveResult != EVehicleSceneOperationResult::Success)
	{
		return Report(SceneId, ResolveResult, OutMessage);
	}

	UGameInstance* GameInstance = GetGameInstance();
	UWorld* World = GameInstance ? GameInstance->GetWorld() : nullptr;
	if (!World)
	{
		OutMessage = TEXT("No active world is available for scene activation.");
		return Report(
			SceneId,
			EVehicleSceneOperationResult::CurrentLevelMismatch,
			OutMessage);
	}

	if (!Scene->Level.IsNull())
	{
		const FString CurrentMapName = FPackageName::GetShortName(
			UWorld::RemovePIEPrefix(World->GetMapName()));
		const FString ExpectedMapName = FPackageName::GetShortName(
			Scene->Level.ToSoftObjectPath().GetLongPackageName());
		if (CurrentMapName != ExpectedMapName)
		{
			OutMessage = FString::Printf(
				TEXT("Scene %s expects %s but the active level is %s."),
				*SceneId.ToString(),
				*ExpectedMapName,
				*CurrentMapName);
			return Report(
				SceneId,
				EVehicleSceneOperationResult::CurrentLevelMismatch,
				OutMessage);
		}
	}

	return SpawnSceneVehicles(Scene, VehicleIds, World, OutMessage);
}

EVehicleSceneOperationResult UVehicleSceneManagerSubsystem::SwitchScene(
	FName SceneId,
	const TArray<FName>& VehicleIds,
	FString& OutMessage)
{
	return LoadScene(SceneId, VehicleIds, OutMessage);
}

EVehicleSceneOperationResult UVehicleSceneManagerSubsystem::ResetScene(
	FString& OutMessage)
{
	if (CurrentSceneId.IsNone())
	{
		OutMessage = TEXT("No active scene has been spawned.");
		return Report(
			CurrentSceneId,
			EVehicleSceneOperationResult::NoSpawnedVehicles,
			OutMessage);
	}
	return ActivateSceneInCurrentWorld(
		CurrentSceneId,
		CurrentVehicleIds,
		OutMessage);
}

EVehicleSceneOperationResult UVehicleSceneManagerSubsystem::ResetVehicles(
	FString& OutMessage)
{
	if (SpawnedVehicles.IsEmpty())
	{
		OutMessage = TEXT("No spawned vehicles are available to reset.");
		return Report(
			CurrentSceneId,
			EVehicleSceneOperationResult::NoSpawnedVehicles,
			OutMessage);
	}

	int32 ResetCount = 0;
	for (AVehicleActor* Vehicle : SpawnedVehicles)
	{
		if (!IsValid(Vehicle))
		{
			continue;
		}

		const FTransform* SpawnTransform = SpawnTransforms.Find(Vehicle);
		if (!SpawnTransform)
		{
			continue;
		}
		IVehicleControlInterface::Execute_ResetVehicle(
			Vehicle,
			*SpawnTransform);
		++ResetCount;
	}

	if (ResetCount == 0)
	{
		OutMessage = TEXT("All spawned vehicles have become invalid.");
		return Report(
			CurrentSceneId,
			EVehicleSceneOperationResult::ResetFailed,
			OutMessage);
	}

	OutMessage = FString::Printf(
		TEXT("Reset %d vehicle(s) in scene %s."),
		ResetCount,
		*CurrentSceneId.ToString());
	return Report(
		CurrentSceneId,
		EVehicleSceneOperationResult::Success,
		OutMessage);
}

FName UVehicleSceneManagerSubsystem::GetCurrentSceneId() const
{
	return CurrentSceneId;
}

TArray<AVehicleActor*>
UVehicleSceneManagerSubsystem::GetSpawnedVehicles() const
{
	TArray<AVehicleActor*> Result;
	for (AVehicleActor* Vehicle : SpawnedVehicles)
	{
		if (IsValid(Vehicle))
		{
			Result.Add(Vehicle);
		}
	}
	return Result;
}

EVehicleSceneOperationResult UVehicleSceneManagerSubsystem::ResolveScene(
	FName SceneId,
	USceneProfileDataAsset*& OutScene,
	FString& OutMessage) const
{
	OutScene = nullptr;
	if (!Registry)
	{
		OutMessage = TEXT("Vehicle scene registry is not configured.");
		return EVehicleSceneOperationResult::NoRegistry;
	}

	FString RegistryError;
	OutScene = Registry->FindSceneProfile(SceneId, RegistryError);
	if (!OutScene)
	{
		OutMessage = RegistryError;
		return EVehicleSceneOperationResult::SceneNotFound;
	}
	OutMessage.Reset();
	return EVehicleSceneOperationResult::Success;
}

EVehicleSceneOperationResult
UVehicleSceneManagerSubsystem::SpawnSceneVehicles(
	USceneProfileDataAsset* Scene,
	const TArray<FName>& VehicleIds,
	UWorld* World,
	FString& OutMessage)
{
	if (!Scene || !World || !Registry)
	{
		OutMessage = TEXT("Scene spawning is missing its scene, world, or registry.");
		return Report(
			Scene ? Scene->SceneId : NAME_None,
			EVehicleSceneOperationResult::SceneNotFound,
			OutMessage);
	}

	const TArray<FName>& EffectiveVehicleIds =
		VehicleIds.IsEmpty() ? Scene->DefaultVehicleIds : VehicleIds;
	if (EffectiveVehicleIds.IsEmpty())
	{
		OutMessage = FString::Printf(
			TEXT("Scene %s has no requested or default vehicle IDs."),
			*Scene->SceneId.ToString());
		return Report(
			Scene->SceneId,
			EVehicleSceneOperationResult::VehicleNotFound,
			OutMessage);
	}

	TArray<FName> SpawnTags = Scene->SpawnPointTags;
	if (SpawnTags.IsEmpty() && !Scene->DefaultSpawnTag.IsNone())
	{
		SpawnTags.Add(Scene->DefaultSpawnTag);
	}
	if (SpawnTags.IsEmpty())
	{
		OutMessage = FString::Printf(
			TEXT("Scene %s has no spawn point tags."),
			*Scene->SceneId.ToString());
		return Report(
			Scene->SceneId,
			EVehicleSceneOperationResult::MissingSpawnPoint,
			OutMessage);
	}

	FVector PreferredGroundLocation = FVector::ZeroVector;
	bool bHasPreferredGroundLocation = false;
	for (const FName SpawnTag : SpawnTags)
	{
		TArray<AActor*> GroundSpawnActors;
		UGameplayStatics::GetAllActorsWithTag(
			World,
			SpawnTag,
			GroundSpawnActors);
		if (!GroundSpawnActors.IsEmpty() && IsValid(GroundSpawnActors[0]))
		{
			PreferredGroundLocation =
				GroundSpawnActors[0]->GetActorLocation();
			bHasPreferredGroundLocation = true;
			break;
		}
	}

	ClearSpawnedVehicles();
	RefreshRuntimeStaticCollision(
		World,
		bHasPreferredGroundLocation
			? &PreferredGroundLocation
			: nullptr);

	for (int32 Index = 0; Index < EffectiveVehicleIds.Num(); ++Index)
	{
		const FName VehicleId = EffectiveVehicleIds[Index];
		FString RegistryError;
		UVehicleProfileDataAsset* VehicleProfile =
			Registry->FindVehicleProfile(VehicleId, RegistryError);
		if (!VehicleProfile)
		{
			ClearSpawnedVehicles();
			OutMessage = RegistryError;
			return Report(
				Scene->SceneId,
				EVehicleSceneOperationResult::VehicleNotFound,
				OutMessage);
		}

		UClass* VehicleClass =
			VehicleProfile->VehicleBlueprint.LoadSynchronous();
		if (!VehicleClass ||
			!VehicleClass->IsChildOf(AVehicleActor::StaticClass()))
		{
			ClearSpawnedVehicles();
			OutMessage = FString::Printf(
				TEXT("Vehicle %s has no AVehicleActor Blueprint class."),
				*VehicleId.ToString());
			return Report(
				Scene->SceneId,
				EVehicleSceneOperationResult::MissingVehicleClass,
				OutMessage);
		}

		const FName SpawnTag = SpawnTags[Index % SpawnTags.Num()];
		TArray<AActor*> SpawnActors;
		UGameplayStatics::GetAllActorsWithTag(
			World,
			SpawnTag,
			SpawnActors);
		if (SpawnActors.IsEmpty())
		{
			ClearSpawnedVehicles();
			OutMessage = FString::Printf(
				TEXT("Scene %s has no actor tagged %s."),
				*Scene->SceneId.ToString(),
				*SpawnTag.ToString());
			return Report(
				Scene->SceneId,
				EVehicleSceneOperationResult::MissingSpawnPoint,
				OutMessage);
		}
		if (SpawnActors.Num() > 1)
		{
			UE_LOG(LogVehicleSceneManager, Warning,
				TEXT("Scene %s has %d actors tagged %s; using the first."),
				*Scene->SceneId.ToString(),
				SpawnActors.Num(),
				*SpawnTag.ToString());
		}

		const FTransform SpawnTransform = SpawnActors[0]->GetActorTransform();
		AVehicleActor* Vehicle = World->SpawnActorDeferred<AVehicleActor>(
			VehicleClass,
			SpawnTransform,
			nullptr,
			nullptr,
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (!Vehicle)
		{
			ClearSpawnedVehicles();
			OutMessage = FString::Printf(
				TEXT("Failed to spawn vehicle %s at tag %s."),
				*VehicleId.ToString(),
				*SpawnTag.ToString());
			return Report(
				Scene->SceneId,
				EVehicleSceneOperationResult::SpawnFailed,
				OutMessage);
		}

		// PostInitializeComponents configures Chaos from this profile. Assign
		// it before finishing the deferred spawn so each Blueprint keeps its
		// own chassis mesh, mass, wheel offsets, and floor clearance.
		Vehicle->VehicleProfile = VehicleProfile;
		Vehicle->FinishSpawning(SpawnTransform);

		Vehicle->Tags.AddUnique(FName(*FString::Printf(
			TEXT("VehicleProfile_%s"),
			*VehicleId.ToString())));
		SpawnedVehicles.Add(Vehicle);
		SpawnTransforms.Add(Vehicle, SpawnTransform);
	}

	CurrentSceneId = Scene->SceneId;
	CurrentVehicleIds = EffectiveVehicleIds;
	PendingSceneId = NAME_None;
	PendingVehicleIds.Reset();

	OutMessage = FString::Printf(
		TEXT("Loaded scene %s with %d vehicle(s)."),
		*CurrentSceneId.ToString(),
		SpawnedVehicles.Num());
	UE_LOG(LogVehicleSceneManager, Display, TEXT("%s"), *OutMessage);
	return Report(
		CurrentSceneId,
		EVehicleSceneOperationResult::Success,
		OutMessage);
}

void UVehicleSceneManagerSubsystem::RefreshRuntimeStaticCollision(
	UWorld* World,
	const FVector* PreferredGroundLocation) const
{
	if (!World)
	{
		return;
	}

	TSet<FString> ActiveEnvironmentMeshes;
	bool bGroundBoundsCaptured = false;
	FBox RuntimeGroundBounds(ForceInit);
	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		const FString ActorName = It->GetActorNameOrLabel();
		if (!ActorName.EndsWith(TEXT("_SimpleFloorActor"))
			&& !ActorName.EndsWith(TEXT("_Showroom_Visual"))
			&& !ActorName.Contains(TEXT("_COL_"))
			&& !ActorName.EndsWith(TEXT("_Collision"))
			&& ActorName != TEXT("S01_Visual"))
		{
			continue;
		}

		UStaticMeshComponent* Component =
			It->GetStaticMeshComponent();
		if (!Component)
		{
			continue;
		}

		const bool bSimpleFloor =
			ActorName.EndsWith(TEXT("_SimpleFloorActor"));
		const bool bCombinedCollisionActor =
			!ActorName.Contains(TEXT("_COL_"))
			&& ActorName.EndsWith(TEXT("_Collision"));
		const bool bS01VisualCollisionFallback =
			ActorName == TEXT("S01_Visual");
		const bool bEnvironmentProxy =
			ActorName.Contains(TEXT("_COL_"))
			|| bCombinedCollisionActor
			|| bS01VisualCollisionFallback;
		if (bEnvironmentProxy)
		{
			const bool bGroundProxy =
				ActorName.Contains(TEXT("_COL_Ground"));
			const FString MeshPath = Component->GetStaticMesh()
				? Component->GetStaticMesh()->GetPathName()
				: FString();
			if (bGroundProxy)
			{
				if (!bGroundBoundsCaptured)
				{
					RuntimeGroundBounds = Component->Bounds.GetBox();
					bGroundBoundsCaptured = true;
				}
				Component->SetCollisionEnabled(
					ECollisionEnabled::NoCollision);
				Component->RecreatePhysicsState();
				continue;
			}
			if (bCombinedCollisionActor
				&& !bGroundBoundsCaptured)
			{
				const FBox CombinedBounds = Component->Bounds.GetBox();
				float FloorTopZ = CombinedBounds.Min.Z + 10.0f;
				if (PreferredGroundLocation)
				{
					FHitResult GroundHit;
					FCollisionQueryParams GroundQuery(
						SCENE_QUERY_STAT(CombinedCollisionGround),
						false);
					if (World->LineTraceSingleByChannel(
						GroundHit,
						FVector(
							PreferredGroundLocation->X,
							PreferredGroundLocation->Y,
							CombinedBounds.Max.Z + 500.0f),
						FVector(
							PreferredGroundLocation->X,
							PreferredGroundLocation->Y,
							CombinedBounds.Min.Z - 500.0f),
						ECC_GameTraceChannel1,
						GroundQuery))
					{
						FloorTopZ = static_cast<float>(
							GroundHit.ImpactPoint.Z);
					}
				}
				FVector FloorCenter(
					CombinedBounds.GetCenter().X,
					CombinedBounds.GetCenter().Y,
					FloorTopZ - 2.5f);
				const FVector FloorExtent(
					PreferredGroundLocation
						? FMath::Min(
							static_cast<float>(
								CombinedBounds.GetExtent().X),
							5000.0f)
						: CombinedBounds.GetExtent().X,
					PreferredGroundLocation
						? FMath::Min(
							static_cast<float>(
								CombinedBounds.GetExtent().Y),
							5000.0f)
						: CombinedBounds.GetExtent().Y,
					2.5f);
				if (PreferredGroundLocation)
				{
					FloorCenter = FVector(
						PreferredGroundLocation->X,
						PreferredGroundLocation->Y,
						FloorTopZ - 2.5f);
				}
				RuntimeGroundBounds = FBox(
					FloorCenter - FloorExtent,
					FloorCenter + FloorExtent);
				bGroundBoundsCaptured = true;
			}
			if (!MeshPath.IsEmpty()
				&& ActiveEnvironmentMeshes.Contains(MeshPath))
			{
				Component->SetCollisionEnabled(
					ECollisionEnabled::NoCollision);
				Component->RecreatePhysicsState();
				UE_LOG(LogVehicleSceneManager, Warning,
					TEXT("Disabled duplicate environment proxy %s for mesh %s."),
					*ActorName,
					*MeshPath);
				continue;
			}
			if (!MeshPath.IsEmpty())
			{
				ActiveEnvironmentMeshes.Add(MeshPath);
			}
			Component->SetCollisionProfileName(TEXT("BlockAll"));
			Component->SetCollisionEnabled(
				ECollisionEnabled::QueryAndPhysics);
			Component->SetCollisionObjectType(ECC_WorldStatic);
			Component->SetCollisionResponseToChannel(
				ECC_Vehicle,
				ECR_Block);
			Component->SetCollisionResponseToChannel(
				ECC_GameTraceChannel1,
				ECR_Block);
			UBodySetup* BodySetup = Component->GetStaticMesh()
				? Component->GetStaticMesh()->GetBodySetup()
				: nullptr;
			if (BodySetup
				&& BodySetup->AggGeom.GetElementCount() == 0
				&& BodySetup->GetCollisionTraceFlag()
					!= ECollisionTraceFlag::CTF_UseComplexAsSimple)
			{
				BodySetup->CollisionTraceFlag =
					ECollisionTraceFlag::CTF_UseComplexAsSimple;
				BodySetup->InvalidatePhysicsData();
				BodySetup->CreatePhysicsMeshes();
				UE_LOG(LogVehicleSceneManager, Display,
					TEXT("Enabled runtime complex-as-simple collision for %s."),
					*ActorName);
			}
		}
		else
		{
			Component->SetCollisionProfileName(
				bSimpleFloor ? TEXT("BlockAll") : TEXT("NoCollision"));
			Component->SetCollisionEnabled(
				bSimpleFloor
					? ECollisionEnabled::QueryAndPhysics
					: ECollisionEnabled::NoCollision);
		}
		Component->RecreatePhysicsState();
		UE_LOG(LogVehicleSceneManager, Display,
			TEXT("Refreshed runtime collision for %s profile=%s enabled=%d bounds=%s"),
			*ActorName,
			*Component->GetCollisionProfileName().ToString(),
			static_cast<int32>(Component->GetCollisionEnabled()),
			*Component->Bounds.ToString());
	}

	AStaticMeshActor* ExistingRuntimeGround = nullptr;
	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		if (It->Tags.Contains(FName(TEXT("C_RuntimeGroundProxy"))))
		{
			ExistingRuntimeGround = *It;
			break;
		}
	}
	if (!ExistingRuntimeGround && bGroundBoundsCaptured)
	{
		UStaticMesh* CubeMesh = LoadObject<UStaticMesh>(
			nullptr,
			TEXT("/Engine/BasicShapes/Cube.Cube"));
		FActorSpawnParameters SpawnParameters;
		SpawnParameters.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AStaticMeshActor* RuntimeGround = World->SpawnActor<AStaticMeshActor>(
			RuntimeGroundBounds.GetCenter(),
			FRotator::ZeroRotator,
			SpawnParameters);
		if (RuntimeGround && CubeMesh)
		{
			RuntimeGround->Tags.Add(FName(TEXT("C_RuntimeGroundProxy")));
			UStaticMeshComponent* GroundComponent =
				RuntimeGround->GetStaticMeshComponent();
			GroundComponent->SetMobility(EComponentMobility::Movable);
			GroundComponent->SetStaticMesh(CubeMesh);
			RuntimeGround->SetActorScale3D(FVector(
				RuntimeGroundBounds.GetExtent().X / 50.0f,
				RuntimeGroundBounds.GetExtent().Y / 50.0f,
				RuntimeGroundBounds.GetExtent().Z / 50.0f));
			GroundComponent->SetCollisionProfileName(TEXT("BlockAll"));
			GroundComponent->SetCollisionEnabled(
				ECollisionEnabled::QueryAndPhysics);
			GroundComponent->SetVisibility(false, true);
			GroundComponent->SetHiddenInGame(true, true);
			GroundComponent->RecreatePhysicsState();
			UE_LOG(LogVehicleSceneManager, Display,
				TEXT("Spawned runtime simple ground proxy center=%s extent=%s."),
				*RuntimeGroundBounds.GetCenter().ToCompactString(),
				*RuntimeGroundBounds.GetExtent().ToCompactString());
		}
	}
}

void UVehicleSceneManagerSubsystem::ClearSpawnedVehicles()
{
	for (AVehicleActor* Vehicle : SpawnedVehicles)
	{
		if (IsValid(Vehicle))
		{
			Vehicle->Destroy();
		}
	}
	SpawnedVehicles.Reset();
	SpawnTransforms.Reset();
}

EVehicleSceneOperationResult UVehicleSceneManagerSubsystem::Report(
	FName SceneId,
	EVehicleSceneOperationResult Result,
	const FString& Message)
{
	if (Result == EVehicleSceneOperationResult::Success)
	{
		UE_LOG(LogVehicleSceneManager, Display, TEXT("%s"), *Message);
	}
	else
	{
		UE_LOG(LogVehicleSceneManager, Warning, TEXT("%s"), *Message);
	}
	OnSceneOperation.Broadcast(SceneId, Result, Message);
	return Result;
}

void UVehicleSceneManagerSubsystem::HandlePostLoadMap(UWorld* LoadedWorld)
{
	if (PendingSceneId.IsNone() || !LoadedWorld)
	{
		return;
	}

	const FName SceneId = PendingSceneId;
	const TArray<FName> VehicleIds = PendingVehicleIds;
	LoadedWorld->GetTimerManager().SetTimerForNextTick(
		FTimerDelegate::CreateWeakLambda(
			this,
			[this, WeakWorld = TWeakObjectPtr<UWorld>(LoadedWorld), SceneId, VehicleIds]()
			{
				if (!WeakWorld.IsValid())
				{
					return;
				}
				FString Message;
				ActivateSceneInCurrentWorld(SceneId, VehicleIds, Message);
			}));
}
