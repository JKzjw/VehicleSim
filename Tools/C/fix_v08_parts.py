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
    / "G2_V08_parts_fixed.json"
)

TARGETS = {
    unreal.VehiclePartId.DOOR_FL: (
        unreal.VehicleMotionAxis.Z,
        70.0,
    ),
    unreal.VehiclePartId.DOOR_FR: (
        unreal.VehicleMotionAxis.Z,
        -70.0,
    ),
    unreal.VehiclePartId.DOOR_RL: (
        unreal.VehicleMotionAxis.Z,
        70.0,
    ),
    unreal.VehiclePartId.DOOR_RR: (
        unreal.VehicleMotionAxis.Z,
        -70.0,
    ),
    unreal.VehiclePartId.HOOD: (
        unreal.VehicleMotionAxis.Y,
        -55.0,
    ),
    unreal.VehiclePartId.TRUNK: (
        unreal.VehicleMotionAxis.Y,
        80.0,
    ),
}

profile = unreal.EditorAssetLibrary.load_asset(PROFILE_PATH)
if not isinstance(profile, unreal.VehicleProfileDataAsset):
    raise RuntimeError("Missing DA_VehicleProfile_V08")

parts = list(profile.get_editor_property("parts"))
rows = []
for part in parts:
    part_id = part.get_editor_property("part_id")
    if part_id not in TARGETS:
        continue
    axis, angle = TARGETS[part_id]
    part.set_editor_property("motion_axis", axis)
    part.set_editor_property("max_angle_degrees", angle)
    rows.append(
        {
            "partId": str(part_id),
            "axis": str(axis),
            "maxAngleDegrees": angle,
        }
    )

profile.modify()
profile.set_editor_property("parts", parts)
unreal.EditorAssetLibrary.save_loaded_asset(profile, False)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(
    json.dumps(
        {
            "status": "PASS" if len(rows) == len(TARGETS) else "FAIL",
            "profile": PROFILE_PATH,
            "parts": rows,
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
unreal.log(f"G2_V08_PARTS_FIXED={OUTPUT}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
