import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
)
REPORT_PATH = PROJECT_ROOT / "Saved" / "V05" / "body_cpu_access.json"
BODY_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/"
    "Meshes/SM_V05_Body.SM_V05_Body"
)

body = unreal.EditorAssetLibrary.load_asset(BODY_PATH)
if not isinstance(body, unreal.StaticMesh):
    raise RuntimeError(f"Unable to load {BODY_PATH}")

body.modify()
body.set_editor_property("allow_cpu_access", True)
unreal.EditorAssetLibrary.save_loaded_asset(body, False)

REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(
        {
            "status": "PASS",
            "asset": body.get_path_name(),
            "allowCpuAccess": bool(
                body.get_editor_property("allow_cpu_access")
            ),
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
unreal.log(f"V05_BODY_CPU_ACCESS={REPORT_PATH}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
