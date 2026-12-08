import json
from pathlib import Path

import unreal


TASK_ROOT = Path(
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
)
EXPORT_REPORT = (
    TASK_ROOT
    / "02_车辆资产"
    / "V08_紧凑车"
    / "06_交接资料"
    / "V08_Unreal部件导出.json"
)
OUTPUT = (
    TASK_ROOT
    / "02_车辆资产"
    / "V08_紧凑车"
    / "06_交接资料"
    / "V08_Blueprint组件变换修复.json"
)
BLUEPRINT = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V08"
PROFILE = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V08"
PHYSICS = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V08"
MESH_PATH = "/Game/VehicleSim/Art/Vehicles/V08_CompactCar/Meshes"

asset_library = unreal.EditorAssetLibrary
subsystem = unreal.get_engine_subsystem(
    unreal.SubobjectDataSubsystem
)
library = unreal.SubobjectDataBlueprintFunctionLibrary

export = json.loads(EXPORT_REPORT.read_text(encoding="utf-8"))
locations = {
    name: row["unrealActorLocationCm"]
    for name, row in export["parts"].items()
}

blueprint = asset_library.load_asset(BLUEPRINT)
profile = asset_library.load_asset(PROFILE)
physics = asset_library.load_asset(PHYSICS)
if not isinstance(blueprint, unreal.Blueprint):
    raise RuntimeError("BP_Vehicle_V08 missing")
blueprint_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)

blueprint.modify()
profile.modify()
physics.modify()

physics.set_editor_property(
    "chassis_collision_mesh",
    asset_library.load_asset(
        "/Game/VehicleSim/Art/Vehicles/V08_CompactCar/"
        "Collision/SM_V08_Collision"
    ),
)
physics.set_editor_property(
    "front_left_wheel_offset",
    unreal.Vector(*locations["V08_Wheel_FL"]),
)
physics.set_editor_property(
    "front_right_wheel_offset",
    unreal.Vector(*locations["V08_Wheel_FR"]),
)
physics.set_editor_property(
    "rear_left_wheel_offset",
    unreal.Vector(*locations["V08_Wheel_RL"]),
)
physics.set_editor_property(
    "rear_right_wheel_offset",
    unreal.Vector(*locations["V08_Wheel_RR"]),
)

profile.set_editor_property(
    "vehicle_blueprint",
    blueprint_class,
)
profile.set_editor_property(
    "body_mesh",
    asset_library.load_asset(f"{MESH_PATH}/SM_V08_Body"),
)
profile.set_editor_property("physics_profile", physics)

control_locations = {
    "Hinge_Door_FL": locations["V08_Door_FL"],
    "Hinge_Door_FR": locations["V08_Door_FR"],
    "Hinge_Door_RL": locations["V08_Door_RL"],
    "Hinge_Door_RR": locations["V08_Door_RR"],
    "Hinge_Hood": locations["V08_Hood"],
    "Hinge_Trunk": locations["V08_Trunk"],
    "SteeringWheelPivot": locations["V08_SteeringWheel"],
    "WheelFL_Steer": locations["V08_Wheel_FL"],
    "WheelFR_Steer": locations["V08_Wheel_FR"],
    "WheelRL_Spin": locations["V08_Wheel_RL"],
    "WheelRR_Spin": locations["V08_Wheel_RR"],
}

handles = subsystem.k2_gather_subobject_data_for_blueprint(
    blueprint
)
data_by_name = {}
for handle in handles:
    data = subsystem.k2_find_subobject_data_from_handle(handle)
    if data is None:
        continue
    name = str(library.get_variable_name(data))
    data_by_name[name] = data

changes = []
for name, location in control_locations.items():
    data = data_by_name.get(name)
    if data is None:
        raise RuntimeError(f"Missing control {name}")
    component = library.get_object_for_blueprint(data, blueprint)
    component.modify()
    component.set_editor_property(
        "relative_location",
        unreal.Vector(*location),
    )
    component.set_editor_property(
        "relative_rotation",
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    component.set_editor_property(
        "relative_scale3d",
        unreal.Vector(1.0, 1.0, 1.0),
    )
    changes.append(
        {
            "component": name,
            "relativeLocation": location,
        }
    )

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
generated_class = unreal.BlueprintEditorLibrary.generated_class(
    blueprint
)
cdo = unreal.get_default_object(generated_class)
cdo.modify()
cdo.set_editor_property("vehicle_profile", profile)
unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)

saved = asset_library.save_loaded_asset(blueprint, False)
saved = bool(saved) and bool(
    asset_library.save_loaded_asset(profile, False)
)
saved = bool(saved) and bool(
    asset_library.save_loaded_asset(physics, False)
)

verification = []
failures = []
for name, expected in control_locations.items():
    component = None
    normalized = name.replace("_", "").lower()
    for candidate in cdo.get_components_by_class(
        unreal.SceneComponent
    ):
        if (
            candidate.get_name().replace("_", "").lower()
            == normalized
        ):
            component = candidate
            break
    actual = (
        component.get_editor_property("relative_location")
        if component
        else None
    )
    passed = (
        actual is not None
        and abs(actual.x - expected[0]) < 0.01
        and abs(actual.y - expected[1]) < 0.01
        and abs(actual.z - expected[2]) < 0.01
    )
    verification.append(
        {
            "component": name,
            "expected": expected,
            "actual": (
                [actual.x, actual.y, actual.z]
                if actual
                else None
            ),
            "passed": passed,
        }
    )
    if not passed:
        failures.append(name)

result = {
    "status": (
        "PASS"
        if saved and not failures and len(changes) == 11
        else "FAIL"
    ),
    "changes": changes,
    "verification": verification,
    "failures": failures,
    "saved": saved,
    "blueprint": blueprint.get_path_name(),
    "profile": profile.get_path_name(),
    "physics": physics.get_path_name(),
}
OUTPUT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V08_BLUEPRINT_TRANSFORM_FIX={OUTPUT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
