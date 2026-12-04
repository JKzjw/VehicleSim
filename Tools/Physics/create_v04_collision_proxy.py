"""Create a C-owned V04 physics proxy with a simple box collider."""

import unreal


SOURCE_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V04_Pickup/Collision/"
    "SM_V04_Collision"
)
DESTINATION_PATH = (
    "/Game/VehicleSim/Data/Collision/SM_V04_PhysicsProxy"
)
PHYSICS_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V04"
)


def main():
    asset_library = unreal.EditorAssetLibrary
    package_path = DESTINATION_PATH.rsplit("/", 1)[0]
    asset_library.make_directory(package_path)
    source = asset_library.load_asset(SOURCE_PATH)
    if not isinstance(source, unreal.StaticMesh):
        raise RuntimeError(f"Missing source static mesh {SOURCE_PATH}")

    proxy = asset_library.load_asset(DESTINATION_PATH)
    if proxy is None:
        proxy = asset_library.duplicate_asset(SOURCE_PATH, DESTINATION_PATH)
    if not isinstance(proxy, unreal.StaticMesh):
        raise RuntimeError(f"Failed to create {DESTINATION_PATH}")

    proxy.modify()
    asset_library.save_loaded_asset(proxy, False)

    static_mesh_subsystem = unreal.get_editor_subsystem(
        unreal.StaticMeshEditorSubsystem
    )
    # The imported source proxy carries stale convex hulls with invalid
    # transforms. Rebuild it deterministically as a single chassis box.
    removed = static_mesh_subsystem.remove_collisions(proxy)
    unreal.log(f"V04_PHYSICS_COLLISIONS_REMOVED={removed}")
    box_index = static_mesh_subsystem.add_simple_collisions_with_notification(
        proxy,
        unreal.ScriptCollisionShapeType.BOX,
        True,
    )
    unreal.log(f"V04_PHYSICS_BOX_COLLISION_INDEX={box_index}")
    collision_count = (
        static_mesh_subsystem.get_simple_collision_count(proxy)
    )
    if collision_count <= 0:
        raise RuntimeError("V04 physics proxy has no simple collision")
    asset_library.save_loaded_asset(proxy, False)

    bounds = proxy.get_bounding_box()
    unreal.log(
        "V04_PHYSICS_PROXY_BOUNDS="
        f"min=({bounds.min.x:.3f},{bounds.min.y:.3f},{bounds.min.z:.3f}) "
        f"max=({bounds.max.x:.3f},{bounds.max.y:.3f},{bounds.max.z:.3f})"
    )

    physics_profile = asset_library.load_asset(PHYSICS_PROFILE_PATH)
    if physics_profile is None:
        raise RuntimeError(f"Missing {PHYSICS_PROFILE_PATH}")
    physics_profile.set_editor_property(
        "chassis_collision_mesh",
        proxy,
    )
    physics_profile.modify()
    asset_library.save_loaded_asset(physics_profile, False)

    unreal.log(
        "V04_PHYSICS_COLLISION_OK="
        f"{proxy.get_path_name()} simpleCollision={collision_count}"
    )


main()
