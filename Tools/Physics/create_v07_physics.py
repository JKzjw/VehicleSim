"""Create V07's Chaos collision proxy, physics profile, and bindings."""

import json
import os

import unreal


SOURCE_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V07_Wagon/Collision/SM_V07_Collision"
)
PROXY_PATH = "/Game/VehicleSim/Data/Collision/SM_V07_PhysicsProxy"
PREVIEW_MATERIAL_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V07_Wagon/Collision/"
    "V07_CollisionPreview"
)
MATERIAL_SOURCE_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V07_Wagon/Materials/MI_V07_CarPaint_X"
)
PHYSICS_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V07"
)
VEHICLE_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V07"
)
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V07"
REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)
REPORT_PATH = "Docs/Reports/C/V07PhysicsIntegration.json"


def create_proxy():
    library = unreal.EditorAssetLibrary
    package_path = PROXY_PATH.rsplit("/", 1)[0]
    library.make_directory(package_path)
    source = library.load_asset(SOURCE_PATH)
    if not isinstance(source, unreal.StaticMesh):
        raise RuntimeError(f"Missing source collision {SOURCE_PATH}")

    preview_material = library.load_asset(PREVIEW_MATERIAL_PATH)
    if preview_material is None:
        preview_material = library.duplicate_asset(
            MATERIAL_SOURCE_PATH,
            PREVIEW_MATERIAL_PATH,
        )
    if preview_material is None:
        raise RuntimeError("Unable to create V07 collision preview material")
    library.save_loaded_asset(preview_material, False)
    source_materials = list(
        source.get_editor_property("static_materials")
    )
    for material in source_materials:
        material.set_editor_property(
            "material_interface",
            preview_material,
        )
    source.set_editor_property("static_materials", source_materials)
    library.save_loaded_asset(source, False)

    proxy = library.load_asset(PROXY_PATH)
    if proxy is None:
        proxy = library.duplicate_asset(SOURCE_PATH, PROXY_PATH)
    if not isinstance(proxy, unreal.StaticMesh):
        raise RuntimeError(f"Unable to create {PROXY_PATH}")

    proxy.modify()
    body_setup = proxy.get_editor_property("body_setup")
    body_setup.modify()
    agg_geom = body_setup.get_editor_property("agg_geom")
    box_specs = (
        (
            "V07_COL_Chassis",
            (-153.0, 0.0, 45.0),
            (430.0, 176.0, 64.0),
        ),
        (
            "V07_COL_Cabin",
            (-130.0, 0.0, 105.0),
            (315.0, 145.0, 70.0),
        ),
        (
            "V07_COL_Front",
            (35.0, 0.0, 45.0),
            (100.0, 130.0, 64.0),
        ),
        (
            "V07_COL_Rear",
            (-340.0, 0.0, 45.0),
            (100.0, 130.0, 64.0),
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
    proxy_materials = list(
        proxy.get_editor_property("static_materials")
    )
    for material in proxy_materials:
        material.set_editor_property(
            "material_interface",
            preview_material,
        )
    proxy.set_editor_property("static_materials", proxy_materials)
    library.save_loaded_asset(proxy, False)
    return proxy


def update_profile(proxy):
    profile = unreal.EditorAssetLibrary.load_asset(PHYSICS_PROFILE_PATH)
    if not isinstance(profile, unreal.VehiclePhysicsProfileDataAsset):
        raise RuntimeError(f"Missing {PHYSICS_PROFILE_PATH}")
    profile.modify()
    values = {
        "mass_kg": 2059.0,
        "center_of_mass": unreal.Vector(-175.0, 0.0, 45.0),
        "chassis_width_cm": 206.625,
        "chassis_height_cm": 144.325,
        "chassis_floor_clearance_cm": 13.0,
        "chassis_collision_mesh": proxy,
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
        "wheel_load_ratio": 0.5,
        "max_steering_angle_degrees": 35.0,
        "front_left_wheel_offset": unreal.Vector(
            -0.019,
            -79.059,
            33.428,
        ),
        "front_right_wheel_offset": unreal.Vector(
            0.019,
            79.107,
            33.4,
        ),
        "rear_left_wheel_offset": unreal.Vector(
            -286.667,
            -79.051,
            33.4,
        ),
        "rear_right_wheel_offset": unreal.Vector(
            -286.681,
            79.145,
            33.4,
        ),
        "wheel_radius_cm": 33.40000534057617,
        "wheel_width_cm": 25.077006340026855,
        "wheel_mass_kg": 32.0,
    }
    for property_name, value in values.items():
        profile.set_editor_property(property_name, value)
    unreal.EditorAssetLibrary.save_loaded_asset(profile, False)
    return profile


def update_vehicle_bindings(proxy, profile):
    vehicle_profile = unreal.EditorAssetLibrary.load_asset(
        VEHICLE_PROFILE_PATH
    )
    if vehicle_profile is None:
        raise RuntimeError(f"Missing {VEHICLE_PROFILE_PATH}")
    vehicle_profile.modify()
    vehicle_profile.set_editor_property("physics_profile", profile)
    vehicle_profile.set_editor_property(
        "parts",
        [
            make_part(
                unreal.VehiclePartId.BODY,
                "Body",
                unreal.VehiclePartMotionType.STATIC,
                unreal.VehicleMotionAxis.Z,
            ),
            make_part(
                unreal.VehiclePartId.DOOR_FL,
                "Door_FL",
                unreal.VehiclePartMotionType.HINGE,
                unreal.VehicleMotionAxis.Z,
                -70.0,
            ),
            make_part(
                unreal.VehiclePartId.DOOR_FR,
                "Door_FR",
                unreal.VehiclePartMotionType.HINGE,
                unreal.VehicleMotionAxis.Z,
                70.0,
            ),
            make_part(
                unreal.VehiclePartId.DOOR_RL,
                "Door_RL",
                unreal.VehiclePartMotionType.HINGE,
                unreal.VehicleMotionAxis.Z,
                -70.0,
            ),
            make_part(
                unreal.VehiclePartId.DOOR_RR,
                "Door_RR",
                unreal.VehiclePartMotionType.HINGE,
                unreal.VehicleMotionAxis.Z,
                70.0,
            ),
            make_part(
                unreal.VehiclePartId.HOOD,
                "Hood",
                unreal.VehiclePartMotionType.HINGE,
                unreal.VehicleMotionAxis.X,
                55.0,
            ),
            make_part(
                unreal.VehiclePartId.TRUNK,
                "Trunk",
                unreal.VehiclePartMotionType.HINGE,
                unreal.VehicleMotionAxis.X,
                80.0,
            ),
            make_part(
                unreal.VehiclePartId.WHEEL_FL,
                "Wheel_FL",
                unreal.VehiclePartMotionType.STEER_SPIN,
                unreal.VehicleMotionAxis.Y,
            ),
            make_part(
                unreal.VehiclePartId.WHEEL_FR,
                "Wheel_FR",
                unreal.VehiclePartMotionType.STEER_SPIN,
                unreal.VehicleMotionAxis.Y,
            ),
            make_part(
                unreal.VehiclePartId.WHEEL_RL,
                "Wheel_RL",
                unreal.VehiclePartMotionType.SPIN,
                unreal.VehicleMotionAxis.Y,
            ),
            make_part(
                unreal.VehiclePartId.WHEEL_RR,
                "Wheel_RR",
                unreal.VehiclePartMotionType.SPIN,
                unreal.VehicleMotionAxis.Y,
            ),
            make_part(
                unreal.VehiclePartId.STEERING_WHEEL,
                "SteeringWheel",
                unreal.VehiclePartMotionType.ROTATE,
                unreal.VehicleMotionAxis.X,
                180.0,
            ),
        ],
    )
    unreal.EditorAssetLibrary.save_loaded_asset(vehicle_profile, False)

    blueprint = unreal.EditorAssetLibrary.load_asset(BLUEPRINT_PATH)
    if blueprint is None:
        raise RuntimeError(f"Missing {BLUEPRINT_PATH}")
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    cdo.modify()
    cdo.set_editor_property("vehicle_profile", vehicle_profile)
    cdo.set_editor_property("wheel_radius_meters", 0.334)
    cdo.set_editor_property("max_front_wheel_steer_angle_degrees", 35.0)
    vehicle_root = cdo.get_editor_property("vehicle_root")
    if vehicle_root is None:
        raise RuntimeError("V07 VehicleRoot component is missing")
    vehicle_root.set_static_mesh(proxy)
    vehicle_root.set_collision_enabled(
        unreal.CollisionEnabled.QUERY_AND_PHYSICS
    )
    vehicle_root.set_collision_object_type(
        unreal.CollisionChannel.ECC_VEHICLE
    )
    vehicle_root.set_collision_response_to_all_channels(
        unreal.CollisionResponseType.ECR_BLOCK
    )
    vehicle_root.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)
    return vehicle_profile, blueprint


def make_part(
    part_id,
    component_name,
    motion,
    axis,
    max_value=0.0,
    enabled=True,
):
    part = unreal.VehiclePartDefinition()
    part.set_editor_property("part_id", part_id)
    part.set_editor_property("component_name", component_name)
    part.set_editor_property("motion_type", motion)
    part.set_editor_property("motion_axis", axis)
    part.set_editor_property("default_target", 0.0)
    part.set_editor_property("max_angle_degrees", max_value)
    part.set_editor_property("enabled", enabled)
    return part


def normalize_registry():
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
    if registry is None:
        raise RuntimeError(f"Missing {REGISTRY_PATH}")
    entries = []
    seen = set()
    for entry in registry.get_editor_property("vehicle_profiles"):
        loaded = (
            entry.load_synchronous()
            if hasattr(entry, "load_synchronous")
            else entry
        )
        if loaded is None:
            continue
        asset_id = str(loaded.get_editor_property("asset_id"))
        if asset_id in seen:
            continue
        seen.add(asset_id)
        entries.append(entry)
    registry.modify()
    registry.set_editor_property("vehicle_profiles", entries)
    unreal.EditorAssetLibrary.save_loaded_asset(registry, False)
    return registry, sorted(seen)


def main():
    proxy = create_proxy()
    profile = update_profile(proxy)
    vehicle_profile, blueprint = update_vehicle_bindings(proxy, profile)
    registry, registry_ids = normalize_registry()

    body_setup = proxy.get_editor_property("body_setup")
    agg_geom = body_setup.get_editor_property("agg_geom")
    box_count = len(agg_geom.get_editor_property("box_elems"))
    report = {
        "status": (
            "PASS"
            if box_count == 4 and "V07" in registry_ids
            else "FAIL"
        ),
        "blueprint": blueprint.get_path_name(),
        "vehicleProfile": vehicle_profile.get_path_name(),
        "physicsProfile": profile.get_path_name(),
        "collisionMesh": proxy.get_path_name(),
        "simpleCollisionBoxCount": box_count,
        "collisionTriangles": proxy.get_num_triangles(0),
        "registryAssetIds": registry_ids,
        "values": {
            "massKg": 2059.0,
            "centerOfMass": [-175.0, 0.0, 45.0],
            "chassisFloorClearanceCm": 13.0,
            "wheelRadiusCm": 33.40000534057617,
            "frontWheelX": -0.019,
            "rearWheelX": -286.667,
            "maxEngineTorqueNm": 640.0,
            "maxBrakeTorqueNm": 3800.0,
        },
    }
    report_path = os.path.join(
        unreal.Paths.project_dir(),
        REPORT_PATH,
    )
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    unreal.log(
        "V07_PHYSICS_CREATE="
        f"{report['status']} boxes={box_count} "
        f"registry={','.join(registry_ids)} report={report_path}"
    )
    if report["status"] != "PASS":
        raise RuntimeError("V07 physics integration failed")
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
