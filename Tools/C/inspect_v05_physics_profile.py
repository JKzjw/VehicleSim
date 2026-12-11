"""Dump the V05 physics profile values needed for C diagnosis."""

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
    / "v05_physics_profile.json"
)
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V05"

physics = unreal.EditorAssetLibrary.load_asset(PHYSICS_PATH)
if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
    raise RuntimeError(f"Unable to load {PHYSICS_PATH}")


def vector_value(name):
    value = physics.get_editor_property(name)
    return [float(value.x), float(value.y), float(value.z)]


report = {
    "asset": physics.get_path_name(),
    "massKg": float(physics.get_editor_property("mass_kg")),
    "centerOfMass": vector_value("center_of_mass"),
    "chassisWidthCm": float(
        physics.get_editor_property("chassis_width_cm")
    ),
    "chassisHeightCm": float(
        physics.get_editor_property("chassis_height_cm")
    ),
    "chassisFloorClearanceCm": float(
        physics.get_editor_property("chassis_floor_clearance_cm")
    ),
    "wheelOffsets": {
        "frontLeft": vector_value("front_left_wheel_offset"),
        "frontRight": vector_value("front_right_wheel_offset"),
        "rearLeft": vector_value("rear_left_wheel_offset"),
        "rearRight": vector_value("rear_right_wheel_offset"),
    },
    "wheelRadiusCm": float(
        physics.get_editor_property("wheel_radius_cm")
    ),
    "wheelWidthCm": float(
        physics.get_editor_property("wheel_width_cm")
    ),
    "frontSuspensionStiffness": float(
        physics.get_editor_property("front_suspension_stiffness")
    ),
    "rearSuspensionStiffness": float(
        physics.get_editor_property("rear_suspension_stiffness")
    ),
    "frontSuspensionDamping": float(
        physics.get_editor_property("front_suspension_damping")
    ),
    "rearSuspensionDamping": float(
        physics.get_editor_property("rear_suspension_damping")
    ),
}
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V05_PHYSICS_PROFILE={REPORT_PATH}")
unreal.SystemLibrary.quit_editor()
