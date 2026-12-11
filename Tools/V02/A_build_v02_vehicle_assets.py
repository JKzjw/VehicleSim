"""Create V02 Blueprint, profile, physics profile and registry entry."""

from __future__ import annotations

import json
from pathlib import Path

import unreal


PROJECT_DIR = Path(unreal.Paths.project_dir())
REPORT_FILE = (
    PROJECT_DIR
    / "Docs"
    / "Reports"
    / "A"
    / "V02_Impala_2026-12-11"
    / "V02_VehicleAssets_2026-12-11.json"
)

ASSET_LIBRARY = unreal.EditorAssetLibrary
SUBOBJECT_SUBSYSTEM = unreal.get_engine_subsystem(
    unreal.SubobjectDataSubsystem
)
SUBOBJECT_LIBRARY = unreal.SubobjectDataBlueprintFunctionLibrary

MESH_PATH = "/Game/VehicleSim/Art/Vehicles/V02_Impala/Meshes"
COLLISION_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V02_Impala/Collision/SM_V02_Collision"
)
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V02"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V02"
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V02"
REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)
TEMPLATE_BLUEPRINT = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01"
TEMPLATE_PROFILE = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V01"
TEMPLATE_PHYSICS = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V01"

PARTS = {
    "Body": "SM_V02_Body",
    "Door_FL": "SM_V02_Door_FL",
    "Door_FR": "SM_V02_Door_FR",
    "Door_RL": "SM_V02_Door_RL",
    "Door_RR": "SM_V02_Door_RR",
    "Hood": "SM_V02_Hood",
    "Trunk": "SM_V02_Trunk",
    "SteeringWheel": "SM_V02_SteeringWheel",
    "Wheel_FL": "SM_V02_Wheel_FL",
    "Wheel_FR": "SM_V02_Wheel_FR",
    "Wheel_RL": "SM_V02_Wheel_RL",
    "Wheel_RR": "SM_V02_Wheel_RR",
}

PIVOT_LOCATIONS = {
    "Hinge_Door_FL": (105.198, -98.142, 105.692),
    "Hinge_Door_FR": (105.198, 110.442, 96.279),
    "Hinge_Door_RL": (-0.004, -104.708, 103.590),
    "Hinge_Door_RR": (-0.003, 111.019, 103.590),
    "Hinge_Hood": (101.675, 3.156, 115.031),
    "Hinge_Trunk": (-176.376, 3.090, 123.007),
    "SteeringWheelPivot": (59.108, -38.113, 103.223),
    "WheelFL_Steer": (189.905, -88.960, 36.385),
    "WheelFR_Steer": (189.905, 94.881, 36.385),
    "WheelRL_Spin": (-134.453, -88.960, 36.556),
    "WheelRR_Spin": (-134.453, 94.881, 36.556),
}

BODY_LOCATION = (0.0, 3.162, 0.0)

PHYSICS_VALUES = {
    "mass_kg": 1810.0,
    "center_of_mass": unreal.Vector(18.0, 0.0, 52.0),
    "chassis_width_cm": 203.0,
    "chassis_height_cm": 138.0,
    "chassis_floor_clearance_cm": 18.0,
    "center_chassis_collision_x": False,
    "chassis_collision_center_x_cm": 0.0,
    "drag_coefficient": 0.46,
    "downforce_coefficient": 0.04,
    "max_engine_torque_nm": 475.0,
    "max_engine_rpm": 5000.0,
    "engine_idle_rpm": 700.0,
    "max_brake_torque_nm": 2500.0,
    "max_handbrake_torque_nm": 3600.0,
    "front_tire_friction": 1.65,
    "rear_tire_friction": 1.55,
    "front_suspension_stiffness": 320.0,
    "rear_suspension_stiffness": 350.0,
    "front_suspension_damping": 0.61,
    "rear_suspension_damping": 0.64,
    "wheel_load_ratio": 0.5,
    "max_steering_angle_degrees": 35.0,
    "front_left_wheel_offset": unreal.Vector(189.905, -88.960, 36.385),
    "front_right_wheel_offset": unreal.Vector(189.905, 94.881, 36.385),
    "rear_left_wheel_offset": unreal.Vector(-134.453, -88.960, 36.556),
    "rear_right_wheel_offset": unreal.Vector(-134.453, 94.881, 36.556),
    "wheel_radius_cm": 36.385,
    "wheel_width_cm": 24.264,
    "wheel_mass_kg": 22.0,
}


def ensure_asset(path, asset_class, factory, template=None):
    existing = ASSET_LIBRARY.load_asset(path)
    if existing is not None:
        return existing
    if template is not None:
        duplicated = ASSET_LIBRARY.duplicate_asset(template, path)
        if duplicated is None:
            raise RuntimeError(f"Unable to duplicate {template} to {path}")
        return duplicated
    package_path, name = path.rsplit("/", 1)
    ASSET_LIBRARY.make_directory(package_path)
    created = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name,
        package_path,
        asset_class,
        factory,
    )
    if created is None:
        raise RuntimeError(f"Unable to create {path}")
    return created


def component_map(blueprint):
    handles = SUBOBJECT_SUBSYSTEM.k2_gather_subobject_data_for_blueprint(
        blueprint
    )
    result = {}
    for handle in handles:
        data = SUBOBJECT_SUBSYSTEM.k2_find_subobject_data_from_handle(handle)
        if data is None:
            continue
        name = str(SUBOBJECT_LIBRARY.get_variable_name(data))
        result[name] = SUBOBJECT_LIBRARY.get_object_for_blueprint(
            data,
            blueprint,
        )
    return result


def vector(values):
    return unreal.Vector(*values)


def set_component_transform(component, location=(0.0, 0.0, 0.0)):
    component.modify()
    component.set_relative_location(vector(location), False, False)
    component.set_relative_rotation(unreal.Rotator(), False, False)
    component.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))


def make_part(
    part_id,
    component_name,
    motion_type,
    motion_axis,
    max_angle=0.0,
):
    part = unreal.VehiclePartDefinition()
    part.set_editor_property("part_id", part_id)
    part.set_editor_property("component_name", unreal.Name(component_name))
    part.set_editor_property("motion_type", motion_type)
    part.set_editor_property("motion_axis", motion_axis)
    part.set_editor_property("default_target", 0.0)
    part.set_editor_property("max_angle_degrees", max_angle)
    part.set_editor_property("enabled", True)
    return part


def build_profile_parts():
    return [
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
            -68.0,
        ),
        make_part(
            unreal.VehiclePartId.DOOR_FR,
            "Door_FR",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            68.0,
        ),
        make_part(
            unreal.VehiclePartId.DOOR_RL,
            "Door_RL",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            -62.0,
        ),
        make_part(
            unreal.VehiclePartId.DOOR_RR,
            "Door_RR",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            62.0,
        ),
        make_part(
            unreal.VehiclePartId.HOOD,
            "Hood",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Y,
            -52.0,
        ),
        make_part(
            unreal.VehiclePartId.TRUNK,
            "Trunk",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Y,
            58.0,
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
    ]


def unique_profiles(entries):
    output = []
    seen = set()
    for entry in entries:
        profile = (
            entry.load_synchronous()
            if hasattr(entry, "load_synchronous")
            else entry
        )
        if not isinstance(profile, unreal.VehicleProfileDataAsset):
            continue
        path = profile.get_path_name()
        if path not in seen:
            seen.add(path)
            output.append(profile)
    return output


def main():
    collision = ASSET_LIBRARY.load_asset(COLLISION_PATH)
    if not isinstance(collision, unreal.StaticMesh):
        raise RuntimeError(f"Missing collision proxy {COLLISION_PATH}")

    blueprint = ensure_asset(
        BLUEPRINT_PATH,
        unreal.Blueprint,
        None,
        TEMPLATE_BLUEPRINT,
    )
    if not isinstance(blueprint, unreal.Blueprint):
        raise RuntimeError("BP_Vehicle_V02 is not a Blueprint")
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    components = component_map(blueprint)

    bindings = {}
    for component_name, asset_name in PARTS.items():
        component = components.get(component_name)
        mesh = ASSET_LIBRARY.load_asset(f"{MESH_PATH}/{asset_name}")
        if not isinstance(component, unreal.StaticMeshComponent):
            raise RuntimeError(f"Missing component {component_name}")
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Missing mesh {asset_name}")
        component.modify()
        component.set_static_mesh(mesh)
        component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        component.set_editor_property("reverse_culling", False)
        component.set_cast_shadow(True)
        component.set_visibility(True, True)
        bindings[component_name] = mesh.get_path_name()

    for component_name, location in PIVOT_LOCATIONS.items():
        component = components.get(component_name)
        if component is None:
            raise RuntimeError(f"Missing pivot {component_name}")
        set_component_transform(component, location)

    set_component_transform(components["Body"], BODY_LOCATION)
    for mesh_name in (
        "Door_FL",
        "Door_FR",
        "Door_RL",
        "Door_RR",
        "Hood",
        "Trunk",
        "SteeringWheel",
        "Wheel_FL",
        "Wheel_FR",
        "Wheel_RL",
        "Wheel_RR",
    ):
        set_component_transform(components[mesh_name])
    set_component_transform(components["WheelFL_Spin"])
    set_component_transform(components["WheelFR_Spin"])
    set_component_transform(components["VisualRoot"])

    root = components.get("VehicleRoot")
    if not isinstance(root, unreal.StaticMeshComponent):
        raise RuntimeError("VehicleRoot is not a StaticMeshComponent")
    root.modify()
    root.set_static_mesh(collision)
    root.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    root.set_collision_profile_name(unreal.Name("BlockAll"))
    root.set_visibility(False, True)
    root.set_hidden_in_game(True, True)

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        raise RuntimeError("BP_Vehicle_V02 generated class is missing")
    cdo = unreal.get_default_object(generated_class)
    cdo.modify()
    cdo.set_editor_property("max_front_wheel_steer_angle_degrees", 35.0)
    cdo.set_editor_property("wheel_radius_meters", 0.36385)
    cdo.set_editor_property("steering_wheel_rotation_multiplier", 10.0)
    cdo.set_editor_property("wheel_spin_direction", -1.0)

    physics = ensure_asset(
        PHYSICS_PATH,
        unreal.VehiclePhysicsProfileDataAsset,
        unreal.DataAssetFactory(),
        TEMPLATE_PHYSICS,
    )
    if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
        raise RuntimeError("DA_VehiclePhysics_V02 is invalid")
    physics.modify()
    for property_name, value in PHYSICS_VALUES.items():
        physics.set_editor_property(property_name, value)
    physics.set_editor_property("chassis_collision_mesh", collision)
    ASSET_LIBRARY.save_loaded_asset(physics, False)

    profile = ensure_asset(
        PROFILE_PATH,
        unreal.VehicleProfileDataAsset,
        unreal.DataAssetFactory(),
        TEMPLATE_PROFILE,
    )
    if not isinstance(profile, unreal.VehicleProfileDataAsset):
        raise RuntimeError("DA_VehicleProfile_V02 is invalid")
    profile.modify()
    profile.set_editor_property("asset_id", unreal.Name("V02"))
    profile.set_editor_property(
        "display_name",
        unreal.Text("1967 Chevrolet Impala"),
    )
    profile.set_editor_property("vehicle_class", unreal.Name("Sedan"))
    profile.set_editor_property("owner", unreal.Name("A"))
    profile.set_editor_property("vehicle_blueprint", generated_class)
    profile.set_editor_property(
        "body_mesh",
        ASSET_LIBRARY.load_asset(f"{MESH_PATH}/SM_V02_Body"),
    )
    profile.set_editor_property("physics_profile", physics)
    profile.set_editor_property("parts", build_profile_parts())
    profile.set_editor_property("enabled", True)
    profile.set_editor_property(
        "status",
        unreal.VehicleAssetStatus.PENDING_REVIEW,
    )

    cdo.set_editor_property("vehicle_profile", profile)
    cdo.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    ASSET_LIBRARY.save_loaded_asset(profile, False)
    ASSET_LIBRARY.save_loaded_asset(blueprint, False)

    registry = ASSET_LIBRARY.load_asset(REGISTRY_PATH)
    if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
        raise RuntimeError(f"Missing registry {REGISTRY_PATH}")
    profiles = unique_profiles(
        registry.get_editor_property("vehicle_profiles")
    )
    profiles = [
        entry
        for entry in profiles
        if entry.get_name() != "DA_VehicleProfile_V02"
    ]
    profiles.append(profile)
    registry.modify()
    registry.set_editor_property("vehicle_profiles", profiles)
    ASSET_LIBRARY.save_loaded_asset(registry, False)

    ids = sorted(
        str(item.get_editor_property("asset_id")) for item in profiles
    )
    components_bound = [
        component.get_name()
        for component in cdo.get_components_by_class(
            unreal.StaticMeshComponent
        )
        if component.get_name() != "VehicleRoot"
        and component.get_editor_property("static_mesh")
        and "/V02_Impala/" in component.get_editor_property(
            "static_mesh"
        ).get_path_name()
    ]
    report = {
        "status": (
            "PASS"
            if len(bindings) == 12
            and len(components_bound) == 12
            and "V02" in ids
            and ids.count("V02") == 1
            else "FAIL"
        ),
        "blueprint": blueprint.get_path_name(),
        "profile": profile.get_path_name(),
        "physicsProfile": physics.get_path_name(),
        "registry": registry.get_path_name(),
        "bindings": bindings,
        "componentBindings": sorted(components_bound),
        "pivotLocations": {
            name: list(values) for name, values in PIVOT_LOCATIONS.items()
        },
        "profilePartCount": len(profile.get_editor_property("parts")),
        "physicsValues": {
            key: (
                [value.x, value.y, value.z]
                if isinstance(value, unreal.Vector)
                else value
            )
            for key, value in PHYSICS_VALUES.items()
        },
        "registryVehicleIds": ids,
        "profileStatusBeforeFormalVerification": "PENDING_REVIEW",
    }
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"V02_VEHICLE_ASSETS={report['status']} report={REPORT_FILE}"
    )
    if report["status"] != "PASS":
        raise RuntimeError(f"V02 vehicle asset build failed: {report}")


main()
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
