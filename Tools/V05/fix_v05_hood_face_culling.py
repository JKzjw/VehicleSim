import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
)
REPORT_PATH = PROJECT_ROOT / "Saved" / "V05" / "hood_face_culling_fix.json"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"

asset_library = unreal.EditorAssetLibrary
subobject_subsystem = unreal.get_engine_subsystem(
    unreal.SubobjectDataSubsystem
)
subobject_library = unreal.SubobjectDataBlueprintFunctionLibrary

blueprint = asset_library.load_asset(BLUEPRINT_PATH)
if not isinstance(blueprint, unreal.Blueprint):
    raise RuntimeError(f"Unable to load {BLUEPRINT_PATH}")

blueprint.modify()
hood = None
handles = subobject_subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
for handle in handles:
    data = subobject_subsystem.k2_find_subobject_data_from_handle(handle)
    if data is None:
        continue
    name = str(subobject_library.get_variable_name(data))
    if name != "Hood":
        continue
    hood = subobject_library.get_object_for_blueprint(data, blueprint)
    break

if not isinstance(hood, unreal.StaticMeshComponent):
    raise RuntimeError("Unable to find Hood StaticMeshComponent")

hood.modify()
hood.set_editor_property("reverse_culling", True)
unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
asset_library.save_loaded_asset(blueprint, False)

REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(
        {
            "status": "PASS",
            "component": "Hood",
            "reverseCulling": bool(
                hood.get_editor_property("reverse_culling")
            ),
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
unreal.log(f"V05_HOOD_FACE_CULLING_FIX={REPORT_PATH}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
