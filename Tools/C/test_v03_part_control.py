"""Verify V03 moving parts, opening direction, and reset."""

import json
import math
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_V03_S01_2026-12-10"
    / "v03_part_control.json"
)
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V03"

PARTS = (
    unreal.VehiclePartId.DOOR_FL,
    unreal.VehiclePartId.DOOR_FR,
    unreal.VehiclePartId.DOOR_RL,
    unreal.VehiclePartId.DOOR_RR,
    unreal.VehiclePartId.HOOD,
    unreal.VehiclePartId.TRUNK,
    unreal.VehiclePartId.STEERING_WHEEL,
)
PIVOT_NAMES = {
    unreal.VehiclePartId.DOOR_FL: "Hinge_Door_FL",
    unreal.VehiclePartId.DOOR_FR: "Hinge_Door_FR",
    unreal.VehiclePartId.DOOR_RL: "Hinge_Door_RL",
    unreal.VehiclePartId.DOOR_RR: "Hinge_Door_RR",
    unreal.VehiclePartId.HOOD: "Hinge_Hood",
    unreal.VehiclePartId.TRUNK: "Hinge_Trunk",
    unreal.VehiclePartId.STEERING_WHEEL: "SteeringWheelPivot",
}


def components_by_name(actor):
    return {
        component.get_name(): component
        for component in actor.get_components_by_class(
            unreal.SceneComponent
        )
    }


def quat_delta_degrees(left, right):
    dot = abs(
        left.x * right.x
        + left.y * right.y
        + left.z * right.z
        + left.w * right.w
    )
    dot = min(max(dot, 0.0), 1.0)
    return math.degrees(2.0 * math.acos(dot))


def bounds_center_z(component):
    local_origin, _local_extent = component.get_local_bounds()
    world_center = component.get_world_transform().transform_location(
        local_origin
    )
    return float(world_center.z)


blueprint = unreal.EditorAssetLibrary.load_asset(BLUEPRINT_PATH)
if not isinstance(blueprint, unreal.Blueprint):
    raise RuntimeError(f"Missing {BLUEPRINT_PATH}")
generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
vehicle = actor_subsystem.spawn_actor_from_class(
    generated_class,
    unreal.Vector(0.0, 0.0, 10000.0),
    unreal.Rotator(0.0, 0.0, 90.0),
)
if not vehicle:
    raise RuntimeError("Unable to spawn V03 part-control actor")
vehicle.set_actor_label("V03_PartControlTest")
vehicle.refresh_part_bindings()
controller = vehicle.get_editor_property("vehicle_part_controller")
components = components_by_name(vehicle)

before = {
    part_id: components[PIVOT_NAMES[part_id]].get_relative_transform()
    for part_id in PARTS
}
before_center_z = {
    "Hood": bounds_center_z(components["Hood"]),
    "Trunk": bounds_center_z(components["Trunk"]),
}

failures = []
open_results = {}
for part_id in PARTS:
    controller.set_part_target(part_id, 1.0, True)
    current = controller.get_part_current_value(part_id)
    pivot = components[PIVOT_NAMES[part_id]]
    delta = quat_delta_degrees(
        before[part_id].rotation,
        pivot.get_relative_transform().rotation,
    )
    if abs(current - 1.0) > 1.0e-4:
        failures.append(f"{part_id} current={current}")
    if delta < 0.1:
        failures.append(f"{part_id} pivot did not rotate")
    open_results[str(part_id)] = {
        "current": current,
        "rotationDeltaDegrees": round(delta, 4),
    }

hood_rise = bounds_center_z(components["Hood"]) - before_center_z["Hood"]
trunk_rise = bounds_center_z(components["Trunk"]) - before_center_z["Trunk"]
if hood_rise <= 5.0:
    failures.append(f"Hood did not open upward rise={hood_rise}")
if trunk_rise <= 5.0:
    failures.append(f"Trunk did not open upward rise={trunk_rise}")

controller.reset_all_parts()
reset_results = {}
for part_id in PARTS:
    pivot = components[PIVOT_NAMES[part_id]]
    current = controller.get_part_current_value(part_id)
    delta = quat_delta_degrees(
        before[part_id].rotation,
        pivot.get_relative_transform().rotation,
    )
    if abs(current) > 1.0e-4:
        failures.append(f"{part_id} reset current={current}")
    if delta > 0.01:
        failures.append(f"{part_id} reset delta={delta}")
    reset_results[str(part_id)] = {
        "current": current,
        "rotationDeltaDegrees": round(delta, 4),
    }

actor_subsystem.destroy_actor(vehicle)
report = {
    "status": "PASS" if not failures else "FAIL",
    "vehicleId": "V03",
    "partsTested": len(PARTS),
    "hoodCenterRiseCm": round(hood_rise, 4),
    "trunkCenterRiseCm": round(trunk_rise, 4),
    "failures": failures,
    "openResults": open_results,
    "resetResults": reset_results,
}
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(
    f"C_V03_PART_CONTROL={report['status']} "
    f"hoodRise={hood_rise:.3f} trunkRise={trunk_rise:.3f} "
    f"failures={failures} report={REPORT_PATH}"
)
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
