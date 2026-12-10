"""Normalize four doors and hood definitions across the available vehicles."""

import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_TenVehicleParts_2026-12-10"
    / "door_hood_profile_fix.json"
)
VEHICLE_IDS = ("V01", "V03", "V04", "V05", "V06", "V07", "V08", "V09", "V10")
PROFILE_FMT = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_{vehicle_id}"
BLUEPRINT_FMT = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_{vehicle_id}"

PART_SPECS = (
    (
        unreal.VehiclePartId.DOOR_FL,
        "Door_FL",
        unreal.VehicleMotionAxis.Z,
        70.0,
    ),
    (
        unreal.VehiclePartId.DOOR_FR,
        "Door_FR",
        unreal.VehicleMotionAxis.Z,
        -70.0,
    ),
    (
        unreal.VehiclePartId.DOOR_RL,
        "Door_RL",
        unreal.VehicleMotionAxis.Z,
        70.0,
    ),
    (
        unreal.VehiclePartId.DOOR_RR,
        "Door_RR",
        unreal.VehicleMotionAxis.Z,
        -70.0,
    ),
    (
        unreal.VehiclePartId.HOOD,
        "Hood",
        unreal.VehicleMotionAxis.Y,
        -55.0,
    ),
)
PART_IDS = {spec[0] for spec in PART_SPECS}


def part_id(part):
    return part.get_editor_property("part_id")


def part_row(part):
    return {
        "partId": str(part_id(part)),
        "componentName": str(part.get_editor_property("component_name")),
        "motionType": str(part.get_editor_property("motion_type")),
        "motionAxis": str(part.get_editor_property("motion_axis")),
        "maxAngleDegrees": float(
            part.get_editor_property("max_angle_degrees")
        ),
        "defaultTarget": float(part.get_editor_property("default_target")),
        "enabled": bool(part.get_editor_property("enabled")),
    }


def apply_spec(part, spec):
    part_id_value, component_name, axis, angle = spec
    part.set_editor_property("part_id", part_id_value)
    part.set_editor_property("component_name", unreal.Name(component_name))
    part.set_editor_property(
        "motion_type", unreal.VehiclePartMotionType.HINGE
    )
    part.set_editor_property("motion_axis", axis)
    part.set_editor_property("default_target", 0.0)
    part.set_editor_property("max_angle_degrees", angle)
    part.set_editor_property("enabled", True)


def load_profile_template():
    template = unreal.EditorAssetLibrary.load_asset(
        PROFILE_FMT.format(vehicle_id="V08")
    )
    if not isinstance(template, unreal.VehicleProfileDataAsset):
        raise RuntimeError("Missing V08 profile template")
    rows = {}
    for part in template.get_editor_property("parts"):
        rows[part_id(part)] = part
    for spec in PART_SPECS:
        if spec[0] not in rows:
            raise RuntimeError(f"V08 template missing part {spec[0]}")
    return rows


def main():
    asset_library = unreal.EditorAssetLibrary
    template_rows = load_profile_template()
    vehicles = []
    failures = []

    for vehicle_id in VEHICLE_IDS:
        profile_path = PROFILE_FMT.format(vehicle_id=vehicle_id)
        blueprint_path = BLUEPRINT_FMT.format(vehicle_id=vehicle_id)
        profile = asset_library.load_asset(profile_path)
        blueprint = asset_library.load_asset(blueprint_path)
        vehicle_result = {
            "vehicleId": vehicle_id,
            "profile": profile_path,
            "blueprint": blueprint_path,
            "status": "FAIL",
            "failures": [],
            "partsBefore": [],
            "partsAfter": [],
            "profileLinkedToBlueprint": False,
        }
        if not isinstance(profile, unreal.VehicleProfileDataAsset):
            vehicle_result["failures"].append("VehicleProfile missing")
            vehicles.append(vehicle_result)
            failures.extend(vehicle_result["failures"])
            continue
        if not isinstance(blueprint, unreal.Blueprint):
            vehicle_result["failures"].append("Blueprint missing")
            vehicles.append(vehicle_result)
            failures.extend(vehicle_result["failures"])
            continue

        parts = list(profile.get_editor_property("parts"))
        vehicle_result["partsBefore"] = [part_row(part) for part in parts]
        rows_by_id = {part_id(part): index for index, part in enumerate(parts)}

        # V04 currently has an empty profile array and relies on defaults.
        # Seed it from V08 so all required hinge definitions are persisted.
        if not parts:
            parts = [template_rows[key] for key in template_rows]
            rows_by_id = {
                part_id(part): index for index, part in enumerate(parts)
            }

        for spec in PART_SPECS:
            index = rows_by_id.get(spec[0])
            if index is None:
                part = template_rows[spec[0]]
                parts.append(part)
                rows_by_id[spec[0]] = len(parts) - 1
                index = rows_by_id[spec[0]]
            apply_spec(parts[index], spec)

        parts.sort(key=lambda part: int(part_id(part).value))
        profile.modify()
        profile.set_editor_property("parts", parts)
        asset_library.save_loaded_asset(profile, False)

        generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
        if generated_class is None:
            unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
            generated_class = unreal.BlueprintEditorLibrary.generated_class(
                blueprint
            )
        if generated_class is None:
            vehicle_result["failures"].append("GeneratedClass unavailable")
        else:
            cdo = unreal.get_default_object(generated_class)
            cdo.modify()
            cdo.set_editor_property("vehicle_profile", profile)
            unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
            asset_library.save_loaded_asset(blueprint, False)
            vehicle_result["profileLinkedToBlueprint"] = True

        vehicle_result["partsAfter"] = [part_row(part) for part in parts]
        normalized = {
            part.get_editor_property("part_id"): part
            for part in parts
            if part.get_editor_property("part_id") in PART_IDS
        }
        for spec in PART_SPECS:
            row = normalized.get(spec[0])
            if row is None:
                vehicle_result["failures"].append(f"{spec[0]} missing after fix")
                continue
            expected_axis = spec[2]
            expected_angle = spec[3]
            if row.get_editor_property("motion_type") != unreal.VehiclePartMotionType.HINGE:
                vehicle_result["failures"].append(f"{spec[0]} is not HINGE")
            if row.get_editor_property("motion_axis") != expected_axis:
                vehicle_result["failures"].append(f"{spec[0]} axis mismatch")
            if abs(
                float(row.get_editor_property("max_angle_degrees"))
                - expected_angle
            ) > 1.0e-4:
                vehicle_result["failures"].append(f"{spec[0]} angle mismatch")
            if not bool(row.get_editor_property("enabled")):
                vehicle_result["failures"].append(f"{spec[0]} disabled")

        vehicle_result["status"] = (
            "PASS" if not vehicle_result["failures"] else "FAIL"
        )
        failures.extend(
            f"{vehicle_id}: {failure}"
            for failure in vehicle_result["failures"]
        )
        vehicles.append(vehicle_result)
        unreal.log(
            f"G2_DOOR_HOOD_FIX {vehicle_id}={vehicle_result['status']} "
            f"failures={vehicle_result['failures']}"
        )

    report = {
        "status": "PASS" if not failures else "FAIL",
        "scope": "Persist four-door and hood hinge behavior on available vehicles",
        "vehicleCount": len(VEHICLE_IDS),
        "failures": failures,
        "vehicles": vehicles,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"G2_DOOR_HOOD_PROFILE_FIX={report['status']} "
        f"vehicles={len(VEHICLE_IDS)} failures={failures} "
        f"report={REPORT_PATH}"
    )
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
