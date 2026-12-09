"""Generate and verify LOD1/LOD2 for S04/S05 visual scene meshes."""

import json
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
OUTPUT = (
    TASK_ROOT
    / "04_跨组资产验收"
    / "B_S04_S05_SceneLOD_Verification_2026-12-09.json"
)
ASSETS = {
    "S04": [
        "/Game/VehicleSim/Art/Scenes/S04_Bridge/Meshes/SM_S04_Visual",
        "/Game/VehicleSim/Art/Scenes/S04_Bridge/Meshes/SM_S04_Visual_2",
    ],
    "S05": [
        "/Game/VehicleSim/Art/Scenes/S05_TestTrack/Meshes/SM_S05_Visual",
    ],
}

ASSET_LIBRARY = unreal.EditorAssetLibrary
SUBSYSTEM = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)


def make_reduction_options():
    options = unreal.StaticMeshReductionOptions()
    options.set_editor_property("auto_compute_lod_screen_size", False)
    settings = []
    for percent, screen_size in ((0.45, 0.50), (0.15, 0.20)):
        item = unreal.StaticMeshReductionSettings()
        item.set_editor_property("percent_triangles", percent)
        item.set_editor_property("screen_size", screen_size)
        settings.append(item)
    options.set_editor_property("reduction_settings", settings)
    return options


def mesh_record(mesh):
    slot_count = SUBSYSTEM.get_number_materials(mesh)
    missing = [
        index
        for index in range(slot_count)
        if mesh.get_material(index) is None
    ]
    lod_count = SUBSYSTEM.get_lod_count(mesh)
    lod_triangles = [
        int(mesh.get_num_triangles(index))
        for index in range(lod_count)
    ]
    return {
        "path": mesh.get_path_name(),
        "lodCount": lod_count,
        "lodTriangles": lod_triangles,
        "materialSlots": slot_count,
        "missingMaterialSlots": missing,
        "triangleReductionPassed": (
            lod_count >= 3
            and len(lod_triangles) >= 3
            and lod_triangles[0] > lod_triangles[1] > lod_triangles[2]
        ),
        "materialSlotsPreserved": (
            slot_count > 0 and not missing
        ),
    }


results = {}
failures = []
for scene_id, paths in ASSETS.items():
    results[scene_id] = []
    for path in paths:
        mesh = ASSET_LIBRARY.load_asset(path)
        if not isinstance(mesh, unreal.StaticMesh):
            failures.append(f"Missing {path}")
            continue
        mesh.modify()
        try:
            lod_count = SUBSYSTEM.set_lods(
                mesh,
                make_reduction_options(),
            )
            if lod_count < 0:
                lod_count = SUBSYSTEM.get_lod_count(mesh)
        except Exception as error:
            failures.append(f"LOD generation failed for {path}: {error}")
            continue
        ASSET_LIBRARY.save_loaded_asset(
            mesh,
            only_if_is_dirty=True,
        )
        record = mesh_record(mesh)
        results[scene_id].append(record)
        if not record["triangleReductionPassed"]:
            failures.append(
                f"LOD triangle reduction failed for {path}: "
                f"{record['lodTriangles']}"
            )
        if not record["materialSlotsPreserved"]:
            failures.append(
                f"Material slots changed for {path}: "
                f"{record['missingMaterialSlots']}"
            )

report = {
    "status": "PASS" if not failures else "FAIL",
    "failures": failures,
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "scenes": results,
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2, default=str),
    encoding="utf-8",
)
unreal.log(f"B_S04_S05_SCENE_LOD_STATUS={report['status']}")
unreal.log(f"B_S04_S05_SCENE_LOD_REPORT={OUTPUT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
