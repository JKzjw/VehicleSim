#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "VehicleSceneRegistryDataAsset.generated.h"

class USceneProfileDataAsset;
class UVehicleProfileDataAsset;

UCLASS(BlueprintType)
class VEHICLESIM_API UVehicleSceneRegistryDataAsset : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Registry")
	TArray<TSoftObjectPtr<UVehicleProfileDataAsset>> VehicleProfiles;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Registry")
	TArray<TSoftObjectPtr<USceneProfileDataAsset>> SceneProfiles;

	UFUNCTION(BlueprintCallable, Category = "Registry")
	UVehicleProfileDataAsset* FindVehicleProfile(
		FName AssetId,
		FString& OutError);

	UFUNCTION(BlueprintCallable, Category = "Registry")
	USceneProfileDataAsset* FindSceneProfile(
		FName SceneId,
		FString& OutError);

	UFUNCTION(BlueprintCallable, Category = "Registry")
	bool ValidateRegistry(TArray<FString>& OutErrors) const;
};
