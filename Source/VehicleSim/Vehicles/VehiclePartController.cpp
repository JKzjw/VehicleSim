#include "Vehicles/VehiclePartController.h"

#include "Components/SceneComponent.h"
#include "GameFramework/Actor.h"

DEFINE_LOG_CATEGORY_STATIC(LogVehiclePartController, Log, All);

UVehiclePartController::UVehiclePartController()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void UVehiclePartController::BeginPlay()
{
	Super::BeginPlay();

	SetComponentTickEnabled(false);
	for (const FVehiclePartRuntimeState& State : RuntimeStates)
	{
		if (State.PivotComponent.IsValid() && UsesNormalizedTarget(State.Definition.MotionType))
		{
			SetComponentTickEnabled(true);
			break;
		}
	}
}

void UVehiclePartController::InitializeParts(
	const TArray<FVehiclePartDefinition>& InDefinitions)
{
	RuntimeStates.Reset();

	AActor* Owner = GetOwner();
	if (!Owner)
	{
		UE_LOG(LogVehiclePartController, Error,
			TEXT("Cannot initialize vehicle parts without an owning actor."));
		return;
	}

	bool bHasInterpolatedPart = false;
	for (const FVehiclePartDefinition& Definition : InDefinitions)
	{
		USceneComponent* Pivot = ResolvePivotForPart(Definition.PartId);
		USceneComponent* Mesh = FindSceneComponentByName(ResolveMeshName(Definition));

		FVehiclePartRuntimeState State;
		State.Definition = Definition;
		State.PivotComponent = Pivot;
		State.MeshComponent = Mesh;
		State.CurrentValue = FMath::Clamp(Definition.DefaultTarget, 0.0f, 1.0f);
		State.TargetValue = State.CurrentValue;

		if (Pivot)
		{
			State.RestTransform = Pivot->GetRelativeTransform();
		}
		else if (Definition.bEnabled)
		{
			UE_LOG(LogVehiclePartController, Warning,
				TEXT("Part %s has no fixed pivot component in actor %s."),
				*UEnum::GetValueAsString(Definition.PartId),
				*Owner->GetName());
		}

		if (!Mesh && Definition.bEnabled)
		{
			UE_LOG(LogVehiclePartController, Warning,
				TEXT("Part %s has no mesh component named %s in actor %s."),
				*UEnum::GetValueAsString(Definition.PartId),
				*ResolveMeshName(Definition).ToString(),
				*Owner->GetName());
		}

		bHasInterpolatedPart |= Pivot && UsesNormalizedTarget(Definition.MotionType);
		RuntimeStates.Add(State);
	}

	for (FVehiclePartRuntimeState& State : RuntimeStates)
	{
		ApplyPartTransform(State);
	}

	SetComponentTickEnabled(bHasInterpolatedPart);
}

bool UVehiclePartController::SetPartTarget(
	EVehiclePartId PartId,
	float Target,
	bool bSnap)
{
	const int32 PartIndex = FindPartIndex(PartId);
	if (PartIndex == INDEX_NONE)
	{
		return false;
	}

	FVehiclePartRuntimeState& State = RuntimeStates[PartIndex];
	if (!State.Definition.bEnabled ||
		!State.PivotComponent.IsValid() ||
		!UsesNormalizedTarget(State.Definition.MotionType) ||
		State.bLocked)
	{
		return false;
	}

	const float ClampedTarget = FMath::Clamp(Target, 0.0f, 1.0f);
	State.TargetValue = ClampedTarget;

	if (bSnap || InterpolationSpeed <= KINDA_SMALL_NUMBER)
	{
		State.CurrentValue = ClampedTarget;
		ApplyPartTransform(State);
		BroadcastPartChanged(State);
	}

	return true;
}

bool UVehiclePartController::SetPartLocked(
	EVehiclePartId PartId,
	bool bLocked)
{
	const int32 PartIndex = FindPartIndex(PartId);
	if (PartIndex == INDEX_NONE)
	{
		return false;
	}

	RuntimeStates[PartIndex].bLocked = bLocked;
	return true;
}

void UVehiclePartController::SnapAllParts()
{
	for (FVehiclePartRuntimeState& State : RuntimeStates)
	{
		if (!State.PivotComponent.IsValid() ||
			!UsesNormalizedTarget(State.Definition.MotionType))
		{
			continue;
		}

		State.CurrentValue = State.TargetValue;
		ApplyPartTransform(State);
		BroadcastPartChanged(State);
	}
}

void UVehiclePartController::ResetAllParts()
{
	for (FVehiclePartRuntimeState& State : RuntimeStates)
	{
		State.bLocked = false;
		State.CurrentValue =
			FMath::Clamp(State.Definition.DefaultTarget, 0.0f, 1.0f);
		State.TargetValue = State.CurrentValue;

		if (USceneComponent* Pivot = State.PivotComponent.Get())
		{
			Pivot->SetRelativeTransform(State.RestTransform);
			ApplyPartTransform(State);
		}

		BroadcastPartChanged(State);
	}
}

float UVehiclePartController::GetPartCurrentValue(EVehiclePartId PartId) const
{
	const int32 PartIndex = FindPartIndex(PartId);
	return PartIndex == INDEX_NONE
		? 0.0f
		: RuntimeStates[PartIndex].CurrentValue;
}

float UVehiclePartController::GetPartTargetValue(EVehiclePartId PartId) const
{
	const int32 PartIndex = FindPartIndex(PartId);
	return PartIndex == INDEX_NONE
		? 0.0f
		: RuntimeStates[PartIndex].TargetValue;
}

bool UVehiclePartController::IsPartLocked(EVehiclePartId PartId) const
{
	const int32 PartIndex = FindPartIndex(PartId);
	return PartIndex != INDEX_NONE && RuntimeStates[PartIndex].bLocked;
}

bool UVehiclePartController::HasPart(EVehiclePartId PartId) const
{
	return FindPartIndex(PartId) != INDEX_NONE;
}

void UVehiclePartController::TickComponent(
	float DeltaTime,
	ELevelTick TickType,
	FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	for (FVehiclePartRuntimeState& State : RuntimeStates)
	{
		if (State.bLocked ||
			!State.PivotComponent.IsValid() ||
			!UsesNormalizedTarget(State.Definition.MotionType) ||
			FMath::IsNearlyEqual(
				State.CurrentValue,
				State.TargetValue,
				KINDA_SMALL_NUMBER))
		{
			continue;
		}

		const float PreviousValue = State.CurrentValue;
		if (InterpolationSpeed <= KINDA_SMALL_NUMBER)
		{
			State.CurrentValue = State.TargetValue;
		}
		else
		{
			State.CurrentValue = FMath::FInterpTo(
				State.CurrentValue,
				State.TargetValue,
				DeltaTime,
				InterpolationSpeed);
		}

		if (!FMath::IsNearlyEqual(
			PreviousValue,
			State.CurrentValue,
			KINDA_SMALL_NUMBER))
		{
			ApplyPartTransform(State);
			if (FMath::IsNearlyEqual(
				State.CurrentValue,
				State.TargetValue,
				KINDA_SMALL_NUMBER))
			{
				State.CurrentValue = State.TargetValue;
				BroadcastPartChanged(State);
			}
		}
	}
}

USceneComponent* UVehiclePartController::FindSceneComponentByName(
	FName ComponentName) const
{
	const AActor* Owner = GetOwner();
	if (!Owner || ComponentName.IsNone())
	{
		return nullptr;
	}

	TArray<USceneComponent*> Components;
	Owner->GetComponents<USceneComponent>(Components);
	for (USceneComponent* Component : Components)
	{
		if (Component && Component->GetFName() == ComponentName)
		{
			return Component;
		}
	}

	return nullptr;
}

USceneComponent* UVehiclePartController::ResolvePivotForPart(
	EVehiclePartId PartId) const
{
	FName PivotName = NAME_None;
	switch (PartId)
	{
	case EVehiclePartId::Body:
		PivotName = TEXT("Body");
		break;
	case EVehiclePartId::DoorFl:
		PivotName = TEXT("Hinge_Door_FL");
		break;
	case EVehiclePartId::DoorFr:
		PivotName = TEXT("Hinge_Door_FR");
		break;
	case EVehiclePartId::DoorRl:
		PivotName = TEXT("Hinge_Door_RL");
		break;
	case EVehiclePartId::DoorRr:
		PivotName = TEXT("Hinge_Door_RR");
		break;
	case EVehiclePartId::Hood:
		PivotName = TEXT("Hinge_Hood");
		break;
	case EVehiclePartId::Trunk:
		PivotName = TEXT("Hinge_Trunk");
		break;
	case EVehiclePartId::WheelFl:
		PivotName = TEXT("WheelFL_Spin");
		break;
	case EVehiclePartId::WheelFr:
		PivotName = TEXT("WheelFR_Spin");
		break;
	case EVehiclePartId::WheelRl:
		PivotName = TEXT("WheelRL_Spin");
		break;
	case EVehiclePartId::WheelRr:
		PivotName = TEXT("WheelRR_Spin");
		break;
	case EVehiclePartId::SteeringWheel:
		PivotName = TEXT("SteeringWheelPivot");
		break;
	default:
		break;
	}

	return FindSceneComponentByName(PivotName);
}

FName UVehiclePartController::ResolveMeshName(
	const FVehiclePartDefinition& Definition) const
{
	if (!Definition.ComponentName.IsNone())
	{
		return Definition.ComponentName;
	}

	switch (Definition.PartId)
	{
	case EVehiclePartId::Body:
		return TEXT("Body");
	case EVehiclePartId::DoorFl:
		return TEXT("Door_FL");
	case EVehiclePartId::DoorFr:
		return TEXT("Door_FR");
	case EVehiclePartId::DoorRl:
		return TEXT("Door_RL");
	case EVehiclePartId::DoorRr:
		return TEXT("Door_RR");
	case EVehiclePartId::Hood:
		return TEXT("Hood");
	case EVehiclePartId::Trunk:
		return TEXT("Trunk");
	case EVehiclePartId::WheelFl:
		return TEXT("Wheel_FL");
	case EVehiclePartId::WheelFr:
		return TEXT("Wheel_FR");
	case EVehiclePartId::WheelRl:
		return TEXT("Wheel_RL");
	case EVehiclePartId::WheelRr:
		return TEXT("Wheel_RR");
	case EVehiclePartId::SteeringWheel:
		return TEXT("SteeringWheel");
	default:
		return NAME_None;
	}
}

void UVehiclePartController::ApplyPartTransform(
	FVehiclePartRuntimeState& State)
{
	USceneComponent* Pivot = State.PivotComponent.Get();
	if (!Pivot)
	{
		return;
	}

	const FVector Axis = AxisToVector(State.Definition.MotionAxis);
	FTransform Result = State.RestTransform;

	switch (State.Definition.MotionType)
	{
	case EVehiclePartMotionType::Hinge:
	case EVehiclePartMotionType::Rotate:
	{
		const float AngleDegrees =
			State.Definition.MaxAngleDegrees
			* State.CurrentValue;
		const FQuat DeltaRotation(
			Axis,
			FMath::DegreesToRadians(AngleDegrees));
		Result.SetRotation(
			(DeltaRotation * State.RestTransform.GetRotation()).GetNormalized());
		break;
	}
	case EVehiclePartMotionType::Slider:
	{
		const FVector Offset =
			Axis * State.Definition.MaxAngleDegrees * State.CurrentValue;
		Result.SetLocation(State.RestTransform.GetLocation() + Offset);
		break;
	}
	case EVehiclePartMotionType::Static:
	case EVehiclePartMotionType::SteerSpin:
	case EVehiclePartMotionType::Spin:
	default:
		break;
	}

	Pivot->SetRelativeTransform(Result);
}

void UVehiclePartController::BroadcastPartChanged(
	const FVehiclePartRuntimeState& State)
{
	OnPartChanged.Broadcast(State.Definition.PartId, State.CurrentValue);
}

bool UVehiclePartController::UsesNormalizedTarget(
	EVehiclePartMotionType MotionType) const
{
	return MotionType == EVehiclePartMotionType::Hinge ||
		MotionType == EVehiclePartMotionType::Slider ||
		MotionType == EVehiclePartMotionType::Rotate;
}

FVector UVehiclePartController::AxisToVector(EVehicleMotionAxis Axis) const
{
	switch (Axis)
	{
	case EVehicleMotionAxis::X:
		return FVector::ForwardVector;
	case EVehicleMotionAxis::Y:
		return FVector::RightVector;
	case EVehicleMotionAxis::Z:
	default:
		return FVector::UpVector;
	}
}

int32 UVehiclePartController::FindPartIndex(EVehiclePartId PartId) const
{
	for (int32 Index = 0; Index < RuntimeStates.Num(); ++Index)
	{
		if (RuntimeStates[Index].Definition.PartId == PartId)
		{
			return Index;
		}
	}

	return INDEX_NONE;
}
