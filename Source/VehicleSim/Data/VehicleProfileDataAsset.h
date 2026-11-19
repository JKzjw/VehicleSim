#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Core/Types/VehicleTypes.h"
#include "VehicleProfileDataAsset.generated.h"

class AActor;
class UPrimaryDataAsset;
class UStaticMesh;
class UTexture2D;

UCLASS(BlueprintType)
class VEHICLESIM_API UVehicleProfileDataAsset : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle")
	FName AssetId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle")
	FName VehicleClass = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle")
	FName Owner = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle")
	TSoftClassPtr<AActor> VehicleBlueprint;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle")
	TSoftObjectPtr<UStaticMesh> BodyMesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle")
	TSoftObjectPtr<UTexture2D> Thumbnail;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle")
	TSoftObjectPtr<UPrimaryDataAsset> PhysicsProfile;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle")
	TArray<FVehiclePartDefinition> Parts;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle")
	bool bEnabled = true;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle")
	EVehicleAssetStatus Status = EVehicleAssetStatus::Draft;
};

