#include "Vehicles/VehicleActor.h"

#include "Components/ActorComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/Interfaces/VehiclePhysicsProviderInterface.h"
#include "Data/VehiclePhysicsProfileDataAsset.h"
#include "Data/VehicleProfileDataAsset.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodyInstance.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsEngine/BoxElem.h"
#include "PhysicsEngine/ConvexElem.h"
#include "UObject/ConstructorHelpers.h"
#include "Vehicles/VehicleChaosPhysicsComponent.h"
#include "Vehicles/VehiclePartController.h"

DEFINE_LOG_CATEGORY_STATIC(LogVehicleActor, Log, All);

namespace
{
	USceneComponent* AddSceneChild(
		AActor* Actor,
		FName ComponentName,
		USceneComponent* Parent)
	{
		USceneComponent* Component =
			Actor->CreateDefaultSubobject<USceneComponent>(ComponentName);
		Component->SetupAttachment(Parent);
		Component->SetMobility(EComponentMobility::Movable);
		return Component;
	}

	UStaticMeshComponent* AddMeshChild(
		AActor* Actor,
		FName ComponentName,
		USceneComponent* Parent)
	{
		UStaticMeshComponent* Component =
			Actor->CreateDefaultSubobject<UStaticMeshComponent>(ComponentName);
		Component->SetupAttachment(Parent);
		Component->SetMobility(EComponentMobility::Movable);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->SetGenerateOverlapEvents(false);
		return Component;
	}

	FVehiclePartDefinition MakePartDefinition(
		EVehiclePartId PartId,
		FName ComponentName,
		EVehiclePartMotionType MotionType,
		EVehicleMotionAxis MotionAxis,
		float MaxAngleDegrees)
	{
		FVehiclePartDefinition Definition;
		Definition.PartId = PartId;
		Definition.ComponentName = ComponentName;
		Definition.MotionType = MotionType;
		Definition.MotionAxis = MotionAxis;
		Definition.DefaultTarget = 0.0f;
		Definition.MaxAngleDegrees = MaxAngleDegrees;
		Definition.bEnabled = true;
		return Definition;
	}
}

AVehicleActor::AVehicleActor()
{
	PrimaryActorTick.bCanEverTick = true;

	VehicleRoot = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("VehicleRoot"));
	VehicleRoot->SetMobility(EComponentMobility::Movable);
	VehicleRoot->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	VehicleRoot->SetCollisionObjectType(ECC_Vehicle);
	VehicleRoot->SetCollisionResponseToAllChannels(ECR_Block);
	VehicleRoot->SetGenerateOverlapEvents(false);
	VehicleRoot->SetSimulatePhysics(true);
	VehicleRoot->SetEnableGravity(true);
	VehicleRoot->SetUseCCD(true);
	VehicleRoot->SetNotifyRigidBodyCollision(true);
	SetRootComponent(VehicleRoot);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> DefaultCollisionMesh(
		TEXT("/Game/VehicleSim/Data/Collision/SM_V04_PhysicsProxy.SM_V04_PhysicsProxy"));
	if (DefaultCollisionMesh.Succeeded())
	{
		VehicleRoot->SetStaticMesh(DefaultCollisionMesh.Object);
	}

	VisualRoot = AddSceneChild(this, TEXT("VisualRoot"), VehicleRoot);
	PhysicsRoot = AddSceneChild(this, TEXT("PhysicsRoot"), VehicleRoot);
	CameraRoot = AddSceneChild(this, TEXT("CameraRoot"), VehicleRoot);
	AudioRoot = AddSceneChild(this, TEXT("AudioRoot"), VehicleRoot);

	Body = AddMeshChild(this, TEXT("Body"), VisualRoot);

	Hinge_Door_FL = AddSceneChild(this, TEXT("Hinge_Door_FL"), VisualRoot);
	Door_FL = AddMeshChild(this, TEXT("Door_FL"), Hinge_Door_FL);
	Hinge_Door_FR = AddSceneChild(this, TEXT("Hinge_Door_FR"), VisualRoot);
	Door_FR = AddMeshChild(this, TEXT("Door_FR"), Hinge_Door_FR);
	Hinge_Door_RL = AddSceneChild(this, TEXT("Hinge_Door_RL"), VisualRoot);
	Door_RL = AddMeshChild(this, TEXT("Door_RL"), Hinge_Door_RL);
	Hinge_Door_RR = AddSceneChild(this, TEXT("Hinge_Door_RR"), VisualRoot);
	Door_RR = AddMeshChild(this, TEXT("Door_RR"), Hinge_Door_RR);

	Hinge_Hood = AddSceneChild(this, TEXT("Hinge_Hood"), VisualRoot);
	Hood = AddMeshChild(this, TEXT("Hood"), Hinge_Hood);
	Hinge_Trunk = AddSceneChild(this, TEXT("Hinge_Trunk"), VisualRoot);
	Trunk = AddMeshChild(this, TEXT("Trunk"), Hinge_Trunk);

	SteeringWheelPivot =
		AddSceneChild(this, TEXT("SteeringWheelPivot"), VisualRoot);
	SteeringWheel =
		AddMeshChild(this, TEXT("SteeringWheel"), SteeringWheelPivot);

	WheelFL_Steer = AddSceneChild(this, TEXT("WheelFL_Steer"), VisualRoot);
	WheelFL_Spin = AddSceneChild(this, TEXT("WheelFL_Spin"), WheelFL_Steer);
	Wheel_FL = AddMeshChild(this, TEXT("Wheel_FL"), WheelFL_Spin);

	WheelFR_Steer = AddSceneChild(this, TEXT("WheelFR_Steer"), VisualRoot);
	WheelFR_Spin = AddSceneChild(this, TEXT("WheelFR_Spin"), WheelFR_Steer);
	Wheel_FR = AddMeshChild(this, TEXT("Wheel_FR"), WheelFR_Spin);

	WheelRL_Spin = AddSceneChild(this, TEXT("WheelRL_Spin"), VisualRoot);
	Wheel_RL = AddMeshChild(this, TEXT("Wheel_RL"), WheelRL_Spin);
	WheelRR_Spin = AddSceneChild(this, TEXT("WheelRR_Spin"), VisualRoot);
	Wheel_RR = AddMeshChild(this, TEXT("Wheel_RR"), WheelRR_Spin);

	VehiclePartController =
		CreateDefaultSubobject<UVehiclePartController>(
			TEXT("VehiclePartController"));

	ChaosVehicleMovement =
		CreateDefaultSubobject<UVehicleChaosPhysicsComponent>(
			TEXT("ChaosVehicleMovement"));
}

void AVehicleActor::BeginPlay()
{
	Super::BeginPlay();
	if (VehicleRoot)
	{
		VehicleRoot->OnComponentHit.AddDynamic(
			this,
			&AVehicleActor::HandleRootHit);
	}
	GetWorld()->GetTimerManager().SetTimerForNextTick(
		this,
		&AVehicleActor::EnsureRootPhysicsState);
}

void AVehicleActor::PostInitializeComponents()
{
	Super::PostInitializeComponents();

	ConfigureChaosPhysics();
	RefreshVehiclePhysicsComponent();
	VehiclePartController->OnPartChanged.AddDynamic(
		this,
		&AVehicleActor::HandlePartChanged);
	CacheDriveRestTransforms();
	ResetDriveVisuals();
	RefreshPartBindings();

	TArray<FString> HierarchyErrors;
	if (!ValidateFixedHierarchy(HierarchyErrors))
	{
		for (const FString& Error : HierarchyErrors)
		{
			UE_LOG(LogVehicleActor, Error, TEXT("%s"), *Error);
		}
	}
}

void AVehicleActor::ConfigureChaosPhysics()
{
	if (!ChaosVehicleMovement)
	{
		return;
	}

	const UVehiclePhysicsProfileDataAsset* Profile = nullptr;
	if (VehicleProfile && !VehicleProfile->PhysicsProfile.IsNull())
	{
		Profile = Cast<UVehiclePhysicsProfileDataAsset>(
			VehicleProfile->PhysicsProfile.LoadSynchronous());
	}
	if (!Profile)
	{
		const FSoftObjectPath DefaultProfilePath(
			TEXT("/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V04.DA_VehiclePhysics_V04"));
		Profile = Cast<UVehiclePhysicsProfileDataAsset>(
			DefaultProfilePath.TryLoad());
	}
	if (Profile)
	{
		ChaosVehicleMovement->ApplyVehicleProfile(Profile);
		if (UStaticMesh* CollisionMesh = Profile->ChassisCollisionMesh.LoadSynchronous())
		{
			// The root starts without a mesh so its Chaos body must be rebuilt
			// after the profile supplies the simple-collision static mesh.
			VehicleRoot->SetSimulatePhysics(false);
			VehicleRoot->SetStaticMesh(CollisionMesh);
			VehicleRoot->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
			VehicleRoot->SetCollisionObjectType(ECC_Vehicle);
			VehicleRoot->SetCollisionResponseToAllChannels(ECR_Block);
		}
	}

	ChaosVehicleMovement->SetUpdatedComponent(VehicleRoot);
	VehiclePhysicsComponent = ChaosVehicleMovement;
}

void AVehicleActor::EnsureRootPhysicsState()
{
	if (!VehicleRoot || !VehicleRoot->GetStaticMesh())
	{
		UE_LOG(LogVehicleActor, Warning,
			TEXT("VehicleRoot has no static mesh when physics initialization runs."));
		return;
	}

	VehicleRoot->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	VehicleRoot->SetCollisionObjectType(ECC_Vehicle);
	VehicleRoot->SetCollisionResponseToAllChannels(ECR_Block);

	FBodyInstance* BodyInstance = VehicleRoot->GetBodyInstance();
	UBodySetup* BodySetup = BodyInstance
		? BodyInstance->GetBodySetup()
		: nullptr;
	if (BodySetup)
	{
		// The imported proxy included the underbody in its axis-aligned box.
		// With wheels on Z=0 the box bottom reached about Z=-22 cm, leaving the
		// chassis embedded in the floor. Keep the box's upper silhouette but
		// move its lower face above the wheel contact plane.
		constexpr float MinimumChassisFloorClearance = 12.0f;
		bool bAdjustedChassisBox = false;
		for (FKBoxElem& Box : BodySetup->AggGeom.BoxElems)
		{
			const float BoxTop = Box.Center.Z + Box.Z;
			const float BoxBottom = Box.Center.Z - Box.Z;
			if (BoxBottom >= MinimumChassisFloorClearance)
			{
				continue;
			}

			const float AdjustedBottom = FMath::Min(
				BoxTop - 1.0f,
				MinimumChassisFloorClearance);
			Box.Center.Z = (BoxTop + AdjustedBottom) * 0.5f;
			Box.Z = (BoxTop - AdjustedBottom) * 0.5f;
			bAdjustedChassisBox = true;
		}
		if (bAdjustedChassisBox)
		{
			BodySetup->InvalidatePhysicsData();
			BodySetup->CreatePhysicsMeshes();
		}

		const FBox LocalShapeBounds = BodySetup->AggGeom.CalcAABB(
			FTransform::Identity);
		UE_LOG(LogVehicleActor, Display,
			TEXT("VehicleRoot simple geometry localBounds=%s boxes=%d convex=%d spheres=%d capsules=%d"),
			*LocalShapeBounds.ToString(),
			BodySetup->AggGeom.BoxElems.Num(),
			BodySetup->AggGeom.ConvexElems.Num(),
			BodySetup->AggGeom.SphereElems.Num(),
			BodySetup->AggGeom.SphylElems.Num());

		for (int32 BoxIndex = 0;
			BoxIndex < BodySetup->AggGeom.BoxElems.Num();
			++BoxIndex)
		{
			const FKBoxElem& Box = BodySetup->AggGeom.BoxElems[BoxIndex];
			UE_LOG(LogVehicleActor, Display,
				TEXT("VehicleRoot box[%d] name=%s center=%s extent=(%.3f,%.3f,%.3f) rotation=%s collisionEnabled=%d contributeToMass=%d"),
				BoxIndex,
				*Box.GetName().ToString(),
				*Box.Center.ToCompactString(),
				Box.X,
				Box.Y,
				Box.Z,
				*Box.Rotation.ToString(),
				static_cast<int32>(Box.GetCollisionEnabled()),
				Box.GetContributeToMass());
		}

		if (bAdjustedChassisBox)
		{
			UE_LOG(LogVehicleActor, Display,
				TEXT("VehicleRoot chassis box lower face raised to %.3f cm above wheel contact."),
				MinimumChassisFloorClearance);
		}

		for (int32 ConvexIndex = 0;
			ConvexIndex < BodySetup->AggGeom.ConvexElems.Num();
			++ConvexIndex)
		{
			const FKConvexElem& Convex =
				BodySetup->AggGeom.ConvexElems[ConvexIndex];
			const FVector ConvexCenter = Convex.ElemBox.GetCenter();
			const FVector ConvexExtent = Convex.ElemBox.GetExtent();
			UE_LOG(LogVehicleActor, Display,
				TEXT("VehicleRoot convex[%d] name=%s center=%s extent=(%.3f,%.3f,%.3f) vertices=%d collisionEnabled=%d contributeToMass=%d"),
				ConvexIndex,
				*Convex.GetName().ToString(),
				*ConvexCenter.ToCompactString(),
				ConvexExtent.X,
				ConvexExtent.Y,
				ConvexExtent.Z,
				Convex.VertexData.Num(),
				static_cast<int32>(Convex.GetCollisionEnabled()),
				Convex.GetContributeToMass());
		}
	}
	VehicleRoot->SetSimulatePhysics(true);
	VehicleRoot->RecreatePhysicsState();
	if (BodyInstance)
	{
		BodyInstance->WakeInstance();
	}
	UE_LOG(LogVehicleActor, Display,
		TEXT("VehicleRoot collision profile=%s enabled=%d simulating=%d bodyEnabled=%d worldStaticResponse=%d bodySetup=%s simpleElements=%d mass=%.3f scale=%s mesh=%s"),
		*VehicleRoot->GetCollisionProfileName().ToString(),
		static_cast<int32>(VehicleRoot->GetCollisionEnabled()),
		VehicleRoot->IsSimulatingPhysics(),
		BodyInstance
			? static_cast<int32>(BodyInstance->GetCollisionEnabled())
			: -1,
		BodyInstance
			? static_cast<int32>(
				BodyInstance->GetResponseToChannel(ECC_WorldStatic))
			: -1,
		*GetNameSafe(BodySetup),
		BodySetup ? BodySetup->AggGeom.GetElementCount() : 0,
		BodyInstance ? BodyInstance->GetBodyMass() : 0.0f,
		*VehicleRoot->GetComponentScale().ToCompactString(),
		*VehicleRoot->GetStaticMesh()->GetPathName());
}

void AVehicleActor::RefreshVehiclePhysicsComponent()
{
	if (VehiclePhysicsComponent &&
		VehiclePhysicsComponent->Implements<UVehiclePhysicsProviderInterface>())
	{
		return;
	}

	VehiclePhysicsComponent = nullptr;
	TInlineComponentArray<UActorComponent*> Components(this);
	for (UActorComponent* Component : Components)
	{
		if (Component &&
			Component->Implements<UVehiclePhysicsProviderInterface>())
		{
			VehiclePhysicsComponent = Component;
			break;
		}
	}
}

void AVehicleActor::SetVehiclePhysicsComponent(
	UActorComponent* InPhysicsComponent)
{
	if (InPhysicsComponent &&
		!InPhysicsComponent->Implements<UVehiclePhysicsProviderInterface>())
	{
		UE_LOG(LogVehicleActor, Warning,
			TEXT("%s does not implement VehiclePhysicsProviderInterface."),
			*InPhysicsComponent->GetName());
		return;
	}

	VehiclePhysicsComponent = InPhysicsComponent;
}

UActorComponent* AVehicleActor::GetVehiclePhysicsComponent() const
{
	return VehiclePhysicsComponent;
}

bool AVehicleActor::HasImpactDeformation() const
{
	return bImpactDeformationApplied;
}

void AVehicleActor::ApplyCollisionDamage(
	float ImpactSpeedKmh,
	float ImpactImpulseNs)
{
	ApplyImpactDeformation(ImpactSpeedKmh, ImpactImpulseNs);
}

void AVehicleActor::RefreshPartBindings()
{
	TArray<FVehiclePartDefinition> Definitions;
	if (VehicleProfile && VehicleProfile->Parts.Num() > 0)
	{
		Definitions = VehicleProfile->Parts;
	}
	else
	{
		Definitions = BuildDefaultPartDefinitions();
	}

	VehiclePartController->InitializeParts(Definitions);
}

bool AVehicleActor::ValidateFixedHierarchy(TArray<FString>& OutErrors) const
{
	OutErrors.Reset();

	auto RequireComponent =
		[this, &OutErrors](const USceneComponent* Component, const TCHAR* Name)
		{
			if (!Component)
			{
				OutErrors.Add(FString::Printf(
					TEXT("Missing fixed hierarchy component: %s"),
					Name));
			}
		};

	auto RequireParent =
		[&OutErrors](
			const USceneComponent* Component,
			const USceneComponent* ExpectedParent,
			const TCHAR* ComponentName,
			const TCHAR* ParentName)
		{
			if (Component && Component->GetAttachParent() != ExpectedParent)
			{
				OutErrors.Add(FString::Printf(
					TEXT("%s must be attached to %s."),
					ComponentName,
					ParentName));
			}
		};

	RequireComponent(VehicleRoot, TEXT("VehicleRoot"));
	RequireComponent(VisualRoot, TEXT("VisualRoot"));
	RequireComponent(PhysicsRoot, TEXT("PhysicsRoot"));
	RequireComponent(CameraRoot, TEXT("CameraRoot"));
	RequireComponent(AudioRoot, TEXT("AudioRoot"));
	if (!VehiclePartController)
	{
		OutErrors.Add(TEXT("Missing component: VehiclePartController"));
	}
	RequireComponent(Body, TEXT("Body"));
	RequireComponent(Hinge_Door_FL, TEXT("Hinge_Door_FL"));
	RequireComponent(Hinge_Door_FR, TEXT("Hinge_Door_FR"));
	RequireComponent(Hinge_Door_RL, TEXT("Hinge_Door_RL"));
	RequireComponent(Hinge_Door_RR, TEXT("Hinge_Door_RR"));
	RequireComponent(Hinge_Hood, TEXT("Hinge_Hood"));
	RequireComponent(Hinge_Trunk, TEXT("Hinge_Trunk"));
	RequireComponent(SteeringWheelPivot, TEXT("SteeringWheelPivot"));
	RequireComponent(WheelFL_Steer, TEXT("WheelFL_Steer"));
	RequireComponent(WheelFL_Spin, TEXT("WheelFL_Spin"));
	RequireComponent(WheelFR_Steer, TEXT("WheelFR_Steer"));
	RequireComponent(WheelFR_Spin, TEXT("WheelFR_Spin"));
	RequireComponent(WheelRL_Spin, TEXT("WheelRL_Spin"));
	RequireComponent(WheelRR_Spin, TEXT("WheelRR_Spin"));

	RequireParent(VisualRoot, VehicleRoot, TEXT("VisualRoot"), TEXT("VehicleRoot"));
	RequireParent(PhysicsRoot, VehicleRoot, TEXT("PhysicsRoot"), TEXT("VehicleRoot"));
	RequireParent(CameraRoot, VehicleRoot, TEXT("CameraRoot"), TEXT("VehicleRoot"));
	RequireParent(AudioRoot, VehicleRoot, TEXT("AudioRoot"), TEXT("VehicleRoot"));

	RequireParent(Body, VisualRoot, TEXT("Body"), TEXT("VisualRoot"));
	RequireParent(Hinge_Door_FL, VisualRoot, TEXT("Hinge_Door_FL"), TEXT("VisualRoot"));
	RequireParent(Hinge_Door_FR, VisualRoot, TEXT("Hinge_Door_FR"), TEXT("VisualRoot"));
	RequireParent(Hinge_Door_RL, VisualRoot, TEXT("Hinge_Door_RL"), TEXT("VisualRoot"));
	RequireParent(Hinge_Door_RR, VisualRoot, TEXT("Hinge_Door_RR"), TEXT("VisualRoot"));
	RequireParent(Door_FL, Hinge_Door_FL, TEXT("Door_FL"), TEXT("Hinge_Door_FL"));
	RequireParent(Door_FR, Hinge_Door_FR, TEXT("Door_FR"), TEXT("Hinge_Door_FR"));
	RequireParent(Door_RL, Hinge_Door_RL, TEXT("Door_RL"), TEXT("Hinge_Door_RL"));
	RequireParent(Door_RR, Hinge_Door_RR, TEXT("Door_RR"), TEXT("Hinge_Door_RR"));
	RequireParent(Hinge_Hood, VisualRoot, TEXT("Hinge_Hood"), TEXT("VisualRoot"));
	RequireParent(Hood, Hinge_Hood, TEXT("Hood"), TEXT("Hinge_Hood"));
	RequireParent(Hinge_Trunk, VisualRoot, TEXT("Hinge_Trunk"), TEXT("VisualRoot"));
	RequireParent(Trunk, Hinge_Trunk, TEXT("Trunk"), TEXT("Hinge_Trunk"));
	RequireParent(
		SteeringWheelPivot,
		VisualRoot,
		TEXT("SteeringWheelPivot"),
		TEXT("VisualRoot"));
	RequireParent(
		SteeringWheel,
		SteeringWheelPivot,
		TEXT("SteeringWheel"),
		TEXT("SteeringWheelPivot"));
	RequireParent(WheelFL_Steer, VisualRoot, TEXT("WheelFL_Steer"), TEXT("VisualRoot"));
	RequireParent(WheelFL_Spin, WheelFL_Steer, TEXT("WheelFL_Spin"), TEXT("WheelFL_Steer"));
	RequireParent(Wheel_FL, WheelFL_Spin, TEXT("Wheel_FL"), TEXT("WheelFL_Spin"));
	RequireParent(WheelFR_Steer, VisualRoot, TEXT("WheelFR_Steer"), TEXT("VisualRoot"));
	RequireParent(WheelFR_Spin, WheelFR_Steer, TEXT("WheelFR_Spin"), TEXT("WheelFR_Steer"));
	RequireParent(Wheel_FR, WheelFR_Spin, TEXT("Wheel_FR"), TEXT("WheelFR_Spin"));
	RequireParent(WheelRL_Spin, VisualRoot, TEXT("WheelRL_Spin"), TEXT("VisualRoot"));
	RequireParent(Wheel_RL, WheelRL_Spin, TEXT("Wheel_RL"), TEXT("WheelRL_Spin"));
	RequireParent(WheelRR_Spin, VisualRoot, TEXT("WheelRR_Spin"), TEXT("VisualRoot"));
	RequireParent(Wheel_RR, WheelRR_Spin, TEXT("Wheel_RR"), TEXT("WheelRR_Spin"));

	return OutErrors.IsEmpty();
}

TArray<FVehiclePartDefinition> AVehicleActor::BuildDefaultPartDefinitions() const
{
	return {
		MakePartDefinition(
			EVehiclePartId::Body,
			TEXT("Body"),
			EVehiclePartMotionType::Static,
			EVehicleMotionAxis::Z,
			0.0f),
		MakePartDefinition(
			EVehiclePartId::DoorFl,
			TEXT("Door_FL"),
			EVehiclePartMotionType::Hinge,
			EVehicleMotionAxis::Z,
			-75.0f),
		MakePartDefinition(
			EVehiclePartId::DoorFr,
			TEXT("Door_FR"),
			EVehiclePartMotionType::Hinge,
			EVehicleMotionAxis::Z,
			75.0f),
		MakePartDefinition(
			EVehiclePartId::DoorRl,
			TEXT("Door_RL"),
			EVehiclePartMotionType::Hinge,
			EVehicleMotionAxis::Z,
			-75.0f),
		MakePartDefinition(
			EVehiclePartId::DoorRr,
			TEXT("Door_RR"),
			EVehiclePartMotionType::Hinge,
			EVehicleMotionAxis::Z,
			75.0f),
		MakePartDefinition(
			EVehiclePartId::Hood,
			TEXT("Hood"),
			EVehiclePartMotionType::Hinge,
			EVehicleMotionAxis::Y,
			65.0f),
		MakePartDefinition(
			EVehiclePartId::Trunk,
			TEXT("Trunk"),
			EVehiclePartMotionType::Hinge,
			EVehicleMotionAxis::Y,
			-70.0f),
		MakePartDefinition(
			EVehiclePartId::WheelFl,
			TEXT("Wheel_FL"),
			EVehiclePartMotionType::SteerSpin,
			EVehicleMotionAxis::Y,
			0.0f),
		MakePartDefinition(
			EVehiclePartId::WheelFr,
			TEXT("Wheel_FR"),
			EVehiclePartMotionType::SteerSpin,
			EVehicleMotionAxis::Y,
			0.0f),
		MakePartDefinition(
			EVehiclePartId::WheelRl,
			TEXT("Wheel_RL"),
			EVehiclePartMotionType::Spin,
			EVehicleMotionAxis::Y,
			0.0f),
		MakePartDefinition(
			EVehiclePartId::WheelRr,
			TEXT("Wheel_RR"),
			EVehiclePartMotionType::Spin,
			EVehicleMotionAxis::Y,
			0.0f),
		MakePartDefinition(
			EVehiclePartId::SteeringWheel,
			TEXT("SteeringWheel"),
			EVehiclePartMotionType::Rotate,
			EVehicleMotionAxis::X,
			180.0f)
	};
}

void AVehicleActor::SetDriveInput_Implementation(
	float Throttle,
	float Brake,
	float Steering,
	bool bHandbrake)
{
	ThrottleInput = FMath::Clamp(Throttle, 0.0f, 1.0f);
	BrakeInput = FMath::Clamp(Brake, 0.0f, 1.0f);
	SteeringInput = FMath::Clamp(Steering, -1.0f, 1.0f);
	bHandbrakeInput = bHandbrake;
	if (ChaosVehicleMovement)
	{
		ChaosVehicleMovement->ApplyDriveInput(
			ThrottleInput,
			BrakeInput,
			SteeringInput,
			bHandbrakeInput);
	}
}

void AVehicleActor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	ApplyDriveVisuals(DeltaSeconds);
}

void AVehicleActor::NotifyHit(
	UPrimitiveComponent* MyComp,
	AActor* Other,
	UPrimitiveComponent* OtherComp,
	bool bSelfMoved,
	FVector HitLocation,
	FVector HitNormal,
	FVector NormalImpulse,
	const FHitResult& Hit)
{
	Super::NotifyHit(
		MyComp,
		Other,
		OtherComp,
		bSelfMoved,
		HitLocation,
		HitNormal,
		NormalImpulse,
		Hit);

	if (!MyComp || !Other || Other == this)
	{
		return;
	}

	if (Other->IsAttachedTo(this) ||
		IsAttachedTo(Other) ||
		Other->GetOwner() == this ||
		GetOwner() == Other ||
		(OtherComp && OtherComp->GetOwner() == this))
	{
		return;
	}

	const double CurrentTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	if (LastImpactActor == Other &&
		CurrentTime - LastImpactEventTime < ImpactEventCooldownSeconds)
	{
		return;
	}

	const FVector RelativeVelocity = GetVelocity() - Other->GetVelocity();
	FVector EffectiveNormal = HitNormal;
	if (!Hit.ImpactNormal.IsNearlyZero())
	{
		EffectiveNormal = Hit.ImpactNormal;
	}
	float ImpactSpeedKmh =
		FMath::Abs(FVector::DotProduct(RelativeVelocity, EffectiveNormal)) * 0.036f;
	if (ImpactSpeedKmh <= KINDA_SMALL_NUMBER)
	{
		ImpactSpeedKmh = RelativeVelocity.Size() * 0.036f;
	}

	// Unreal reports collision impulses in kg*cm/s; the public contract uses N*s.
	const float ImpactImpulseNewtonSeconds = NormalImpulse.Size() * 0.01f;

	LastImpactActor = Other;
	LastImpactEventTime = CurrentTime;
	LastImpactSpeedKmh = ImpactSpeedKmh;
	LastImpactImpulseNewtonSeconds = ImpactImpulseNewtonSeconds;
	LastImpactObjectName = Other->GetName();

	IVehicleControlInterface::Execute_OnVehicleImpact(
		this,
		Other,
		ImpactSpeedKmh,
		ImpactImpulseNewtonSeconds,
		HitLocation);
	ApplyImpactDeformation(ImpactSpeedKmh, ImpactImpulseNewtonSeconds);
}

void AVehicleActor::HandleRootHit(
	UPrimitiveComponent* HitComponent,
	AActor* OtherActor,
	UPrimitiveComponent* OtherComponent,
	FVector NormalImpulse,
	const FHitResult& Hit)
{
	if (!OtherActor || OtherActor == this || OtherActor->IsAttachedTo(this))
	{
		return;
	}

	const double CurrentTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	if (LastImpactActor == OtherActor
		&& CurrentTime - LastImpactEventTime < ImpactEventCooldownSeconds)
	{
		return;
	}

	const float ImpulseNs = static_cast<float>(NormalImpulse.Size()) * 0.01f;
	const float RelativeSpeedKmh = static_cast<float>(
		(GetVelocity() - OtherActor->GetVelocity()).Size()) * 0.036f;
	float BodyMassKg = 2700.0f;
	if (const UPrimitiveComponent* Root = Cast<UPrimitiveComponent>(GetRootComponent()))
	{
		if (const FBodyInstance* BodyInstance = Root->GetBodyInstance())
		{
			BodyMassKg = FMath::Max(BodyInstance->GetBodyMass(), 1.0f);
		}
	}
	const float ImpulseDerivedSpeedKmh =
		ImpulseNs / BodyMassKg * 3.6f;
	const float EffectiveImpactSpeedKmh =
		FMath::Max(RelativeSpeedKmh, ImpulseDerivedSpeedKmh);

	LastImpactActor = OtherActor;
	LastImpactEventTime = CurrentTime;
	ApplyImpactDeformation(EffectiveImpactSpeedKmh, ImpulseNs);
}

void AVehicleActor::CacheDriveRestTransforms()
{
	auto CaptureRestTransform =
		[](const USceneComponent* Pivot, FTransform& OutTransform)
		{
			if (Pivot)
			{
				OutTransform = Pivot->GetRelativeTransform();
			}
		};

	CaptureRestTransform(WheelFL_Steer, WheelFLSteerRestTransform);
	CaptureRestTransform(WheelFR_Steer, WheelFRSteerRestTransform);
	CaptureRestTransform(WheelFL_Spin, WheelFLSpinRestTransform);
	CaptureRestTransform(WheelFR_Spin, WheelFRSpinRestTransform);
	CaptureRestTransform(WheelRL_Spin, WheelRLSpinRestTransform);
	CaptureRestTransform(WheelRR_Spin, WheelRRSpinRestTransform);
	CaptureRestTransform(SteeringWheelPivot, SteeringWheelRestTransform);
	CaptureRestTransform(Body, BodyImpactRestTransform);
	CaptureRestTransform(Hinge_Hood, HoodHingeImpactRestTransform);
}

void AVehicleActor::ApplyImpactDeformation(
	float ImpactSpeedKmh,
	float ImpactImpulseNs)
{
	if (ImpactSpeedKmh < VisualDeformationMinSpeedKmh
		|| ImpactImpulseNs < VisualDeformationMinImpulseNs)
	{
		return;
	}

	const float SpeedAlpha = FMath::Clamp(
		ImpactSpeedKmh / 30.0f,
		0.0f,
		1.0f);
	const float ImpulseAlpha = FMath::Clamp(
		(ImpactImpulseNs - VisualDeformationMinImpulseNs)
			/ FMath::Max(VisualDeformationMinImpulseNs * 4.0f, 1.0f),
		0.0f,
		1.0f);
	const float Alpha = FMath::Max(
		ImpactDeformationAlpha,
		SpeedAlpha * ImpulseAlpha);
	if (Alpha <= KINDA_SMALL_NUMBER)
	{
		return;
	}

	ImpactDeformationAlpha = Alpha;
	bImpactDeformationApplied = true;
	if (Body)
	{
		Body->SetRelativeLocation(
			BodyImpactRestTransform.GetLocation()
			+ FVector(
				-VisualCrushDepthCm * Alpha,
				0.0f,
				VisualCrushLiftCm * Alpha));
	}
	if (Hinge_Hood)
	{
		Hinge_Hood->SetRelativeRotation(
			HoodHingeImpactRestTransform.Rotator()
			+ FRotator(-VisualHoodLiftDegrees * Alpha, 0.0f, 0.0f));
	}

	UE_LOG(LogVehicleActor, Display,
		TEXT("Applied cosmetic impact deformation alpha=%.3f speed=%.3f km/h impulse=%.3f N*s"),
		Alpha,
		ImpactSpeedKmh,
		ImpactImpulseNs);
}

void AVehicleActor::RestoreImpactDeformation()
{
	if (Body)
	{
		Body->SetRelativeTransform(BodyImpactRestTransform);
	}
	if (Hinge_Hood)
	{
		Hinge_Hood->SetRelativeTransform(HoodHingeImpactRestTransform);
	}
	ImpactDeformationAlpha = 0.0f;
	bImpactDeformationApplied = false;
}

void AVehicleActor::ApplyDriveVisuals(float DeltaSeconds)
{
	if (!VehiclePartController || DeltaSeconds <= 0.0f)
	{
		return;
	}

	const float VisualDeltaSeconds = FMath::Min(
		DeltaSeconds,
		FMath::Max(MaxDriveVisualDeltaSeconds, 0.001f));
	SmoothedSteeringInput = FMath::FInterpTo(
		SmoothedSteeringInput,
		SteeringInput,
		VisualDeltaSeconds,
		SteeringVisualInterpolationSpeed);
	CurrentFrontWheelAngleDegrees =
		SmoothedSteeringInput * MaxFrontWheelSteerAngleDegrees;

	ApplyRotationFromRest(
		WheelFL_Steer,
		WheelFLSteerRestTransform,
		FVector::UpVector,
		CurrentFrontWheelAngleDegrees);
	ApplyRotationFromRest(
		WheelFR_Steer,
		WheelFRSteerRestTransform,
		FVector::UpVector,
		CurrentFrontWheelAngleDegrees);

	const float ForwardSpeedMetersPerSecond =
		FVector::DotProduct(GetVelocity(), GetActorForwardVector());
	const float SafeWheelRadius = FMath::Max(WheelRadiusMeters, 0.05f);
	const float TravelDistanceMeters =
		ForwardSpeedMetersPerSecond * VisualDeltaSeconds;
	const float SpinDeltaDegrees =
		FMath::RadiansToDegrees(TravelDistanceMeters / SafeWheelRadius) *
		FMath::Clamp(WheelSpinDirection, -1.0f, 1.0f);
	AccumulatedWheelSpinDegrees = FMath::UnwindDegrees(
		AccumulatedWheelSpinDegrees + SpinDeltaDegrees);

	ApplyRotationFromRest(
		WheelFL_Spin,
		WheelFLSpinRestTransform,
		FVector::RightVector,
		AccumulatedWheelSpinDegrees);
	ApplyRotationFromRest(
		WheelFR_Spin,
		WheelFRSpinRestTransform,
		FVector::RightVector,
		AccumulatedWheelSpinDegrees);
	ApplyRotationFromRest(
		WheelRL_Spin,
		WheelRLSpinRestTransform,
		FVector::RightVector,
		AccumulatedWheelSpinDegrees);
	ApplyRotationFromRest(
		WheelRR_Spin,
		WheelRRSpinRestTransform,
		FVector::RightVector,
		AccumulatedWheelSpinDegrees);

	ApplyRotationFromRest(
		SteeringWheelPivot,
		SteeringWheelRestTransform,
		FVector::ForwardVector,
		CurrentFrontWheelAngleDegrees * SteeringWheelRotationMultiplier);
}

void AVehicleActor::ResetDriveVisuals()
{
	SmoothedSteeringInput = 0.0f;
	AccumulatedWheelSpinDegrees = 0.0f;
	CurrentFrontWheelAngleDegrees = 0.0f;

	WheelFL_Steer->SetRelativeTransform(WheelFLSteerRestTransform);
	WheelFR_Steer->SetRelativeTransform(WheelFRSteerRestTransform);
	WheelFL_Spin->SetRelativeTransform(WheelFLSpinRestTransform);
	WheelFR_Spin->SetRelativeTransform(WheelFRSpinRestTransform);
	WheelRL_Spin->SetRelativeTransform(WheelRLSpinRestTransform);
	WheelRR_Spin->SetRelativeTransform(WheelRRSpinRestTransform);
	SteeringWheelPivot->SetRelativeTransform(SteeringWheelRestTransform);
}

void AVehicleActor::ApplyRotationFromRest(
	USceneComponent* Pivot,
	const FTransform& RestTransform,
	const FVector& Axis,
	float AngleDegrees)
{
	if (!Pivot)
	{
		return;
	}

	FTransform Result = RestTransform;
	const FQuat DeltaRotation(
		Axis,
		FMath::DegreesToRadians(AngleDegrees));
	Result.SetRotation(
		(DeltaRotation * RestTransform.GetRotation()).GetNormalized());
	Pivot->SetRelativeTransform(Result);
}

void AVehicleActor::SetPartTarget_Implementation(
	EVehiclePartId PartId,
	float Target,
	bool bSnap)
{
	VehiclePartController->SetPartTarget(PartId, Target, bSnap);
}

void AVehicleActor::SetPartLocked_Implementation(
	EVehiclePartId PartId,
	bool bLocked)
{
	VehiclePartController->SetPartLocked(PartId, bLocked);
}

void AVehicleActor::ResetVehicle_Implementation(
	const FTransform& WorldTransform)
{
	SetActorTransform(WorldTransform, false, nullptr, ETeleportType::TeleportPhysics);
	if (ChaosVehicleMovement)
	{
		ChaosVehicleMovement->ResetVehiclePhysics();
	}
	if (USceneComponent* Root = GetRootComponent())
	{
		Root->ComponentVelocity = FVector::ZeroVector;
		if (UPrimitiveComponent* PrimitiveRoot = Cast<UPrimitiveComponent>(Root))
		{
			PrimitiveRoot->SetPhysicsLinearVelocity(FVector::ZeroVector);
			PrimitiveRoot->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
		}
	}
	VehiclePartController->ResetAllParts();
	SetDriveInput_Implementation(0.0f, 0.0f, 0.0f, false);
	ResetDriveVisuals();
	RestoreImpactDeformation();
	LastImpactActor = nullptr;
	LastImpactSpeedKmh = 0.0f;
	LastImpactImpulseNewtonSeconds = 0.0f;
	LastImpactObjectName.Reset();
	LastImpactEventTime = -1.0e9;
	IVehicleControlInterface::Execute_OnVehicleReset(this);
}

void AVehicleActor::SetPhysicsParameter_Implementation(
	FName ParameterId,
	float Value)
{
	if (ParameterId.IsNone())
	{
		UE_LOG(LogVehicleActor, Warning,
			TEXT("SetPhysicsParameter rejected an empty parameter id."));
		return;
	}

	if (!VehiclePhysicsComponent)
	{
		RefreshVehiclePhysicsComponent();
	}
	if (!VehiclePhysicsComponent)
	{
		UE_LOG(LogVehicleActor, Warning,
			TEXT("SetPhysicsParameter(%s) failed: no physics provider is available."),
			*ParameterId.ToString());
		return;
	}

	const bool bApplied =
		IVehiclePhysicsProviderInterface::Execute_SetPhysicsParameter(
			VehiclePhysicsComponent,
			ParameterId,
			Value);
	if (!bApplied)
	{
		UE_LOG(LogVehicleActor, Warning,
			TEXT("SetPhysicsParameter(%s, %.3f) was rejected by %s."),
			*ParameterId.ToString(),
			Value,
			*VehiclePhysicsComponent->GetName());
		return;
	}

	IVehicleControlInterface::Execute_OnPhysicsParameterChanged(
		this,
		ParameterId,
		Value);
}

FVehicleTelemetry AVehicleActor::GetVehicleTelemetry_Implementation()
{
	FVehicleTelemetry Telemetry;
	Telemetry.SpeedKmh = GetVelocity().Size() * 0.036f;
	Telemetry.Throttle = ThrottleInput;
	Telemetry.Brake = BrakeInput;
	Telemetry.Steering = SteeringInput;

	bool bPhysicsTelemetryAvailable = false;
	if (VehiclePhysicsComponent &&
		VehiclePhysicsComponent->Implements<UVehiclePhysicsProviderInterface>())
	{
		const FVehiclePhysicsTelemetry PhysicsTelemetry =
			IVehiclePhysicsProviderInterface::Execute_GetPhysicsTelemetry(
				VehiclePhysicsComponent);
		bPhysicsTelemetryAvailable = PhysicsTelemetry.bAvailable;
		if (bPhysicsTelemetryAvailable)
		{
			Telemetry.EngineRpm = FMath::Max(PhysicsTelemetry.EngineRpm, 0.0f);
			Telemetry.Gear = PhysicsTelemetry.Gear;
			Telemetry.MassKg = FMath::Max(PhysicsTelemetry.MassKg, 0.0f);
			Telemetry.CurrentFriction =
				FMath::Max(PhysicsTelemetry.CurrentFriction, 0.0f);
		}
	}

	// Safe fallback while C's physics component is absent.
	if (!bPhysicsTelemetryAvailable)
	{
		Telemetry.EngineRpm = 0.0f;
		Telemetry.Gear = 0;
		Telemetry.MassKg = Body ? FMath::Max(Body->GetMass(), 0.0f) : 0.0f;
		Telemetry.CurrentFriction = 0.0f;
	}

	Telemetry.LastImpactSpeedKmh = LastImpactSpeedKmh;
	Telemetry.LastImpactImpulse = LastImpactImpulseNewtonSeconds;
	Telemetry.LastImpactObject = LastImpactActor;
	Telemetry.LastImpactObjectName = LastImpactObjectName;
	return Telemetry;
}

void AVehicleActor::HandlePartChanged(
	EVehiclePartId PartId,
	float CurrentValue)
{
	IVehicleControlInterface::Execute_OnPartChanged(
		this,
		PartId,
		CurrentValue);
}
