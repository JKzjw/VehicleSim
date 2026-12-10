"""Move V01 rear-door pivots to the front edge without shifting closed doors."""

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
    / "v01_rear_hinge_fix.json"
)
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01"
TARGET_X_CM = -20.0
SUBOBJECT_SUBSYSTEM = unreal.get_engine_subsystem(
    unreal.SubobjectDataSubsystem
)
SUBOBJECT_LIBRARY = unreal.SubobjectDataBlueprintFunctionLibrary


def vector_values(vector):
    return [
        round(float(vector.x), 4),
        round(float(vector.y), 4),
        round(float(vector.z), 4),
    ]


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


def main():
    blueprint = unreal.EditorAssetLibrary.load_asset(BLUEPRINT_PATH)
    if not isinstance(blueprint, unreal.Blueprint):
        raise RuntimeError(f"Missing {BLUEPRINT_PATH}")
    components = blueprint_component_map(blueprint)
    results = []

    for side, pivot_name, mesh_name in (
        ("L", "Hinge_Door_RL", "Door_RL"),
        ("R", "Hinge_Door_RR", "Door_RR"),
    ):
        pivot = components.get(pivot_name)
        mesh = components.get(mesh_name)
        if pivot is None or mesh is None:
            raise RuntimeError(f"Missing V01 components {pivot_name}/{mesh_name}")
        pivot_before = pivot.get_relative_transform()
        mesh_before = mesh.get_relative_transform()
        desired_pivot = unreal.Vector(
            TARGET_X_CM,
            pivot_before.translation.y,
            pivot_before.translation.z,
        )
        compensation = pivot_before.translation - desired_pivot
        desired_mesh_location = mesh_before.translation + compensation

        pivot.modify()
        mesh.modify()
        pivot.set_relative_location(desired_pivot, False, False)
        mesh.set_relative_location(desired_mesh_location, False, False)
        results.append(
            {
                "side": side,
                "pivotBefore": vector_values(pivot_before.translation),
                "pivotAfter": vector_values(
                    pivot.get_relative_transform().translation
                ),
                "meshBefore": vector_values(mesh_before.translation),
                "meshAfter": vector_values(
                    mesh.get_relative_transform().translation
                ),
                "compensation": vector_values(compensation),
            }
        )

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    saved = unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)
    failures = []
    for row in results:
        if abs(row["meshBefore"][0] + row["compensation"][0] - row["meshAfter"][0]) > 1.0e-3:
            failures.append(f"{row['side']} mesh compensation mismatch")
        if abs(row["pivotAfter"][0] - TARGET_X_CM) > 1.0e-3:
            failures.append(f"{row['side']} pivot X mismatch")
    report = {
        "status": "PASS" if saved and not failures else "FAIL",
        "blueprint": BLUEPRINT_PATH,
        "targetPivotX": TARGET_X_CM,
        "saved": bool(saved),
        "failures": failures,
        "results": results,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"G2_V01_REAR_HINGE_FIX={report['status']} "
        f"failures={failures} report={REPORT_PATH}"
    )
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
