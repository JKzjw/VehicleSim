"""Create and bind the C-owned V05 Chaos physics profile."""

import unreal


ASSET_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V05"
VEHICLE_PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
COLLISION_MESH_PATH = (
    "/Game/VehicleSim/Data/Collision/"
    "SM_V05_PhysicsProxy.SM_V05_PhysicsProxy"
)


def split_asset_path(path):
    package_path, asset_name = path.rsplit("/", 1)
    return package_path, asset_name


def ensure_asset(path, asset_class, factory):
    existing = unreal.EditorAssetLibrary.load_asset(path)
    if existing:
        return existing

    package_path, asset_name = split_asset_path(path)
    unreal.EditorAssetLibrary.make_directory(package_path)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        package_path,
        asset_class,
        factory,
    )


def register_vehicle_profile(vehicle_profile):
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
    if registry is None:
        raise RuntimeError(f"Missing {REGISTRY_PATH}")

    entries = list(registry.get_editor_property("vehicle_profiles"))
    if not any(
        entry.get_asset_name() == "DA_VehicleProfile_V05"
        for entry in entries
        if hasattr(entry, "get_asset_name")
    ):
        entries.append(vehicle_profile)
    registry.modify()
    registry.set_editor_property("vehicle_profiles", entries)
    unreal.EditorAssetLibrary.save_loaded_asset(registry, False)


def main():
    factory = unreal.DataAssetFactory()
    factory.set_editor_property(
        "data_asset_class",
        unreal.VehiclePhysicsProfileDataAsset,
    )
    profile = ensure_asset(
        ASSET_PATH,
        unreal.VehiclePhysicsProfileDataAsset,
        factory,
    )
    if profile is None:
        raise RuntimeError(f"Failed to create {ASSET_PATH}")

    collision_mesh = unreal.EditorAssetLibrary.load_asset(COLLISION_MESH_PATH)
    if collision_mesh is None:
        raise RuntimeError(f"Missing collision mesh {COLLISION_MESH_PATH}")

    # V05 uses the Bugatti Chiron Super Sport 300+ visual reference and the
    # four collision boxes authored by B. Chaos' force-based wheel model loses
    # ground contact at the source car's 1600 Nm torque, so this prototype is
    # calibrated to the highest repeated-isolation-test value (900 Nm).
    values = {
        "mass_kg": 1995.0,
        "center_of_mass": unreal.Vector(20.0, 0.0, 25.0),
        "chassis_width_cm": 214.1699,
        "chassis_height_cm": 115.7407,
        "chassis_floor_clearance_cm": 12.0,
        "chassis_collision_mesh": collision_mesh,
        "drag_coefficient": 0.35,
        "downforce_coefficient": 0.18,
        "max_engine_torque_nm": 900.0,
        "max_engine_rpm": 6900.0,
        "engine_idle_rpm": 1000.0,
        "max_brake_torque_nm": 4800.0,
        "max_handbrake_torque_nm": 6000.0,
        "front_tire_friction": 1.2,
        "rear_tire_friction": 1.4,
        "front_suspension_stiffness": 700.0,
        "rear_suspension_stiffness": 760.0,
        "front_suspension_damping": 0.72,
        "rear_suspension_damping": 0.75,
        "wheel_load_ratio": 0.5,
        "max_steering_angle_degrees": 18.0,
        "front_left_wheel_offset": unreal.Vector(140.365, -85.677, 33.689),
        "front_right_wheel_offset": unreal.Vector(140.365, 85.677, 33.689),
        "rear_left_wheel_offset": unreal.Vector(-125.710, -81.994, 35.109),
        "rear_right_wheel_offset": unreal.Vector(-125.710, 81.994, 35.109),
        "wheel_radius_cm": 34.399,
        "wheel_width_cm": 28.0,
        "wheel_mass_kg": 34.0,
    }
    profile.modify()
    for property_name, value in values.items():
        profile.set_editor_property(property_name, value)
    unreal.EditorAssetLibrary.save_loaded_asset(profile, False)

    vehicle_profile = unreal.EditorAssetLibrary.load_asset(
        VEHICLE_PROFILE_PATH
    )
    if vehicle_profile is None:
        raise RuntimeError(f"Missing {VEHICLE_PROFILE_PATH}")
    vehicle_profile.modify()
    vehicle_profile.set_editor_property("physics_profile", profile)
    unreal.EditorAssetLibrary.save_loaded_asset(vehicle_profile, False)
    register_vehicle_profile(vehicle_profile)

    blueprint = unreal.EditorAssetLibrary.load_asset(BLUEPRINT_PATH)
    if blueprint is None:
        raise RuntimeError(f"Missing {BLUEPRINT_PATH}")
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        raise RuntimeError(f"Cannot generate class for {BLUEPRINT_PATH}")
    cdo = unreal.get_default_object(generated_class)
    cdo.modify()
    cdo.set_editor_property("vehicle_profile", vehicle_profile)
    cdo.set_editor_property("wheel_radius_meters", 0.34399)
    cdo.set_editor_property("max_front_wheel_steer_angle_degrees", 18.0)
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)

    unreal.log(
        "V05_PHYSICS_PROFILE_OK="
        f"{profile.get_path_name()} "
        f"vehicle_profile={vehicle_profile.get_path_name()} "
        f"blueprint={blueprint.get_path_name()} "
        f"collision={collision_mesh.get_path_name()} "
        f"registry={REGISTRY_PATH}"
    )


main()
