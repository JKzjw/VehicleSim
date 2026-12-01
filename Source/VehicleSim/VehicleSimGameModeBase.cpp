// Copyright Epic Games, Inc. All Rights Reserved.

#include "VehicleSimGameModeBase.h"

#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Verification/VehicleSimS03CollisionRunner.h"

void AVehicleSimGameModeBase::BeginPlay()
{
	Super::BeginPlay();

	if (FParse::Param(
			FCommandLine::Get(),
			TEXT("RunS03CollisionAcceptance")))
	{
		GetWorld()->SpawnActor<AVehicleSimS03CollisionRunner>();
	}
}
