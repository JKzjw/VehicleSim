#include "Core/Types/VehicleTypes.h"

FName VehicleData::PartIdToName(EVehiclePartId PartId)
{
	switch (PartId)
	{
	case EVehiclePartId::Body: return FName(TEXT("body"));
	case EVehiclePartId::DoorFl: return FName(TEXT("door_fl"));
	case EVehiclePartId::DoorFr: return FName(TEXT("door_fr"));
	case EVehiclePartId::DoorRl: return FName(TEXT("door_rl"));
	case EVehiclePartId::DoorRr: return FName(TEXT("door_rr"));
	case EVehiclePartId::Hood: return FName(TEXT("hood"));
	case EVehiclePartId::Trunk: return FName(TEXT("trunk"));
	case EVehiclePartId::WheelFl: return FName(TEXT("wheel_fl"));
	case EVehiclePartId::WheelFr: return FName(TEXT("wheel_fr"));
	case EVehiclePartId::WheelRl: return FName(TEXT("wheel_rl"));
	case EVehiclePartId::WheelRr: return FName(TEXT("wheel_rr"));
	case EVehiclePartId::SteeringWheel: return FName(TEXT("steering_wheel"));
	default: return NAME_None;
	}
}

EVehiclePartId VehicleData::PartIdFromName(FName PartName)
{
	if (PartName == TEXT("door_fl")) return EVehiclePartId::DoorFl;
	if (PartName == TEXT("door_fr")) return EVehiclePartId::DoorFr;
	if (PartName == TEXT("door_rl")) return EVehiclePartId::DoorRl;
	if (PartName == TEXT("door_rr")) return EVehiclePartId::DoorRr;
	if (PartName == TEXT("hood")) return EVehiclePartId::Hood;
	if (PartName == TEXT("trunk")) return EVehiclePartId::Trunk;
	if (PartName == TEXT("wheel_fl")) return EVehiclePartId::WheelFl;
	if (PartName == TEXT("wheel_fr")) return EVehiclePartId::WheelFr;
	if (PartName == TEXT("wheel_rl")) return EVehiclePartId::WheelRl;
	if (PartName == TEXT("wheel_rr")) return EVehiclePartId::WheelRr;
	if (PartName == TEXT("steering_wheel")) return EVehiclePartId::SteeringWheel;
	return EVehiclePartId::Body;
}

bool VehicleData::IsPartTargetValid(float Target)
{
	return Target >= 0.0f && Target <= 1.0f;
}

bool VehicleData::IsDriveInputValid(float Throttle, float Brake, float Steering)
{
	return Throttle >= 0.0f && Throttle <= 1.0f
		&& Brake >= 0.0f && Brake <= 1.0f
		&& Steering >= -1.0f && Steering <= 1.0f;
}

