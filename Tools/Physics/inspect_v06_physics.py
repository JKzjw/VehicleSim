"""Dump V06 profile values used by the final acceptance run."""

import json
import os

import unreal


PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V06"
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V06"


def value(obj, name):
    try:
        result = obj.get_editor_property(name)
    except Exception:
        return None
    if isinstance(result, unreal.Vector):
        return [result.x, result.y, result.z]
    if hasattr(result, "get_path_name"):
        return result.get_path_name()
    return result


profile = unreal.EditorAssetLibrary.load_asset(PROFILE_PATH)
physics = unreal.EditorAssetLibrary.load_asset(PHYSICS_PATH)
if not profile or not physics:
    raise RuntimeError("Missing V06 profile or physics profile")

report = {
    "profile": profile.get_path_name(),
    "physics": {
        name: value(physics, name)
        for name in (
            "mass_kg",
            "center_of_mass",
            "chassis_floor_clearance_cm",
            "chassis_collision_mesh",
            "wheel_radius_cm",
            "front_left_wheel_offset",
            "rear_left_wheel_offset",
            "max_engine_torque_nm",
            "max_brake_torque_nm",
            "front_tire_friction",
            "rear_tire_friction",
        )
    },
    "profileFields": {
        name: value(profile, name)
        for name in (
            "physics_profile",
            "vehicle_class",
            "parts",
        )
    },
}
output = os.path.join(
    unreal.Paths.project_saved_dir(),
    "V06",
    "A_V06PhysicsProfile.json",
)
os.makedirs(os.path.dirname(output), exist_ok=True)
with open(output, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log(f"V06_PHYSICS_PROFILE_AUDIT: {output}")
unreal.SystemLibrary.quit_editor()
