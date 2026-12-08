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
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V08"
COLLISION_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V08_CompactCar/"
    "Collision/SM_V08_Collision"
)
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"

PHYSICS_PROPERTIES = (
    "mass_kg",
    "center_of_mass",
    "chassis_width_cm",
    "chassis_height_cm",
    "chassis_floor_clearance_cm",
    "drag_coefficient",
    "downforce_coefficient",
    "max_engine_torque_nm",
    "max_engine_rpm",
    "engine_idle_rpm",
    "max_brake_torque_nm",
    "max_handbrake_torque_nm",
    "front_tire_friction",
    "rear_tire_friction",
    "front_suspension_stiffness",
    "rear_suspension_stiffness",
    "front_suspension_damping",
    "rear_suspension_damping",
    "wheel_load_ratio",
    "max_steering_angle_degrees",
    "front_left_wheel_offset",
    "front_right_wheel_offset",
    "rear_left_wheel_offset",
    "rear_right_wheel_offset",
    "wheel_radius_cm",
    "wheel_width_cm",
    "wheel_mass_kg",
)

PROFILE_PROPERTIES = (
    "asset_id",
    "display_name",
    "vehicle_class",
    "owner",
    "vehicle_blueprint",
    "body_mesh",
    "physics_profile",
    "b_enabled",
    "status",
)


def value_text(value):
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    try:
        return {
            "x": value.x,
            "y": value.y,
            "z": value.z,
        }
    except Exception:
        return str(value)


def property_map(asset, names):
    result = {}
    for name in names:
        try:
            result[name] = value_text(asset.get_editor_property(name))
        except Exception as exc:
            result[name] = {"error": str(exc)}
    return result


physics = ASSET_LIBRARY.load_asset(PHYSICS_PATH)
profile = ASSET_LIBRARY.load_asset(PROFILE_PATH)
blueprint = ASSET_LIBRARY.load_asset(BLUEPRINT_PATH)
collision = ASSET_LIBRARY.load_asset(COLLISION_PATH)
registry = ASSET_LIBRARY.load_asset(REGISTRY_PATH)

report = {
    "physicsPath": PHYSICS_PATH,
    "profilePath": PROFILE_PATH,
    "blueprintPath": BLUEPRINT_PATH,
    "collisionPath": COLLISION_PATH,
    "physics": property_map(physics, PHYSICS_PROPERTIES)
    if physics
    else {"error": "missing"},
    "profile": property_map(profile, PROFILE_PROPERTIES)
    if profile
    else {"error": "missing"},
    "collision": {},
    "blueprintComponents": [],
    "registryVehicles": [],
    "referencePhysics": {},
}

for vehicle_id in ("V01", "V04", "V05", "V06", "V07"):
    path = (
        f"/Game/VehicleSim/Data/Vehicles/"
        f"DA_VehiclePhysics_{vehicle_id}"
    )
    reference = ASSET_LIBRARY.load_asset(path)
    if reference:
        report["referencePhysics"][vehicle_id] = property_map(
            reference,
            PHYSICS_PROPERTIES,
        )

if collision:
    try:
        box = collision.get_bounding_box()
        for name in ("min", "max", "is_valid"):
            try:
                report["collision"][name] = value_text(
                    getattr(box, name)
                )
            except Exception:
                pass
    except Exception as exc:
        report["collision"]["boundsError"] = str(exc)
    report["collision"]["triangles"] = collision.get_num_triangles(0)
    report["collision"]["path"] = collision.get_path_name()
    try:
        body_setup = collision.get_editor_property("body_setup")
        agg_geom = body_setup.get_editor_property("agg_geom")
        boxes = []
        for box in agg_geom.get_editor_property("box_elems"):
            boxes.append(
                {
                    "center": value_text(
                        box.get_editor_property("center")
                    ),
                    "x": box.get_editor_property("x"),
                    "y": box.get_editor_property("y"),
                    "z": box.get_editor_property("z"),
                }
            )
        report["collision"]["boxes"] = boxes
        convex_elems = agg_geom.get_editor_property("convex_elems")
        report["collision"]["convexCount"] = len(convex_elems)
        convex_rows = []
        for convex in convex_elems:
            row = {}
            try:
                row["transform"] = str(convex.get_transform())
            except Exception as exc:
                row["transformError"] = str(exc)
            try:
                row["vertices"] = len(convex.get_editor_property("vertex_data"))
            except Exception as exc:
                row["vertexError"] = str(exc)
            convex_rows.append(row)
        report["collision"]["convexElems"] = convex_rows
    except Exception as exc:
        report["collision"]["boxError"] = str(exc)

if blueprint:
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    for component in cdo.get_components_by_class(
        unreal.StaticMeshComponent
    ):
        row = {
            "name": component.get_name(),
            "class": component.get_class().get_name(),
        }
        for prop in (
            "relative_location",
            "relative_rotation",
            "relative_scale3d",
            "static_mesh",
        ):
            try:
                row[prop] = value_text(
                    component.get_editor_property(prop)
                )
            except Exception as exc:
                row[prop] = {"error": str(exc)}
        try:
            bounds = component.get_local_bounds()
            row["bounds"] = [value_text(item) for item in bounds]
        except Exception as exc:
            row["boundsError"] = str(exc)
        report["blueprintComponents"].append(row)

if registry:
    try:
        profiles = registry.get_editor_property("vehicle_profiles")
        for item in profiles:
            report["registryVehicles"].append(str(item))
    except Exception as exc:
        report["registryError"] = str(exc)

output = OUTPUT_DIR / "G2_V08_inspect_final.json"
output.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"G2_V08_INSPECT={output}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
