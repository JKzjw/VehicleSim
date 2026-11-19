#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Core/Types/VehicleTypes.h"
#include "SceneProfileDataAsset.generated.h"

class UTexture2D;
class UWorld;

UCLASS(BlueprintType)
class VEHICLESIM_API USceneProfileDataAsset : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	FName SceneId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	EVehicleSceneType SceneType = EVehicleSceneType::Indoor;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	FName Owner = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	TSoftObjectPtr<UWorld> Level;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	TSoftObjectPtr<UTexture2D> Thumbnail;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	FName DefaultSpawnTag = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	FName LightingProfile = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	FName CollisionProfile = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	bool bEnabled = true;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	EVehicleAssetStatus Status = EVehicleAssetStatus::Draft;
};

