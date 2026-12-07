#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VehicleSimS03CollisionRunner.generated.h"

class AVehicleSimCollisionTestPawn;

UCLASS()
class VEHICLESIM_API AVehicleSimS03CollisionRunner : public AActor
{
	GENERATED_BODY()

public:
	AVehicleSimS03CollisionRunner();

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void HandleVehicleAHit(
		UPrimitiveComponent* HitComponent,
		AActor* OtherActor,
		UPrimitiveComponent* OtherComponent,
		FVector NormalImpulse,
		const FHitResult& Hit);

	UFUNCTION()
	void HandleVehicleBHit(
		UPrimitiveComponent* HitComponent,
		AActor* OtherActor,
		UPrimitiveComponent* OtherComponent,
		FVector NormalImpulse,
		const FHitResult& Hit);

	void FinishAcceptance();
	void RequestAcceptanceExit();

	UPROPERTY()
	TObjectPtr<AVehicleSimCollisionTestPawn> VehicleA;

	UPROPERTY()
	TObjectPtr<AVehicleSimCollisionTestPawn> VehicleB;

	FTransform InitialA;
	FTransform InitialB;
	FTimerHandle AcceptanceTimer;
	FTimerHandle ExitTimer;
	int32 CollisionEvents = 0;
	int32 PendingExitStatus = 0;
	bool bVisualizationMode = false;
	bool bImpactScreenshotRequested = false;
};
