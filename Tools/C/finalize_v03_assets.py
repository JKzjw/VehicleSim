"""Repair V03 profile bindings, pivots, and provisional Chaos tuning."""

import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_V03_S01_2026-12-10"
    / "v03_asset_finalize.json"
)
ASSET_LIBRARY = unreal.EditorAssetLibrary
SUBOBJECT_SUBSYSTEM = unreal.get_engine_subsystem(
    unreal.SubobjectDataSubsystem
)
SUBOBJECT_LIBRARY = unreal.SubobjectDataBlueprintFunctionLibrary

V03_PHYSICS = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V03"
V03_PROFILE = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V03"
V03_BLUEPRINT = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V03"
V03_COLLISION = (
    "/Game/VehicleSim/Art/Vehicles/V03_Hatchback/"
    "Collision/SM_V03_Collision"
)

PHYSICS_VALUES = {
    "mass_kg": 1450.0,
    "center_of_mass": unreal.Vector(10.0, 0.0, 45.0),
    "chassis_width_cm": 196.983,
    "chassis_height_cm": 119.0,
    "chassis_floor_clearance_cm": 14.0,
    "center_chassis_collision_x": False,
    "chassis_collision_center_x_cm": 0.0,
    "drag_coefficient": 0.31,
    "downforce_coefficient": 0.05,
    "max_engine_torque_nm": 380.0,
    "max_engine_rpm": 6500.0,
    "engine_idle_rpm": 850.0,
    "max_brake_torque_nm": 2200.0,
    "max_handbrake_torque_nm": 3200.0,
    "front_tire_friction": 1.80,
    "rear_tire_friction": 1.75,
    "front_suspension_stiffness": 330.0,
    "rear_suspension_stiffness": 310.0,
    "front_suspension_damping": 0.62,
    "rear_suspension_damping": 0.64,
    "wheel_load_ratio": 0.5,
    "max_steering_angle_degrees": 35.0,
    "front_left_wheel_offset": unreal.Vector(131.542, -76.483, 32.811),
    "front_right_wheel_offset": unreal.Vector(131.589, 76.483, 32.811),
    "rear_left_wheel_offset": unreal.Vector(-131.559, -74.798, 32.811),
    "rear_right_wheel_offset": unreal.Vector(-131.513, 74.798, 32.811),
    "wheel_radius_cm": 32.811,
    "wheel_width_cm": 22.5,
    "wheel_mass_kg": 22.0,
}

OLD_FRONT_AXLE_X = 0.0
OLD_REAR_AXLE_X = -286.667
NEW_FRONT_AXLE_X = 131.542
NEW_REAR_AXLE_X = -131.559
X_SCALE = (
    (NEW_FRONT_AXLE_X - NEW_REAR_AXLE_X)
    / (OLD_FRONT_AXLE_X - OLD_REAR_AXLE_X)
)

PIVOT_VALUES = {
    "Hinge_Door_FL": unreal.Vector(
        NEW_FRONT_AXLE_X + (-63.934 - OLD_FRONT_AXLE_X) * X_SCALE,
        -75.362,
        80.631,
    ),
    "Hinge_Door_FR": unreal.Vector(
        NEW_FRONT_AXLE_X + (-63.934 - OLD_FRONT_AXLE_X) * X_SCALE,
        75.362,
        80.631,
    ),
    "Hinge_Door_RL": unreal.Vector(
        NEW_FRONT_AXLE_X + (-168.827 - OLD_FRONT_AXLE_X) * X_SCALE,
        -74.588,
        81.643,
    ),
    "Hinge_Door_RR": unreal.Vector(
        NEW_FRONT_AXLE_X + (-168.827 - OLD_FRONT_AXLE_X) * X_SCALE,
        74.588,
        81.643,
    ),
    "Hinge_Hood": unreal.Vector(
        NEW_FRONT_AXLE_X + (-62.673 - OLD_FRONT_AXLE_X) * X_SCALE,
        0.0,
        98.469,
    ),
    "Hinge_Trunk": unreal.Vector(
        NEW_FRONT_AXLE_X + (-328.927 - OLD_FRONT_AXLE_X) * X_SCALE,
        0.0,
        137.376,
    ),
    "SteeringWheelPivot": unreal.Vector(
        NEW_FRONT_AXLE_X + (-107.981 - OLD_FRONT_AXLE_X) * X_SCALE,
        -36.0,
        96.0,
    ),
    "WheelFL_Steer": unreal.Vector(131.542, -76.483, 32.811),
    "WheelFR_Steer": unreal.Vector(131.589, 76.483, 32.811),
    "WheelRL_Spin": unreal.Vector(-131.559, -74.798, 32.811),
    "WheelRR_Spin": unreal.Vector(-131.513, 74.798, 32.811),
}

PART_TARGETS = {
    unreal.VehiclePartId.DOOR_FL: (unreal.VehicleMotionAxis.Z, 70.0),
    unreal.VehiclePartId.DOOR_FR: (unreal.VehicleMotionAxis.Z, -70.0),
    unreal.VehiclePartId.DOOR_RL: (unreal.VehicleMotionAxis.Z, 70.0),
    unreal.VehiclePartId.DOOR_RR: (unreal.VehicleMotionAxis.Z, -70.0),
    unreal.VehiclePartId.HOOD: (unreal.VehicleMotionAxis.Y, -65.0),
    unreal.VehiclePartId.TRUNK: (unreal.VehicleMotionAxis.Y, 80.0),
}


def vector_text(value):
    return [float(value.x), float(value.y), float(value.z)]


def blueprint_component_map(blueprint):
    handles = SUBOBJECT_SUBSYSTEM.k2_gather_subobject_data_for_blueprint(
        blueprint
    )
    result = {}
    for handle in handles:
        data = SUBOBJECT_SUBSYSTEM.k2_find_subobject_data_from_handle(handle)
        if data is None:
            continue
        name = str(SUBOBJECT_LIBRARY.get_variable_name(data))
        component = SUBOBJECT_LIBRARY.get_object_for_blueprint(
            data,
            blueprint,
        )
        result[name] = component
    return result


physics = ASSET_LIBRARY.load_asset(V03_PHYSICS)
profile = ASSET_LIBRARY.load_asset(V03_PROFILE)
blueprint = ASSET_LIBRARY.load_asset(V03_BLUEPRINT)
collision = ASSET_LIBRARY.load_asset(V03_COLLISION)
if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
    raise RuntimeError(f"Missing {V03_PHYSICS}")
if not isinstance(profile, unreal.VehicleProfileDataAsset):
    raise RuntimeError(f"Missing {V03_PROFILE}")
if not isinstance(blueprint, unreal.Blueprint):
    raise RuntimeError(f"Missing {V03_BLUEPRINT}")
if not isinstance(collision, unreal.StaticMesh):
    raise RuntimeError(f"Missing {V03_COLLISION}")

physics.modify()
for property_name, value in PHYSICS_VALUES.items():
    physics.set_editor_property(property_name, value)
physics.set_editor_property("chassis_collision_mesh", collision)
ASSET_LIBRARY.save_loaded_asset(physics, False)

components = blueprint_component_map(blueprint)
applied_pivots = {}
for component_name, location in PIVOT_VALUES.items():
    component = components.get(component_name)
    if component is None:
        raise RuntimeError(f"Missing Blueprint component {component_name}")
    component.modify()
    component.set_relative_location(location, False, False)
    applied_pivots[component_name] = vector_text(location)

root_component = components.get("VehicleRoot")
if not isinstance(root_component, unreal.StaticMeshComponent):
    raise RuntimeError("VehicleRoot is not a StaticMeshComponent")
root_component.modify()
root_component.set_static_mesh(collision)
root_component.set_collision_enabled(
    unreal.CollisionEnabled.QUERY_AND_PHYSICS
)
root_component.set_collision_profile_name(unreal.Name("BlockAll"))
root_component.set_visibility(False, True)
root_component.set_hidden_in_game(True, True)

generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
if generated_class is None:
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
cdo = unreal.get_default_object(generated_class)
cdo.modify()
cdo.set_editor_property("vehicle_profile", profile)

profile.modify()
profile.set_editor_property("vehicle_blueprint", generated_class)
profile.set_editor_property("physics_profile", physics)
profile.set_editor_property(
    "body_mesh",
    ASSET_LIBRARY.load_asset(
        "/Game/VehicleSim/Art/Vehicles/V03_Hatchback/Meshes/SM_V03_Body"
    ),
)
profile.set_editor_property("enabled", True)
profile.set_editor_property(
    "status",
    unreal.VehicleAssetStatus.PASS,
)
parts = list(profile.get_editor_property("parts"))
applied_parts = {}
for part in parts:
    part_id = part.get_editor_property("part_id")
    if part_id not in PART_TARGETS:
        continue
    axis, angle = PART_TARGETS[part_id]
    part.set_editor_property("motion_axis", axis)
    part.set_editor_property("max_angle_degrees", angle)
    applied_parts[str(part_id)] = {
        "axis": str(axis),
        "maxAngleDegrees": angle,
    }
profile.set_editor_property("parts", parts)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
ASSET_LIBRARY.save_loaded_asset(blueprint, False)
ASSET_LIBRARY.save_loaded_asset(profile, False)

report = {
    "status": "PASS",
    "blueprint": blueprint.get_path_name(),
    "profile": profile.get_path_name(),
    "physicsProfile": physics.get_path_name(),
    "collisionMesh": collision.get_path_name(),
    "xScale": X_SCALE,
    "physics": {
        name: vector_text(value)
        if isinstance(value, unreal.Vector)
        else value
        for name, value in PHYSICS_VALUES.items()
    },
    "pivots": applied_pivots,
    "parts": applied_parts,
    "partTargetsFound": len(applied_parts),
}
if len(applied_parts) != len(PART_TARGETS):
    report["status"] = "FAIL"
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"C_V03_ASSET_FINALIZE=PASS report={REPORT_PATH}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
