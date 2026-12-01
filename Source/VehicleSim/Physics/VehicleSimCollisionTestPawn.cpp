#include "Physics/VehicleSimCollisionTestPawn.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

AVehicleSimCollisionTestPawn::AVehicleSimCollisionTestPawn()
{
	PrimaryActorTick.bCanEverTick = true;

	PhysicsBody = CreateDefaultSubobject<UBoxComponent>(TEXT("PhysicsBody"));
	SetRootComponent(PhysicsBody);
	PhysicsBody->SetBoxExtent(FVector(305.0f, 123.0f, 112.5f));
	PhysicsBody->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	PhysicsBody->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	PhysicsBody->SetSimulatePhysics(true);
	PhysicsBody->SetEnableGravity(false);
	PhysicsBody->SetNotifyRigidBodyCollision(true);
	PhysicsBody->SetLinearDamping(0.25f);
	PhysicsBody->SetAngularDamping(6.0f);
	PhysicsBody->SetMassOverrideInKg(NAME_None, 2400.0f, true);

	CollisionPreview = CreateDefaultSubobject<UStaticMeshComponent>(
		TEXT("CollisionPreview"));
	CollisionPreview->SetupAttachment(PhysicsBody);
	CollisionPreview->SetRelativeLocation(FVector(0.0f, 0.0f, -112.5f));
	CollisionPreview->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	CollisionPreview->SetGenerateOverlapEvents(false);
	CollisionPreview->SetCastShadow(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CollisionMesh(
		TEXT("/Game/VehicleSim/Art/Vehicles/V04_Pickup/Collision/"
			 "SM_V04_Collision.SM_V04_Collision"));
	if (CollisionMesh.Succeeded())
	{
		CollisionPreview->SetStaticMesh(CollisionMesh.Object);
	}
}

void AVehicleSimCollisionTestPawn::BeginPlay()
{
	Super::BeginPlay();
	InitialTransform = GetActorTransform();
	PhysicsBody->OnComponentHit.AddDynamic(
		this, &AVehicleSimCollisionTestPawn::HandleHit);
}

void AVehicleSimCollisionTestPawn::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (!PhysicsBody->IsSimulatingPhysics())
	{
		return;
	}

	if (bVisualizationEnabled)
	{
		DrawDebugBox(
			GetWorld(),
			PhysicsBody->GetComponentLocation(),
			PhysicsBody->GetScaledBoxExtent(),
			PhysicsBody->GetComponentQuat(),
			DebugColor,
			false,
			0.0f,
			0,
			8.0f);
	}

	const float ThrottleForce = ThrottleInput * 24000.0f;
	if (ThrottleForce > 0.0f)
	{
		PhysicsBody->AddForce(GetActorForwardVector() * ThrottleForce);
	}

	if (BrakeInput > 0.0f)
	{
		const FVector Velocity = PhysicsBody->GetPhysicsLinearVelocity();
		PhysicsBody->AddForce(-Velocity * BrakeInput * 900.0f);
	}

	if (FMath::Abs(SteeringInput) > KINDA_SMALL_NUMBER)
	{
		const float SpeedScale = FMath::Clamp(
			PhysicsBody->GetPhysicsLinearVelocity().Size() / 600.0f,
			0.0f,
			1.0f);
		PhysicsBody->AddTorqueInDegrees(
			FVector(0.0f, 0.0f, SteeringInput * SpeedScale * 180000.0f),
			NAME_None,
			true);
	}
}

void AVehicleSimCollisionTestPawn::SetDriveInput_Implementation(
	float Throttle,
	float Brake,
	float Steering,
	bool bHandbrake)
{
	ThrottleInput = FMath::Clamp(Throttle, 0.0f, 1.0f);
	BrakeInput = FMath::Clamp(Brake, 0.0f, 1.0f);
	SteeringInput = FMath::Clamp(Steering, -1.0f, 1.0f);
	if (bHandbrake)
	{
		PhysicsBody->SetPhysicsLinearVelocity(FVector::ZeroVector);
		PhysicsBody->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	}
}

void AVehicleSimCollisionTestPawn::SetPartTarget_Implementation(
	EVehiclePartId PartId,
	float Target,
	bool bSnap)
{
}

void AVehicleSimCollisionTestPawn::SetPartLocked_Implementation(
	EVehiclePartId PartId,
	bool bLocked)
{
}

void AVehicleSimCollisionTestPawn::ResetVehicle_Implementation(
	const FTransform& WorldTransform)
{
	ThrottleInput = 0.0f;
	BrakeInput = 0.0f;
	SteeringInput = 0.0f;
	SetActorTransform(
		WorldTransform,
		false,
		nullptr,
		ETeleportType::TeleportPhysics);
	PhysicsBody->SetPhysicsLinearVelocity(FVector::ZeroVector);
	PhysicsBody->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	IVehicleControlInterface::Execute_OnVehicleReset(this);
}

void AVehicleSimCollisionTestPawn::SetPhysicsParameter_Implementation(
	FName ParameterId,
	float Value)
{
	if (ParameterId == TEXT("mass") && Value > 1.0f)
	{
		PhysicsBody->SetMassOverrideInKg(NAME_None, Value, true);
	}
	else if (ParameterId == TEXT("linear_damping"))
	{
		PhysicsBody->SetLinearDamping(FMath::Max(0.0f, Value));
	}

	IVehicleControlInterface::Execute_OnPhysicsParameterChanged(
		this,
		ParameterId,
		Value);
}

FVehicleTelemetry AVehicleSimCollisionTestPawn::GetVehicleTelemetry_Implementation()
{
	FVehicleTelemetry Telemetry;
	Telemetry.SpeedKmh = PhysicsBody->GetPhysicsLinearVelocity().Size() * 0.036f;
	Telemetry.Throttle = ThrottleInput;
	Telemetry.Brake = BrakeInput;
	Telemetry.Steering = SteeringInput;
	Telemetry.MassKg = PhysicsBody->GetMass();
	Telemetry.LastImpactSpeedKmh = LastImpactSpeedKmh;
	Telemetry.LastImpactImpulse = LastImpactImpulse;
	Telemetry.LastImpactObject = LastImpactObject;
	Telemetry.LastImpactObjectName = IsValid(LastImpactObject)
		? LastImpactObject->GetName()
		: FString();
	return Telemetry;
}

void AVehicleSimCollisionTestPawn::SetInitialTransform(
	const FTransform& InTransform)
{
	InitialTransform = InTransform;
}

void AVehicleSimCollisionTestPawn::SetPhysicsVelocity(const FVector& Velocity)
{
	PhysicsBody->SetPhysicsLinearVelocity(Velocity);
}

void AVehicleSimCollisionTestPawn::SetVisualizationEnabled(
	const FColor& InDebugColor)
{
	DebugColor = InDebugColor;
	bVisualizationEnabled = true;
}

FVector AVehicleSimCollisionTestPawn::GetPhysicsVelocity() const
{
	return PhysicsBody->GetPhysicsLinearVelocity();
}

void AVehicleSimCollisionTestPawn::HandleHit(
	UPrimitiveComponent* HitComponent,
	AActor* OtherActor,
	UPrimitiveComponent* OtherComponent,
	FVector NormalImpulse,
	const FHitResult& Hit)
{
	LastImpactObject = OtherActor;
	LastImpactImpulse = NormalImpulse.Size();
	LastImpactSpeedKmh = GetPhysicsVelocity().Size() * 0.036f;
	IVehicleControlInterface::Execute_OnVehicleImpact(
		this,
		OtherActor,
		LastImpactSpeedKmh,
		LastImpactImpulse,
		Hit.ImpactPoint);
}
