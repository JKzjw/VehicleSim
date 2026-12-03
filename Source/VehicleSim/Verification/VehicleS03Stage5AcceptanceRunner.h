#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VehicleS03Stage5AcceptanceRunner.generated.h"

UCLASS()
class VEHICLESIM_API AVehicleS03Stage5AcceptanceRunner : public AActor
{
	GENERATED_BODY()

public:
	AVehicleS03Stage5AcceptanceRunner();

protected:
	virtual void BeginPlay() override;

private:
	void RunAcceptance();
};
