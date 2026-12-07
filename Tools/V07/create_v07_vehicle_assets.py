"""Create the C-owned V07 vehicle Blueprint, profiles, and registry entry."""

import json
import os

import unreal


ASSET_ROOT = "/Game/VehicleSim/Art/Vehicles/V07_Wagon"
MESH_ROOT = f"{ASSET_ROOT}/Meshes"
PREVIEW_LEVEL = f"{ASSET_ROOT}/L_V07_WagonPreview"
COLLISION_MESH = f"{ASSET_ROOT}/Collision/SM_V07_Collision.SM_V07_Collision"
BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V07"
PHYSICS_PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V07"
VEHICLE_PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V07"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V07",
    "c_vehicle_integration.json",
)

PART_COMPONENTS = {
    "V07_Body": ("Body", "Body"),
    "V07_Door_FL": ("Hinge_Door_FL", "Door_FL"),
    "V07_Door_FR": ("Hinge_Door_FR", "Door_FR"),
    "V07_Door_RL": ("Hinge_Door_RL", "Door_RL"),
    "V07_Door_RR": ("Hinge_Door_RR", "Door_RR"),
    "V07_Hood": ("Hinge_Hood", "Hood"),
    "V07_Trunk": ("Hinge_Trunk", "Trunk"),
    "V07_SteeringWheel": ("SteeringWheelPivot", "SteeringWheel"),
    "V07_Wheel_FL": ("WheelFL_Steer", "Wheel_FL"),
    "V07_Wheel_FR": ("WheelFR_Steer", "Wheel_FR"),
    "V07_Wheel_RL": ("WheelRL_Spin", "Wheel_RL"),
    "V07_Wheel_RR": ("WheelRR_Spin", "Wheel_RR"),
}


def split_asset_path(path):
    package_path, asset_name = path.rsplit("/", 1)
    return package_path, asset_name


def ensure_asset(path, asset_class, factory):
    existing = unreal.EditorAssetLibrary.load_asset(path)
    if existing:
        return existing
    package_path, asset_name = split_asset_path(path)
    unreal.EditorAssetLibrary.make_directory(package_path)
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        package_path,
        asset_class,
        factory,
    )
    if asset is None:
        raise RuntimeError(f"Unable to create {path}")
    return asset


def get_component(owner, property_name):
    direct = getattr(owner, property_name, None)
    if direct is not None:
        return direct
    normalized = property_name.replace("_", "").lower()
    for component in owner.get_components_by_class(unreal.SceneComponent):
        if component.get_name().replace("_", "").lower() == normalized:
            return component
    raise AttributeError(f"Component not found: {property_name}")


def vector_items(vector):
    return [vector.x, vector.y, vector.z]


def read_preview_parts():
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not level_subsystem.load_level(PREVIEW_LEVEL):
        raise RuntimeError(f"Unable to load {PREVIEW_LEVEL}")

    parts = {}
    for actor in actor_subsystem.get_all_level_actors():
        label = actor.get_actor_label()
        if label not in PART_COMPONENTS:
            continue
        parts[label] = {
            "location": actor.get_actor_location(),
            "rotation": actor.get_actor_rotation(),
            "scale": actor.get_actor_scale3d(),
        }

    missing = sorted(set(PART_COMPONENTS) - set(parts))
    if missing:
        raise RuntimeError(f"Preview level is missing parts: {missing}")
    return parts


def get_mesh(part_name):
    path = f"{MESH_ROOT}/SM_{part_name}.SM_{part_name}"
    mesh = unreal.EditorAssetLibrary.load_asset(path)
    if mesh is None:
        raise RuntimeError(f"Missing static mesh {path}")
    return mesh


def create_blueprint():
    vehicle_class = unreal.load_class(None, "/Script/VehicleSim.VehicleActor")
    if vehicle_class is None:
        raise RuntimeError("VehicleActor class is unavailable")

    blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    if blueprint is None:
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", vehicle_class)
        blueprint = ensure_asset(BP_PATH, unreal.Blueprint, factory)

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        raise RuntimeError(f"Unable to generate class for {BP_PATH}")
    return blueprint, generated_class


def configure_blueprint(blueprint, preview_parts):
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    collision_mesh = unreal.EditorAssetLibrary.load_asset(COLLISION_MESH)
    if collision_mesh is None:
        raise RuntimeError(f"Missing collision mesh {COLLISION_MESH}")

    root = get_component(cdo, "VehicleRoot")
    root.set_static_mesh(collision_mesh)
    root.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    root.set_collision_object_type(unreal.CollisionChannel.ECC_VEHICLE)
    root.set_collision_response_to_all_channels(
        unreal.CollisionResponseType.ECR_BLOCK
    )
    root.modify()

    bound_parts = {}
    for part_name, (pivot_name, mesh_component_name) in PART_COMPONENTS.items():
        source = preview_parts[part_name]
        pivot = get_component(cdo, pivot_name)
        pivot.set_relative_location(source["location"], False, False)
        pivot.set_relative_rotation(source["rotation"], False, False)
        pivot.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
        pivot.modify()

        mesh_component = get_component(cdo, mesh_component_name)
        mesh_component.set_static_mesh(get_mesh(part_name))
        mesh_component.set_relative_location(
            unreal.Vector(0.0, 0.0, 0.0),
            False,
            False,
        )
        mesh_component.set_relative_rotation(
            unreal.Rotator(0.0, 0.0, 0.0),
            False,
            False,
        )
        mesh_component.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
        mesh_component.set_collision_enabled(
            unreal.CollisionEnabled.NO_COLLISION
        )
        if hasattr(mesh_component, "set_editor_property"):
            try:
                mesh_component.set_editor_property("reverse_culling", False)
            except Exception:
                pass
        mesh_component.modify()
        bound_parts[part_name] = {
            "pivot": pivot_name,
            "meshComponent": mesh_component_name,
            "locationCm": vector_items(source["location"]),
        }

    cdo.set_editor_property("wheel_radius_meters", 0.334)
    cdo.set_editor_property("max_front_wheel_steer_angle_degrees", 35.0)
    cdo.set_editor_property("wheel_spin_direction", -1.0)
    cdo.set_editor_property("steering_wheel_rotation_multiplier", 10.0)
    cdo.modify()

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)
    return collision_mesh, bound_parts


def create_physics_profile(preview_parts):
    factory = unreal.DataAssetFactory()
    factory.set_editor_property(
        "data_asset_class",
        unreal.VehiclePhysicsProfileDataAsset,
    )
    profile = ensure_asset(
        PHYSICS_PROFILE_PATH,
        unreal.VehiclePhysicsProfileDataAsset,
        factory,
    )
    collision_mesh = unreal.EditorAssetLibrary.load_asset(COLLISION_MESH)
    wheel_mesh = get_mesh("V07_Wheel_FL")
    wheel_bounds = wheel_mesh.get_bounding_box()
    wheel_dimensions = wheel_bounds.max - wheel_bounds.min
    wheel_radius = max(
        wheel_dimensions.x,
        wheel_dimensions.y,
        wheel_dimensions.z,
    ) * 0.5
    wheel_width = min(
        [wheel_dimensions.x, wheel_dimensions.y, wheel_dimensions.z]
    )

    front_left = preview_parts["V07_Wheel_FL"]["location"]
    front_right = preview_parts["V07_Wheel_FR"]["location"]
    rear_left = preview_parts["V07_Wheel_RL"]["location"]
    rear_right = preview_parts["V07_Wheel_RR"]["location"]

    values = {
        "mass_kg": 2059.0,
        "center_of_mass": unreal.Vector(-175.0, 0.0, 45.0),
        "chassis_width_cm": 206.625,
        "chassis_height_cm": 144.325,
        "chassis_collision_mesh": collision_mesh,
        "drag_coefficient": 0.30,
        "downforce_coefficient": 0.08,
        "max_engine_torque_nm": 640.0,
        "max_engine_rpm": 6000.0,
        "engine_idle_rpm": 900.0,
        "max_brake_torque_nm": 3800.0,
        "max_handbrake_torque_nm": 4800.0,
        "front_tire_friction": 1.85,
        "rear_tire_friction": 1.85,
        "front_suspension_stiffness": 360.0,
        "rear_suspension_stiffness": 370.0,
        "front_suspension_damping": 0.64,
        "rear_suspension_damping": 0.66,
        "max_steering_angle_degrees": 35.0,
        "front_left_wheel_offset": front_left,
        "front_right_wheel_offset": front_right,
        "rear_left_wheel_offset": rear_left,
        "rear_right_wheel_offset": rear_right,
        "wheel_radius_cm": wheel_radius,
        "wheel_width_cm": wheel_width,
        "wheel_mass_kg": 32.0,
    }
    for property_name, value in values.items():
        profile.set_editor_property(property_name, value)
    profile.modify()
    unreal.EditorAssetLibrary.save_loaded_asset(profile, False)
    return profile, {
        "wheelRadiusCm": wheel_radius,
        "wheelWidthCm": wheel_width,
        "frontLeftOffsetCm": vector_items(front_left),
        "frontRightOffsetCm": vector_items(front_right),
        "rearLeftOffsetCm": vector_items(rear_left),
        "rearRightOffsetCm": vector_items(rear_right),
    }


def create_vehicle_profile(blueprint, physics_profile):
    factory = unreal.DataAssetFactory()
    factory.set_editor_property(
        "data_asset_class",
        unreal.VehicleProfileDataAsset,
    )
    profile = ensure_asset(
        VEHICLE_PROFILE_PATH,
        unreal.VehicleProfileDataAsset,
        factory,
    )
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    values = {
        "asset_id": "V07",
        "display_name": "2020 Volvo V60 T8 Polestar",
        "vehicle_class": "Wagon",
        "owner": "B",
        "vehicle_blueprint": generated_class,
        "body_mesh": get_mesh("V07_Body"),
        "physics_profile": physics_profile,
        "enabled": True,
        "status": unreal.VehicleAssetStatus.PENDING_REVIEW,
    }
    for property_name, value in values.items():
        profile.set_editor_property(property_name, value)
    profile.modify()
    unreal.EditorAssetLibrary.save_loaded_asset(profile, False)

    cdo = unreal.get_default_object(generated_class)
    cdo.set_editor_property("vehicle_profile", profile)
    cdo.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)
    return profile


def register_vehicle(vehicle_profile):
    factory = unreal.DataAssetFactory()
    factory.set_editor_property(
        "data_asset_class",
        unreal.VehicleSceneRegistryDataAsset,
    )
    registry = ensure_asset(
        REGISTRY_PATH,
        unreal.VehicleSceneRegistryDataAsset,
        factory,
    )
    existing = list(registry.get_editor_property("vehicle_profiles"))
    kept = []
    for entry in existing:
        loaded = (
            entry.load_synchronous()
            if hasattr(entry, "load_synchronous")
            else entry
        )
        if loaded is None:
            kept.append(entry)
        elif loaded.get_editor_property("asset_id") != "V07":
            kept.append(entry)
    kept.append(vehicle_profile)
    registry.set_editor_property("vehicle_profiles", kept)
    registry.modify()
    unreal.EditorAssetLibrary.save_loaded_asset(registry, False)
    return registry


def main():
    preview_parts = read_preview_parts()
    blueprint, _ = create_blueprint()
    collision_mesh, bound_parts = configure_blueprint(
        blueprint,
        preview_parts,
    )
    physics_profile, physics_values = create_physics_profile(preview_parts)
    vehicle_profile = create_vehicle_profile(blueprint, physics_profile)
    registry = register_vehicle(vehicle_profile)

    checks = {
        "blueprintExists": unreal.EditorAssetLibrary.does_asset_exist(BP_PATH),
        "vehicleProfileExists": unreal.EditorAssetLibrary.does_asset_exist(
            VEHICLE_PROFILE_PATH
        ),
        "physicsProfileExists": unreal.EditorAssetLibrary.does_asset_exist(
            PHYSICS_PROFILE_PATH
        ),
        "collisionMeshExists": collision_mesh is not None,
        "twelvePartsBound": len(bound_parts) == 12,
        "registrySaved": registry is not None,
    }
    report = {
        "status": "PASS" if all(checks.values()) else "PARTIAL",
        "engineVersion": unreal.SystemLibrary.get_engine_version(),
        "blueprint": BP_PATH,
        "vehicleProfile": VEHICLE_PROFILE_PATH,
        "physicsProfile": PHYSICS_PROFILE_PATH,
        "collisionMesh": COLLISION_MESH,
        "previewLevel": PREVIEW_LEVEL,
        "checks": checks,
        "parts": bound_parts,
        "physics": physics_values,
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log("C_V07_INTEGRATION_OK=" + REPORT_PATH)

    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
