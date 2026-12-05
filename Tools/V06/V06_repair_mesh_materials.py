"""Persist V06 mesh material slots from the assignment report."""

import json
import os

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V06_MPV"
REPORT_PATH = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\06_交接资料\UE材质分配.json"
)
OUTPUT_PATH = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV\06_交接资料\UE材质持久化修复.json"
)

editor_asset = unreal.EditorAssetLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)

with open(REPORT_PATH, "r", encoding="utf-8") as handle:
    report = json.load(handle)

rows = []
for part_name, assignments in report["assignments"].items():
    mesh_path = f"{BASE_PATH}/Meshes/SM_{part_name}"
    mesh = editor_asset.load_asset(mesh_path)
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"Missing mesh: {mesh_path}")
    for assignment in assignments:
        material = editor_asset.load_asset(
            assignment["material"].split(".", 1)[0]
        )
        if not material:
            raise RuntimeError(
                f"Missing material: {assignment['material']}"
            )
        mesh.set_material(assignment["slot"], material)
        applied = mesh.get_material(assignment["slot"])
        rows.append(
            {
                "part": part_name,
                "slot": assignment["slot"],
                "expected": material.get_path_name(),
                "actual": (
                    applied.get_path_name() if applied else None
                ),
                "passed": bool(
                    applied
                    and applied.get_path_name()
                    == material.get_path_name()
                ),
            }
        )
    editor_asset.save_loaded_asset(mesh, only_if_is_dirty=True)

collision = editor_asset.load_asset(
    f"{BASE_PATH}/Collision/SM_V06_Collision"
)
basic = editor_asset.load_asset(
    "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
)
if not isinstance(collision, unreal.StaticMesh) or not basic:
    raise RuntimeError("Collision mesh or basic material is missing")
for index in range(static_mesh_subsystem.get_number_materials(collision)):
    collision.set_material(index, basic)
editor_asset.save_loaded_asset(collision, only_if_is_dirty=True)

result = {
    "status": "PASS" if all(row["passed"] for row in rows) else "FAIL",
    "materialSlotCount": len(rows),
    "assignedCount": sum(1 for row in rows if row["passed"]),
    "rows": rows,
}
os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
with open(OUTPUT_PATH, "w", encoding="utf-8") as handle:
    json.dump(result, handle, ensure_ascii=False, indent=2)
unreal.log("V06_MATERIAL_REPAIR_OK=" + OUTPUT_PATH)
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
