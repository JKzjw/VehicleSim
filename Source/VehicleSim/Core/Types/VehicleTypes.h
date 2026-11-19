#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "VehicleTypes.generated.h"

class AActor;
class UPrimaryDataAsset;
class UStaticMesh;
class UTexture2D;
class UWorld;

UENUM(BlueprintType)
enum class EVehiclePartId : uint8
{
	Body UMETA(DisplayName = "body"),
	DoorFl UMETA(DisplayName = "door_fl"),
	DoorFr UMETA(DisplayName = "door_fr"),
	DoorRl UMETA(DisplayName = "door_rl"),
	DoorRr UMETA(DisplayName = "door_rr"),
	Hood UMETA(DisplayName = "hood"),
	Trunk UMETA(DisplayName = "trunk"),
	WheelFl UMETA(DisplayName = "wheel_fl"),
	WheelFr UMETA(DisplayName = "wheel_fr"),
	WheelRl UMETA(DisplayName = "wheel_rl"),
	WheelRr UMETA(DisplayName = "wheel_rr"),
	SteeringWheel UMETA(DisplayName = "steering_wheel")
};

UENUM(BlueprintType)
enum class EVehiclePartMotionType : uint8
{
	Static,
	Hinge,
	Slider,
	SteerSpin,
	Spin,
	Rotate
};

UENUM(BlueprintType)
enum class EVehicleMotionAxis : uint8
{
	X,
	Y,
	Z
};

UENUM(BlueprintType)
enum class EVehicleSceneType : uint8
{
	Indoor,
	Outdoor
};

UENUM(BlueprintType)
enum class EVehicleAssetStatus : uint8
{
	Draft,
	PendingReview,
	Pass,
	Blocked
};

USTRUCT(BlueprintType)
struct FVehiclePartDefinition
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Part")
	EVehiclePartId PartId = EVehiclePartId::Body;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Part")
	FName ComponentName = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Part")
	EVehiclePartMotionType MotionType = EVehiclePartMotionType::Static;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Part")
	EVehicleMotionAxis MotionAxis = EVehicleMotionAxis::Z;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Part", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float DefaultTarget = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Part")
	float MaxAngleDegrees = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Part")
	bool bEnabled = true;
};

USTRUCT(BlueprintType)
struct FVehicleTelemetry
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry")
	float SpeedKmh = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry")
	float EngineRpm = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float Throttle = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float Brake = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry", meta = (ClampMin = "-1.0", ClampMax = "1.0"))
	float Steering = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry")
	int32 Gear = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry")
	float MassKg = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry")
	float CurrentFriction = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry")
	float LastImpactSpeedKmh = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry")
	float LastImpactImpulse = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry")
	TObjectPtr<AActor> LastImpactObject = nullptr;

	UPROPERTY(BlueprintReadOnly, Category = "Vehicle Telemetry")
	FString LastImpactObjectName;
};

USTRUCT(BlueprintType)
struct FVehicleCatalogRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Catalog")
	FName AssetId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Catalog")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Catalog")
	FName VehicleClass = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Catalog")
	FName Owner = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Catalog")
	TSoftClassPtr<AActor> VehicleBlueprint;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Catalog")
	TSoftObjectPtr<UStaticMesh> BodyMesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Catalog")
	TSoftObjectPtr<UTexture2D> Thumbnail;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Catalog")
	TSoftObjectPtr<UPrimaryDataAsset> PhysicsProfile;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Catalog")
	bool bEnabled = true;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicle Catalog")
	EVehicleAssetStatus Status = EVehicleAssetStatus::Draft;
};

USTRUCT(BlueprintType)
struct FSceneCatalogRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene Catalog")
	FName SceneId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene Catalog")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene Catalog")
	EVehicleSceneType SceneType = EVehicleSceneType::Indoor;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene Catalog")
	FName Owner = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene Catalog")
	TSoftObjectPtr<UWorld> Level;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene Catalog")
	FName DefaultSpawnTag = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene Catalog")
	FName LightingProfile = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene Catalog")
	FName CollisionProfile = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene Catalog")
	bool bEnabled = true;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene Catalog")
	EVehicleAssetStatus Status = EVehicleAssetStatus::Draft;
};

namespace VehicleData
{
	FName PartIdToName(EVehiclePartId PartId);
	EVehiclePartId PartIdFromName(FName PartName);
	bool IsPartTargetValid(float Target);
	bool IsDriveInputValid(float Throttle, float Brake, float Steering);
}

