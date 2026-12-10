"""Probe V01 rear hinge positions to find the visual front-edge pivot."""

import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_TenVehicleParts_2026-12-10"
    / "v01_rear_hinge_probe.json"
)
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01"
CANDIDATE_X = (-100.0, -80.0, -60.0, -40.0, -20.0, 0.0, 20.0)


def components_by_name(actor):
    return {
        component.get_name(): component
        for component in actor.get_components_by_class(unreal.SceneComponent)
    }


def bounds_center(component):
    local_origin, _extent = component.get_local_bounds()
    return component.get_world_transform().transform_location(local_origin)


def local_center(actor, component):
    return actor.get_actor_transform().inverse_transform_location(
        bounds_center(component)
    )


def main():
    blueprint = unreal.EditorAssetLibrary.load_asset(BLUEPRINT_PATH)
    if not isinstance(blueprint, unreal.Blueprint):
        raise RuntimeError(f"Missing {BLUEPRINT_PATH}")
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    tests = []

    for index, candidate_x in enumerate(CANDIDATE_X):
        vehicle = actor_subsystem.spawn_actor_from_class(
            generated_class,
            unreal.Vector(
                0.0,
                2000.0 * index,
                20000.0 + 2000.0 * index,
            ),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        vehicle.set_actor_label(f"G2_V01_HingeProbe_{candidate_x}")
        components = components_by_name(vehicle)
        components["Hinge_Door_RL"].set_relative_location(
            unreal.Vector(candidate_x, -70.0, 82.0),
            False,
            False,
        )
        components["Hinge_Door_RR"].set_relative_location(
            unreal.Vector(candidate_x, 70.0, 82.0),
            False,
            False,
        )
        vehicle.refresh_part_bindings()
        before_rl = local_center(vehicle, components["Door_RL"])
        before_rr = local_center(vehicle, components["Door_RR"])
        controller = vehicle.get_editor_property("vehicle_part_controller")
        controller.set_part_target(unreal.VehiclePartId.DOOR_RL, 1.0, True)
        controller.set_part_target(unreal.VehiclePartId.DOOR_RR, 1.0, True)
        after_rl = local_center(vehicle, components["Door_RL"])
        after_rr = local_center(vehicle, components["Door_RR"])
        test = {
            "candidateX": candidate_x,
            "leftDelta": [
                round(float(after_rl.x - before_rl.x), 4),
                round(float(after_rl.y - before_rl.y), 4),
                round(float(after_rl.z - before_rl.z), 4),
            ],
            "rightDelta": [
                round(float(after_rr.x - before_rr.x), 4),
                round(float(after_rr.y - before_rr.y), 4),
                round(float(after_rr.z - before_rr.z), 4),
            ],
        }
        test["outwardPass"] = (
            test["leftDelta"][1] < -1.0
            and test["rightDelta"][1] > 1.0
        )
        tests.append(test)
        actor_subsystem.destroy_actor(vehicle)

    passing = [
        row
        for row in tests
        if row["outwardPass"]
    ]
    passing.sort(
        key=lambda row: abs(row["leftDelta"][1])
        + abs(row["rightDelta"][1]),
        reverse=True,
    )
    report = {
        "status": "PASS" if passing else "FAIL",
        "recommended": passing[0] if passing else None,
        "tests": tests,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"G2_V01_REAR_HINGE_PROBE={report['status']} "
        f"recommended={report['recommended']} report={REPORT_PATH}"
    )
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
