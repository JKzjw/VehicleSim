import json
from pathlib import Path

import unreal


ROOT = Path(
    r"C:\Users\mali\.codex\worktrees\g1-22e-v07-audit\VehicleSim"
)
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V08"
OUTPUT = (
    ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_V08_V10_2026-12-08"
    / "G2_V08_parts_pose.json"
)

profile = unreal.EditorAssetLibrary.load_asset(PROFILE_PATH)
if not isinstance(profile, unreal.VehicleProfileDataAsset):
    raise RuntimeError("Missing DA_VehicleProfile_V08")

rows = []
for part in profile.get_editor_property("parts"):
    row = {}
    for prop in (
        "part_id",
        "component_name",
        "motion_type",
        "motion_axis",
        "default_target",
        "max_angle_degrees",
        "b_enabled",
    ):
        try:
            row[prop] = str(part.get_editor_property(prop))
        except Exception as exc:
            row[prop] = {"error": str(exc)}
    rows.append(row)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(
    json.dumps(rows, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"G2_V08_PARTS={OUTPUT}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
