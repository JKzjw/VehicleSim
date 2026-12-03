"""Create or update the C-owned V04 Chaos physics profile."""

import unreal


ASSET_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V04"
)
VEHICLE_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V04"
)
COLLISION_MESH_PATH = (
    "/Game/VehicleSim/Data/Collision/"
    "SM_V04_PhysicsProxy.SM_V04_PhysicsProxy"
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

    collision_mesh = unreal.EditorAssetLibrary.load_asset(
        COLLISION_MESH_PATH
    )
    if collision_mesh is None:
        raise RuntimeError(f"Missing collision mesh {COLLISION_MESH_PATH}")

    values = {
        "mass_kg": 2700.0,
        "center_of_mass": unreal.Vector(-180.0, 0.0, 50.0),
        "chassis_width_cm": 190.0,
        "chassis_height_cm": 155.0,
        "chassis_collision_mesh": collision_mesh,
        "drag_coefficient": 0.42,
        "downforce_coefficient": 0.12,
        "max_engine_torque_nm": 420.0,
        "max_engine_rpm": 4500.0,
        "engine_idle_rpm": 900.0,
        "max_brake_torque_nm": 2200.0,
        "max_handbrake_torque_nm": 3600.0,
        "front_tire_friction": 1.8,
        "rear_tire_friction": 1.8,
        "front_suspension_stiffness": 340.0,
        "rear_suspension_stiffness": 380.0,
        "front_suspension_damping": 0.62,
        "rear_suspension_damping": 0.66,
        "max_steering_angle_degrees": 35.0,
    }
    for property_name, value in values.items():
        profile.set_editor_property(property_name, value)
    profile.modify()
    unreal.EditorAssetLibrary.save_loaded_asset(profile, False)

    vehicle_profile = unreal.EditorAssetLibrary.load_asset(
        VEHICLE_PROFILE_PATH
    )
    if vehicle_profile is None:
        raise RuntimeError(f"Missing {VEHICLE_PROFILE_PATH}")
    vehicle_profile.set_editor_property("physics_profile", profile)
    vehicle_profile.modify()
    unreal.EditorAssetLibrary.save_loaded_asset(vehicle_profile, False)
    unreal.log(
        "V04_PHYSICS_PROFILE_OK="
        f"{profile.get_path_name()} "
        f"vehicle_profile={vehicle_profile.get_path_name()}"
    )


main()
