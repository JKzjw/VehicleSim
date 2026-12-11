from __future__ import annotations

import json
from pathlib import Path

import unreal


PROJECT = Path(unreal.Paths.project_dir())
REPORT = (
    PROJECT
    / "Docs"
    / "Reports"
    / "B"
    / "C_Feedback_2026-12-11"
    / "B_C_Feedback_Fix_Report.json"
)

BLUEPRINTS = {
    "V04": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V04",
    "V05": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05",
    "V09": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V09",
    "V10": "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V10",
}
PROFILES = {
    "V04": "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V04",
    "V05": "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05",
    "V09": "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V09",
    "V10": "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V10",
}
VISUAL_PARTS = (
    "Body",
    "Door_FL",
    "Door_FR",
    "Door_RL",
    "Door_RR",
    "Hood",
    "Trunk",
    "SteeringWheel",
    "Wheel_FL",
    "Wheel_FR",
    "Wheel_RL",
    "Wheel_RR",
)

asset_library = unreal.EditorAssetLibrary
subobject_subsystem = unreal.get_engine_subsystem(
    unreal.SubobjectDataSubsystem
)
subobject_library = unreal.SubobjectDataBlueprintFunctionLibrary


def create_part(
    part_id,
    component_name,
    motion_type,
    axis,
    max_angle=0.0,
):
    result = unreal.VehiclePartDefinition()
    result.set_editor_property("part_id", part_id)
    result.set_editor_property(
        "component_name", unreal.Name(component_name)
    )
    result.set_editor_property("motion_type", motion_type)
    result.set_editor_property("motion_axis", axis)
    result.set_editor_property("default_target", 0.0)
    result.set_editor_property("max_angle_degrees", max_angle)
    result.set_editor_property("enabled", True)
    return result


def build_parts(vehicle_id):
    door_angle = 75.0 if vehicle_id == "V04" else 70.0
    left_door_sign = 1.0
    hood_angle = {
        "V04": -65.0,
        "V05": -65.0,
        "V09": -55.0,
        "V10": -55.0,
    }[vehicle_id]
    trunk_angle = {
        "V04": -70.0,
        "V05": 80.0,
        "V09": 80.0,
        "V10": 80.0,
    }[vehicle_id]
    return [
        create_part(
            unreal.VehiclePartId.BODY,
            "Body",
            unreal.VehiclePartMotionType.STATIC,
            unreal.VehicleMotionAxis.Z,
        ),
        create_part(
            unreal.VehiclePartId.DOOR_FL,
            "Door_FL",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            door_angle * left_door_sign,
        ),
        create_part(
            unreal.VehiclePartId.DOOR_FR,
            "Door_FR",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            -door_angle * left_door_sign,
        ),
        create_part(
            unreal.VehiclePartId.DOOR_RL,
            "Door_RL",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            door_angle * left_door_sign,
        ),
        create_part(
            unreal.VehiclePartId.DOOR_RR,
            "Door_RR",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            -door_angle * left_door_sign,
        ),
        create_part(
            unreal.VehiclePartId.HOOD,
            "Hood",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Y,
            hood_angle,
        ),
        create_part(
            unreal.VehiclePartId.TRUNK,
            "Trunk",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Y,
            trunk_angle,
        ),
        create_part(
            unreal.VehiclePartId.WHEEL_FL,
            "Wheel_FL",
            unreal.VehiclePartMotionType.STEER_SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        create_part(
            unreal.VehiclePartId.WHEEL_FR,
            "Wheel_FR",
            unreal.VehiclePartMotionType.STEER_SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        create_part(
            unreal.VehiclePartId.WHEEL_RL,
            "Wheel_RL",
            unreal.VehiclePartMotionType.SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        create_part(
            unreal.VehiclePartId.WHEEL_RR,
            "Wheel_RR",
            unreal.VehiclePartMotionType.SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        create_part(
            unreal.VehiclePartId.STEERING_WHEEL,
            "SteeringWheel",
            unreal.VehiclePartMotionType.ROTATE,
            unreal.VehicleMotionAxis.X,
            180.0,
        ),
    ]


def blueprint_components(blueprint):
    handles = subobject_subsystem.k2_gather_subobject_data_for_blueprint(
        blueprint
    )
    result = {}
    for handle in handles:
        data = subobject_subsystem.k2_find_subobject_data_from_handle(
            handle
        )
        if data is None:
            continue
        variable_name = str(subobject_library.get_variable_name(data))
        component = subobject_library.get_object_for_blueprint(
            data, blueprint
        )
        result[variable_name] = component
    return result


def set_pivot_locations(vehicle_id, blueprint):
    desired = {}
    if vehicle_id == "V05":
        desired = {
            "Hinge_Door_FL": unreal.Vector(-72.973, -84.63, 85.902),
            "Hinge_Door_FR": unreal.Vector(-72.973, 84.63, 85.902),
            "Hinge_Door_RL": unreal.Vector(-180.217, -84.63, 86.169),
            "Hinge_Door_RR": unreal.Vector(-180.217, 84.63, 86.169),
            "Hinge_Hood": unreal.Vector(-71.219, 0.021, 100.838),
            "Hinge_Trunk": unreal.Vector(-341.025, 0.021, 111.718),
            "SteeringWheelPivot": unreal.Vector(-109.087, 39.562, 90.516),
            "WheelFL_Steer": unreal.Vector(3.309, 75.714, 34.896),
            "WheelFR_Steer": unreal.Vector(3.309, -75.672, 34.896),
            "WheelRL_Spin": unreal.Vector(-169.805, 75.714, 34.896),
            "WheelRR_Spin": unreal.Vector(-169.805, -75.672, 34.896),
        }
    elif vehicle_id == "V04":
        desired = {
            "VisualRoot": unreal.Vector(
                0.0,
                0.0,
                47.18,
            )
        }

    components = blueprint_components(blueprint)
    changes = {}
    for name, location in desired.items():
        component = components.get(name)
        if component is None:
            raise RuntimeError(f"{vehicle_id} missing {name}")
        component.modify()
        component.set_relative_location(location, False, False)
        changes[name] = [
            round(float(location.x), 6),
            round(float(location.y), 6),
            round(float(location.z), 6),
        ]
    return changes, components


def repair_visibility(vehicle_id, components):
    changed = {}
    for name in VISUAL_PARTS:
        component = components.get(name)
        if not isinstance(component, unreal.StaticMeshComponent):
            continue
        component.modify()
        component.set_visibility(True, True)
        component.set_editor_property("hidden_in_game", False)
        component.set_editor_property("owner_no_see", False)
        component.set_editor_property("only_owner_see", False)
        changed[name] = {
            "visible": bool(component.is_visible()),
            "hiddenInGame": bool(
                component.get_editor_property("hidden_in_game")
            ),
        }
    if vehicle_id == "V10":
        cdo = unreal.get_default_object(
            unreal.BlueprintEditorLibrary.generated_class(
                asset_library.load_asset(BLUEPRINTS[vehicle_id])
            )
        )
        cdo.set_actor_hidden_in_game(False)
    return changed


def repair_collision_material(vehicle_id):
    if vehicle_id not in ("V09", "V10"):
        return None
    base = (
        f"/Game/VehicleSim/Art/Vehicles/"
        f"{vehicle_id}_{'OffroadSUV' if vehicle_id == 'V09' else 'Van'}"
    )
    collision_path = f"{base}/Collision/SM_{vehicle_id}_Collision"
    preview_path = f"{base}/Collision/{vehicle_id}_CollisionPreview"
    collision = asset_library.load_asset(collision_path)
    if not isinstance(collision, unreal.StaticMesh):
        raise RuntimeError(f"Missing {collision_path}")
    preview = asset_library.load_asset(preview_path)
    if preview is None:
        source = asset_library.load_asset(
            "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/"
            "Materials/MI_V05_CollisionPreview"
        )
        if source is None:
            raise RuntimeError("V05 collision preview material missing")
        preview = source
    collision.modify()
    collision.set_material(0, preview)
    asset_library.save_loaded_asset(collision, False)
    return {
        "collision": collision_path,
        "material": preview.get_path_name(),
        "slot0": (
            collision.get_material(0).get_path_name()
            if collision.get_material(0)
            else None
        ),
    }


def apply_profile(vehicle_id, blueprint):
    profile_path = PROFILES[vehicle_id]
    profile = asset_library.load_asset(profile_path)
    if not isinstance(profile, unreal.VehicleProfileDataAsset):
        raise RuntimeError(f"Missing profile {profile_path}")
    profile.modify()
    profile.set_editor_property("parts", build_parts(vehicle_id))
    asset_library.save_loaded_asset(profile, False)
    persisted = asset_library.load_asset(profile_path)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(
        blueprint
    )
    cdo = unreal.get_default_object(generated_class)
    cdo.modify()
    cdo.set_editor_property("vehicle_profile", persisted)
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    asset_library.save_loaded_asset(blueprint, False)
    rows = []
    for definition in persisted.get_editor_property("parts"):
        rows.append(
            {
                "partId": str(
                    definition.get_editor_property("part_id")
                ),
                "axis": str(
                    definition.get_editor_property("motion_axis")
                ),
                "maxAngleDegrees": float(
                    definition.get_editor_property(
                        "max_angle_degrees"
                    )
                ),
                "enabled": bool(
                    definition.get_editor_property("enabled")
                ),
            }
        )
    return rows


def main():
    result = {
        "status": "PASS",
        "blueprints": {},
        "profiles": {},
        "collisionRepairs": {},
    }
    for vehicle_id in ("V04", "V05", "V09", "V10"):
        blueprint = asset_library.load_asset(BLUEPRINTS[vehicle_id])
        if not isinstance(blueprint, unreal.Blueprint):
            raise RuntimeError(
                f"Missing blueprint {BLUEPRINTS[vehicle_id]}"
            )
        blueprint.modify()
        pivot_changes, components = set_pivot_locations(
            vehicle_id, blueprint
        )
        visibility = repair_visibility(vehicle_id, components)
        unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
        result["blueprints"][vehicle_id] = {
            "pivotChanges": pivot_changes,
            "visibility": visibility,
        }
        result["profiles"][vehicle_id] = apply_profile(
            vehicle_id, blueprint
        )
        collision = repair_collision_material(vehicle_id)
        if collision:
            result["collisionRepairs"][vehicle_id] = collision

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(f"B_C_FEEDBACK_FIX=PASS REPORT={REPORT}")
    unreal.SystemLibrary.quit_editor()


main()
