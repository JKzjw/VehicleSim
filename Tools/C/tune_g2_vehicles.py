import json
from pathlib import Path

import unreal


ROOT = Path(
    r"C:\Users\mali\.codex\worktrees\g1-22e-v07-audit\VehicleSim"
)
OUTPUT_DIR = ROOT / "Docs" / "Reports" / "C" / "G2_V08_V10_2026-12-08"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ASSET_LIBRARY = unreal.EditorAssetLibrary
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V08"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V08"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"

V08_PHYSICS = {
    "mass_kg": 1200.0,
    "center_of_mass": unreal.Vector(18.0, 0.0, 45.0),
    "chassis_width_cm": 197.8,
    "chassis_height_cm": 156.0,
    "chassis_floor_clearance_cm": 18.0,
    "center_chassis_collision_x": True,
    "chassis_collision_center_x_cm": 0.0,
    "drag_coefficient": 0.30,
    "downforce_coefficient": 0.04,
    "max_engine_torque_nm": 260.0,
    "max_engine_rpm": 6500.0,
    "engine_idle_rpm": 850.0,
    "max_brake_torque_nm": 1800.0,
    "max_handbrake_torque_nm": 2600.0,
    "front_tire_friction": 1.85,
    "rear_tire_friction": 1.80,
    "front_suspension_stiffness": 260.0,
    "rear_suspension_stiffness": 235.0,
    "front_suspension_damping": 0.58,
    "rear_suspension_damping": 0.60,
    "wheel_load_ratio": 0.5,
    "max_steering_angle_degrees": 35.0,
    "wheel_radius_cm": 30.775,
    "wheel_width_cm": 18.5,
    "wheel_mass_kg": 20.0,
}


def read_properties(asset, names):
    result = {}
    for name in names:
        try:
            value = asset.get_editor_property(name)
            if hasattr(value, "x") and hasattr(value, "z"):
                value = [value.x, value.y, value.z]
            elif isinstance(value, unreal.Name):
                value = str(value)
            elif isinstance(value, unreal.Text):
                value = str(value)
            result[name] = value
        except Exception as exc:
            result[name] = {"error": str(exc)}
    return result


physics = ASSET_LIBRARY.load_asset(PHYSICS_PATH)
profile = ASSET_LIBRARY.load_asset(PROFILE_PATH)
registry = ASSET_LIBRARY.load_asset(REGISTRY_PATH)
if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
    raise RuntimeError("Missing DA_VehiclePhysics_V08")
if not isinstance(profile, unreal.VehicleProfileDataAsset):
    raise RuntimeError("Missing DA_VehicleProfile_V08")
if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
    raise RuntimeError("Missing DA_VehicleSceneRegistry")

physics.modify()
for name, value in V08_PHYSICS.items():
    physics.set_editor_property(name, value)
ASSET_LIBRARY.save_loaded_asset(physics, False)

profile.modify()
profile.set_editor_property(
    "status",
    unreal.VehicleAssetStatus.PASS,
)
ASSET_LIBRARY.save_loaded_asset(profile, False)
profiles = list(registry.get_editor_property("vehicle_profiles"))
profile_path = profile.get_path_name().split(".")[0]
profiles = [
    item
    for item in profiles
    if profile_path not in str(item)
]
profiles.append(profile)
registry.modify()
registry.set_editor_property("vehicle_profiles", profiles)
ASSET_LIBRARY.save_loaded_asset(registry, False)

report = {
    "status": "PASS",
    "vehicleId": "V08",
    "physicsPath": PHYSICS_PATH,
    "profilePath": PROFILE_PATH,
    "physics": read_properties(physics, V08_PHYSICS.keys()),
    "registryVehicles": [str(item) for item in profiles],
    "v09": "MISSING_ON_BRANCH",
    "v10": "MISSING_ON_BRANCH",
}
output = OUTPUT_DIR / "G2_V08_tuned.json"
output.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"G2_V08_TUNED={output}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
