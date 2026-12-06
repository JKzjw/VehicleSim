"""Create V06's Chaos collision proxy, physics profile, and bindings."""

import json
import os

import unreal


SOURCE_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V06_MPV/Collision/SM_V06_Collision"
)
PROXY_PATH = "/Game/VehicleSim/Data/Collision/SM_V06_PhysicsProxy"
PHYSICS_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V06"
)
VEHICLE_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V06"
)
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V06"
REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)
REPORT_PATH = "Docs/Reports/C/V06PhysicsIntegration.json"


def split_asset_path(path):
    package_path, asset_name = path.rsplit("/", 1)
    return package_path, asset_name


def ensure_data_asset(path, asset_class):
    existing = unreal.EditorAssetLibrary.load_asset(path)
    if existing:
        return existing
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", asset_class)
    package_path, asset_name = split_asset_path(path)
    unreal.EditorAssetLibrary.make_directory(package_path)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        package_path,
        asset_class,
        factory,
    )


def create_proxy():
    library = unreal.EditorAssetLibrary
    package_path = PROXY_PATH.rsplit("/", 1)[0]
    library.make_directory(package_path)
    source = library.load_asset(SOURCE_PATH)
    if not isinstance(source, unreal.StaticMesh):
        raise RuntimeError(f"Missing source collision {SOURCE_PATH}")

    proxy = library.load_asset(PROXY_PATH)
    if proxy is None:
        proxy = library.duplicate_asset(SOURCE_PATH, PROXY_PATH)
    if not isinstance(proxy, unreal.StaticMesh):
        raise RuntimeError(f"Unable to create {PROXY_PATH}")

    proxy.modify()
    body_setup = proxy.get_editor_property("body_setup")
    body_setup.modify()
    agg_geom = body_setup.get_editor_property("agg_geom")
    bounds = proxy.get_bounding_box()
    length = bounds.max.x - bounds.min.x
    width = bounds.max.y - bounds.min.y
    box_specs = (
        (
            "V06_COL_Chassis",
            (1.0, 0.0, 52.0),
            (length * 0.92, width * 0.82, 70.0),
        ),
        (
            "V06_COL_Cabin",
            (1.0, 0.0, 105.0),
            (length * 0.74, width * 0.70, 70.0),
        ),
        (
            "V06_COL_Front",
            (bounds.max.x - 42.0, 0.0, 54.0),
            (130.0, width * 0.62, 74.0),
        ),
        (
            "V06_COL_Rear",
            (bounds.min.x + 42.0, 0.0, 54.0),
            (130.0, width * 0.62, 74.0),
        ),
    )
    boxes = []
    for name, center, dimensions in box_specs:
        box = unreal.KBoxElem()
        box.set_editor_property("name", name)
        box.set_editor_property("center", unreal.Vector(*center))
        box.set_editor_property("x", dimensions[0])
        box.set_editor_property("y", dimensions[1])
        box.set_editor_property("z", dimensions[2])
        box.set_editor_property(
            "collision_enabled",
            unreal.CollisionEnabled.QUERY_AND_PHYSICS,
        )
        box.set_editor_property("contribute_to_mass", True)
        boxes.append(box)
    agg_geom.set_editor_property("box_elems", boxes)
    agg_geom.set_editor_property("convex_elems", [])
    body_setup.set_editor_property("agg_geom", agg_geom)
    body_setup.set_editor_property(
        "collision_trace_flag",
        unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX,
    )
    library.save_loaded_asset(proxy, False)
    return proxy


def register_profile(vehicle_profile):
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
    if registry is None:
        raise RuntimeError(f"Missing {REGISTRY_PATH}")
    entries = list(registry.get_editor_property("vehicle_profiles"))
    entries = [
        entry
        for entry in entries
        if not (
            hasattr(entry, "get_asset_name")
            and entry.get_asset_name() == "DA_VehicleProfile_V06"
        )
    ]
    entries.append(vehicle_profile)
    registry.modify()
    registry.set_editor_property("vehicle_profiles", entries)
    unreal.EditorAssetLibrary.save_loaded_asset(registry, False)


def main():
    proxy = create_proxy()
    profile = ensure_data_asset(
        PHYSICS_PROFILE_PATH,
        unreal.VehiclePhysicsProfileDataAsset,
    )
    if profile is None:
        raise RuntimeError(f"Unable to create {PHYSICS_PROFILE_PATH}")

    values = {
        "mass_kg": 2100.0,
        "center_of_mass": unreal.Vector(13.579, 0.0, 45.0),
        "chassis_width_cm": 220.018,
        "chassis_height_cm": 128.0,
        "chassis_floor_clearance_cm": 13.0,
        "chassis_collision_mesh": proxy,
        "drag_coefficient": 0.38,
        "downforce_coefficient": 0.10,
        "max_engine_torque_nm": 700.0,
        "max_engine_rpm": 6000.0,
        "engine_idle_rpm": 900.0,
        "max_brake_torque_nm": 4200.0,
        "max_handbrake_torque_nm": 6000.0,
        "front_tire_friction": 1.4,
        "rear_tire_friction": 1.5,
        "front_suspension_stiffness": 650.0,
        "rear_suspension_stiffness": 700.0,
        "front_suspension_damping": 0.70,
        "rear_suspension_damping": 0.73,
        "wheel_load_ratio": 0.5,
        "max_steering_angle_degrees": 30.0,
        "front_left_wheel_offset": unreal.Vector(
            163.579,
            -84.980,
            37.277,
        ),
        "front_right_wheel_offset": unreal.Vector(
            163.579,
            84.980,
            37.277,
        ),
        "rear_left_wheel_offset": unreal.Vector(
            -136.421,
            -84.980,
            37.277,
        ),
        "rear_right_wheel_offset": unreal.Vector(
            -136.421,
            84.980,
            37.277,
        ),
        "wheel_radius_cm": 37.277,
        "wheel_width_cm": 23.611,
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
    register_profile(vehicle_profile)

    blueprint = unreal.EditorAssetLibrary.load_asset(BLUEPRINT_PATH)
    if blueprint is None:
        raise RuntimeError(f"Missing {BLUEPRINT_PATH}")
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    cdo.modify()
    cdo.set_editor_property("vehicle_profile", vehicle_profile)
    cdo.set_editor_property("wheel_radius_meters", 0.37277)
    cdo.set_editor_property("max_front_wheel_steer_angle_degrees", 30.0)
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)

    body_setup = proxy.get_editor_property("body_setup")
    agg_geom = body_setup.get_editor_property("agg_geom")
    box_count = len(agg_geom.get_editor_property("box_elems"))
    report = {
        "status": "PASS" if box_count == 4 else "FAIL",
        "physicsProfile": profile.get_path_name(),
        "vehicleProfile": vehicle_profile.get_path_name(),
        "blueprint": blueprint.get_path_name(),
        "collisionMesh": proxy.get_path_name(),
        "collisionTriangles": proxy.get_num_triangles(0),
        "simpleCollisionBoxCount": box_count,
        "values": {
            "massKg": 2100.0,
            "centerOfMass": [13.579, 0.0, 45.0],
            "chassisFloorClearanceCm": 13.0,
            "wheelRadiusCm": 37.277,
            "frontWheelX": 163.579,
            "rearWheelX": -136.421,
            "maxEngineTorqueNm": 700.0,
            "maxBrakeTorqueNm": 4200.0,
        },
    }
    report_path = os.path.join(unreal.Paths.project_dir(), REPORT_PATH)
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    unreal.log(
        "V06_PHYSICS_CREATE="
        f"{report['status']} report={report_path} "
        f"boxes={box_count} collision={proxy.get_path_name()}"
    )
    if report["status"] != "PASS":
        raise RuntimeError("V06 physics integration did not create four boxes")
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
