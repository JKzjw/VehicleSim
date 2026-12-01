// Copyright Epic Games, Inc. All Rights Reserved.

#include "VehicleSimGameModeBase.h"

#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Verification/VehicleSimS03CollisionRunner.h"

void AVehicleSimGameModeBase::BeginPlay()
{
	Super::BeginPlay();

	const TCHAR* CommandLine = FCommandLine::Get();
	if (FParse::Param(CommandLine, TEXT("RunS03CollisionAcceptance"))
		|| FParse::Param(CommandLine, TEXT("VisualizeS03CollisionAcceptance")))
	{
		GetWorld()->SpawnActor<AVehicleSimS03CollisionRunner>();
	}
}
