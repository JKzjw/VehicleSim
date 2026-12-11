"""Repair V05 profile to expose all 12 current Maserati part bindings."""

from __future__ import annotations

import json
from pathlib import Path

import unreal


PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05"
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V05"
BODY_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/Meshes/SM_V05_Body"
)
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"
REPORT_PATH = (
    Path(unreal.Paths.project_dir())
    / "Docs"
    / "Reports"
    / "A"
    / "V05_Maserati_2026-12-11"
    / "V05_Profile_Parts_Repair.json"
)


def part(
    part_id,
    component_name,
    motion_type,
    motion_axis,
    max_angle=0.0,
):
    definition = unreal.VehiclePartDefinition()
    definition.set_editor_property("part_id", part_id)
    definition.set_editor_property(
        "component_name",
        unreal.Name(component_name),
    )
    definition.set_editor_property("motion_type", motion_type)
    definition.set_editor_property("motion_axis", motion_axis)
    definition.set_editor_property("default_target", 0.0)
    definition.set_editor_property("max_angle_degrees", max_angle)
    definition.set_editor_property("enabled", True)
    return definition


def main():
    asset_library = unreal.EditorAssetLibrary
    profile = asset_library.load_asset(PROFILE_PATH)
    physics = asset_library.load_asset(PHYSICS_PATH)
    body = asset_library.load_asset(BODY_PATH)
    blueprint = asset_library.load_asset(BLUEPRINT_PATH)
    if not isinstance(profile, unreal.VehicleProfileDataAsset):
        raise RuntimeError("DA_VehicleProfile_V05 missing")
    if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
        raise RuntimeError("DA_VehiclePhysics_V05 missing")
    if not isinstance(body, unreal.StaticMesh):
        raise RuntimeError("V05 Body missing")
    if not isinstance(blueprint, unreal.Blueprint):
        raise RuntimeError("BP_Vehicle_V05 missing")

    generated_class = unreal.BlueprintEditorLibrary.generated_class(
        blueprint
    )
    parts = [
        part(
            unreal.VehiclePartId.BODY,
            "Body",
            unreal.VehiclePartMotionType.STATIC,
            unreal.VehicleMotionAxis.Z,
        ),
        part(
            unreal.VehiclePartId.DOOR_FL,
            "Door_FL",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            -68.0,
        ),
        part(
            unreal.VehiclePartId.DOOR_FR,
            "Door_FR",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            68.0,
        ),
        part(
            unreal.VehiclePartId.DOOR_RL,
            "Door_RL",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            -68.0,
        ),
        part(
            unreal.VehiclePartId.DOOR_RR,
            "Door_RR",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Z,
            68.0,
        ),
        part(
            unreal.VehiclePartId.HOOD,
            "Hood",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Y,
            -65.0,
        ),
        part(
            unreal.VehiclePartId.TRUNK,
            "Trunk",
            unreal.VehiclePartMotionType.HINGE,
            unreal.VehicleMotionAxis.Y,
            80.0,
        ),
        part(
            unreal.VehiclePartId.WHEEL_FL,
            "Wheel_FL",
            unreal.VehiclePartMotionType.STEER_SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        part(
            unreal.VehiclePartId.WHEEL_FR,
            "Wheel_FR",
            unreal.VehiclePartMotionType.STEER_SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        part(
            unreal.VehiclePartId.WHEEL_RL,
            "Wheel_RL",
            unreal.VehiclePartMotionType.SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        part(
            unreal.VehiclePartId.WHEEL_RR,
            "Wheel_RR",
            unreal.VehiclePartMotionType.SPIN,
            unreal.VehicleMotionAxis.Y,
        ),
        part(
            unreal.VehiclePartId.STEERING_WHEEL,
            "SteeringWheel",
            unreal.VehiclePartMotionType.ROTATE,
            unreal.VehicleMotionAxis.X,
            180.0,
        ),
    ]

    profile.modify()
    profile.set_editor_property("asset_id", unreal.Name("V05"))
    profile.set_editor_property(
        "display_name",
        unreal.Text("2004 Maserati Quattroporte (M139)"),
    )
    profile.set_editor_property("vehicle_class", unreal.Name("SportsCar"))
    profile.set_editor_property("owner", unreal.Name("B"))
    profile.set_editor_property("vehicle_blueprint", generated_class)
    profile.set_editor_property("body_mesh", body)
    profile.set_editor_property("physics_profile", physics)
    profile.set_editor_property("parts", parts)
    profile.set_editor_property("enabled", True)
    asset_library.save_loaded_asset(profile, False)

    persisted = asset_library.load_asset(PROFILE_PATH)
    persisted_parts = list(persisted.get_editor_property("parts"))
    ids = [
        str(item.get_editor_property("part_id"))
        for item in persisted_parts
    ]
    report = {
        "status": "PASS" if len(persisted_parts) == 12 else "FAIL",
        "profile": persisted.get_path_name(),
        "partCount": len(persisted_parts),
        "partIds": ids,
        "allEnabled": all(
            bool(item.get_editor_property("enabled"))
            for item in persisted_parts
        ),
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"V05_PROFILE_PARTS_REPAIR={report['status']} report={REPORT_PATH}"
    )
    if report["status"] != "PASS":
        raise RuntimeError("V05 profile part repair failed")


main()
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
