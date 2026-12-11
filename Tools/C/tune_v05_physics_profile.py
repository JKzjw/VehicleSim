"""Apply the first C-owned V05 Chaos suspension correction."""

import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_V05_Maserati_2026-12-11"
    / "v05_physics_tune.json"
)
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V05"

physics = unreal.EditorAssetLibrary.load_asset(PHYSICS_PATH)
if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
    raise RuntimeError(f"Unable to load {PHYSICS_PATH}")

front = physics.get_editor_property("front_left_wheel_offset")
rear = physics.get_editor_property("rear_left_wheel_offset")
wheelbase_center_x = (float(front.x) + float(rear.x)) * 0.5
before = physics.get_editor_property("center_of_mass")
before_values = [
    float(before.x),
    float(before.y),
    float(before.z),
]

physics.modify()
physics.set_editor_property(
    "center_of_mass",
    unreal.Vector(wheelbase_center_x, 0.0, 35.0),
)
unreal.EditorAssetLibrary.save_loaded_asset(
    physics,
    only_if_is_dirty=True,
)

after = physics.get_editor_property("center_of_mass")
report = {
    "asset": physics.get_path_name(),
    "before": before_values,
    "after": [float(after.x), float(after.y), float(after.z)],
    "wheelbaseCenterXCm": wheelbase_center_x,
}
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V05_PHYSICS_TUNE={REPORT_PATH}")
unreal.SystemLibrary.quit_editor()
