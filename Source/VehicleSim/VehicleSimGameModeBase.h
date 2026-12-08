// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "VehicleSimGameModeBase.generated.h"

UCLASS()
class VEHICLESIM_API AVehicleSimGameModeBase : public AGameModeBase
{
	GENERATED_BODY()

public:
	AVehicleSimGameModeBase();

protected:
	virtual void BeginPlay() override;

private:
	void ShowPhysicsPanel();

	UPROPERTY(Transient)
	TObjectPtr<class UVehiclePhysicsPanelWidget> PhysicsPanel;

	FTimerHandle PhysicsPanelTimer;
};

