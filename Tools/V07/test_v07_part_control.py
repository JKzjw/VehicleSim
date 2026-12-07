"""Verify V07 moving part targets and reset through the shared controller."""

import json
import math
import os

import unreal


BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V07"
REPORT_PATH = "Docs/Reports/C/V07PartControl.json"
PARTS = (
    unreal.VehiclePartId.DOOR_FL,
    unreal.VehiclePartId.DOOR_FR,
    unreal.VehiclePartId.DOOR_RL,
    unreal.VehiclePartId.DOOR_RR,
    unreal.VehiclePartId.HOOD,
    unreal.VehiclePartId.TRUNK,
    unreal.VehiclePartId.STEERING_WHEEL,
)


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


def main():
    blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    if not blueprint:
        raise RuntimeError(f"Missing {BP_PATH}")
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    actor_subsystem = unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem
    )
    vehicle = actor_subsystem.spawn_actor_from_class(
        generated_class,
        unreal.Vector(0.0, 0.0, 1000.0),
        unreal.Rotator(0.0, 0.0, 90.0),
    )
    vehicle.set_actor_label("V07_PartControlTest")
    vehicle.refresh_part_bindings()
    controller = vehicle.get_editor_property(
        "vehicle_part_controller"
    )
    components = components_by_name(vehicle)
    pivot_names = {
        unreal.VehiclePartId.DOOR_FL: "Hinge_Door_FL",
        unreal.VehiclePartId.DOOR_FR: "Hinge_Door_FR",
        unreal.VehiclePartId.DOOR_RL: "Hinge_Door_RL",
        unreal.VehiclePartId.DOOR_RR: "Hinge_Door_RR",
        unreal.VehiclePartId.HOOD: "Hinge_Hood",
        unreal.VehiclePartId.TRUNK: "Hinge_Trunk",
        unreal.VehiclePartId.STEERING_WHEEL: "SteeringWheelPivot",
    }
    before = {
        part_id: components[name].get_relative_transform()
        for part_id, name in pivot_names.items()
    }

    failures = []
    open_results = {}
    for part_id in PARTS:
        controller.set_part_target(part_id, 1.0, True)
        current = controller.get_part_current_value(part_id)
        pivot = components[pivot_names[part_id]]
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

    controller.reset_all_parts()
    reset_results = {}
    for part_id in PARTS:
        pivot = components[pivot_names[part_id]]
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
        "vehicleId": "V07",
        "partsTested": len(PARTS),
        "failures": failures,
        "openResults": open_results,
        "resetResults": reset_results,
    }
    output_path = os.path.join(
        unreal.Paths.project_dir(),
        REPORT_PATH,
    )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(
        f"V07_PART_CONTROL_TEST={report['status']} "
        f"parts={len(PARTS)} failures={failures}"
    )
    if failures:
        raise RuntimeError(f"V07 part control failed: {failures}")
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
