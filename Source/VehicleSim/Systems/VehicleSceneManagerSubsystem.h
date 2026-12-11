#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "VehicleSceneManagerSubsystem.generated.h"

class AVehicleActor;
class USceneProfileDataAsset;
class UVehicleSceneRegistryDataAsset;

UENUM(BlueprintType)
enum class EVehicleSceneOperationResult : uint8
{
	Success,
	NoRegistry,
	SceneNotFound,
	MissingLevel,
	CurrentLevelMismatch,
	MissingSpawnPoint,
	VehicleNotFound,
	MissingVehicleClass,
	SpawnFailed,
	NoSpawnedVehicles,
	ResetFailed
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(
	FVehicleSceneOperationEvent,
	FName,
	SceneId,
	EVehicleSceneOperationResult,
	Result,
	const FString&,
	Message);

/**
 * Persistent scene orchestration layer.
 *
 * Scene and vehicle definitions are data-driven. This subsystem never branches
 * on a concrete SXX or VXX ID.
 */
UCLASS(Config = Game)
class VEHICLESIM_API UVehicleSceneManagerSubsystem
	: public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	UPROPERTY(EditAnywhere, Config, Category = "Vehicle Scene Manager")
	FSoftObjectPath RegistryAssetPath;

	UPROPERTY(BlueprintAssignable, Category = "Vehicle Scene Manager|Events")
	FVehicleSceneOperationEvent OnSceneOperation;

	UFUNCTION(BlueprintCallable, Category = "Vehicle Scene Manager")
	void SetRegistry(UVehicleSceneRegistryDataAsset* InRegistry);

	UFUNCTION(BlueprintPure, Category = "Vehicle Scene Manager")
	UVehicleSceneRegistryDataAsset* GetRegistry() const;

	/** Opens the registered level and spawns vehicles after the map is ready. */
	UFUNCTION(BlueprintCallable, Category = "Vehicle Scene Manager")
	EVehicleSceneOperationResult LoadScene(
		FName SceneId,
		const TArray<FName>& VehicleIds,
		FString& OutMessage);

	/** Spawns a registered scene that is already the active world. */
	UFUNCTION(BlueprintCallable, Category = "Vehicle Scene Manager")
	EVehicleSceneOperationResult ActivateSceneInCurrentWorld(
		FName SceneId,
		const TArray<FName>& VehicleIds,
		FString& OutMessage);

	UFUNCTION(BlueprintCallable, Category = "Vehicle Scene Manager")
	EVehicleSceneOperationResult SwitchScene(
		FName SceneId,
		const TArray<FName>& VehicleIds,
		FString& OutMessage);

	UFUNCTION(BlueprintCallable, Category = "Vehicle Scene Manager")
	EVehicleSceneOperationResult ResetScene(FString& OutMessage);

	UFUNCTION(BlueprintCallable, Category = "Vehicle Scene Manager")
	EVehicleSceneOperationResult ResetVehicles(FString& OutMessage);

	UFUNCTION(BlueprintPure, Category = "Vehicle Scene Manager")
	FName GetCurrentSceneId() const;

	UFUNCTION(BlueprintPure, Category = "Vehicle Scene Manager")
	TArray<AVehicleActor*> GetSpawnedVehicles() const;

private:
	EVehicleSceneOperationResult ResolveScene(
		FName SceneId,
		USceneProfileDataAsset*& OutScene,
		FString& OutMessage) const;

	EVehicleSceneOperationResult SpawnSceneVehicles(
		USceneProfileDataAsset* Scene,
		const TArray<FName>& VehicleIds,
		UWorld* World,
		FString& OutMessage);

	void RefreshRuntimeStaticCollision(
		UWorld* World,
		const FVector* PreferredGroundLocation) const;

	void ClearSpawnedVehicles();

	EVehicleSceneOperationResult Report(
		FName SceneId,
		EVehicleSceneOperationResult Result,
		const FString& Message);

	void HandlePostLoadMap(UWorld* LoadedWorld);

	UPROPERTY(Transient)
	TObjectPtr<UVehicleSceneRegistryDataAsset> Registry;

	UPROPERTY(Transient)
	TArray<TObjectPtr<AVehicleActor>> SpawnedVehicles;

	FName CurrentSceneId;
	TArray<FName> CurrentVehicleIds;
	TMap<TWeakObjectPtr<AVehicleActor>, FTransform> SpawnTransforms;

	FName PendingSceneId;
	TArray<FName> PendingVehicleIds;
	FDelegateHandle PostLoadMapHandle;
};
