"""Audit four doors and the hood on every available G2 vehicle."""

import json
import math
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "C"
    / "G2_TenVehicleParts_2026-12-10"
    / "nine_vehicle_parts_audit.json"
)
VEHICLE_IDS = ("V01", "V03", "V04", "V05", "V06", "V07", "V08", "V09", "V10")
MISSING_VEHICLE_ID = "V02"
BLUEPRINT_FMT = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_{vehicle_id}"
PROFILE_FMT = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_{vehicle_id}"

PARTS = (
    unreal.VehiclePartId.DOOR_FL,
    unreal.VehiclePartId.DOOR_FR,
    unreal.VehiclePartId.DOOR_RL,
    unreal.VehiclePartId.DOOR_RR,
    unreal.VehiclePartId.HOOD,
)
PIVOT_NAMES = {
    unreal.VehiclePartId.DOOR_FL: "Hinge_Door_FL",
    unreal.VehiclePartId.DOOR_FR: "Hinge_Door_FR",
    unreal.VehiclePartId.DOOR_RL: "Hinge_Door_RL",
    unreal.VehiclePartId.DOOR_RR: "Hinge_Door_RR",
    unreal.VehiclePartId.HOOD: "Hinge_Hood",
}
MESH_NAMES = {
    unreal.VehiclePartId.DOOR_FL: "Door_FL",
    unreal.VehiclePartId.DOOR_FR: "Door_FR",
    unreal.VehiclePartId.DOOR_RL: "Door_RL",
    unreal.VehiclePartId.DOOR_RR: "Door_RR",
    unreal.VehiclePartId.HOOD: "Hood",
}
EXPECTED_HORIZONTAL_SIGN = {
    unreal.VehiclePartId.DOOR_FL: -1.0,
    unreal.VehiclePartId.DOOR_FR: 1.0,
    unreal.VehiclePartId.DOOR_RL: -1.0,
    unreal.VehiclePartId.DOOR_RR: 1.0,
}


def quat_delta_degrees(left, right):
    dot = abs(
        left.x * right.x
        + left.y * right.y
        + left.z * right.z
        + left.w * right.w
    )
    dot = min(max(dot, 0.0), 1.0)
    return math.degrees(2.0 * math.acos(dot))


def component_map(actor):
    return {
        component.get_name(): component
        for component in actor.get_components_by_class(unreal.SceneComponent)
    }


def bounds_center(component):
    local_origin, _local_extent = component.get_local_bounds()
    return component.get_world_transform().transform_location(local_origin)


def to_vehicle_local(vehicle, world_location):
    return vehicle.get_actor_transform().inverse_transform_location(
        world_location
    )


def vector_values(vector):
    return [
        round(float(vector.x), 4),
        round(float(vector.y), 4),
        round(float(vector.z), 4),
    ]


def profile_part_rows(profile):
    rows = {}
    if not isinstance(profile, unreal.VehicleProfileDataAsset):
        return rows
    for part in profile.get_editor_property("parts"):
        part_id = part.get_editor_property("part_id")
        if part_id not in PARTS:
            continue
        rows[part_id] = {
            "motionType": str(part.get_editor_property("motion_type")),
            "motionAxis": str(part.get_editor_property("motion_axis")),
            "maxAngleDegrees": float(
                part.get_editor_property("max_angle_degrees")
            ),
            "enabled": bool(part.get_editor_property("enabled")),
            "componentName": str(
                part.get_editor_property("component_name")
            ),
        }
    return rows


def audit_vehicle(vehicle_id, location):
    blueprint_path = BLUEPRINT_FMT.format(vehicle_id=vehicle_id)
    profile_path = PROFILE_FMT.format(vehicle_id=vehicle_id)
    result = {
        "vehicleId": vehicle_id,
        "blueprint": blueprint_path,
        "profile": profile_path,
        "status": "FAIL",
        "failures": [],
        "partResults": {},
    }

    asset_library = unreal.EditorAssetLibrary
    blueprint = asset_library.load_asset(blueprint_path)
    profile = asset_library.load_asset(profile_path)
    if not isinstance(blueprint, unreal.Blueprint):
        result["failures"].append("Blueprint missing")
        return result
    if not isinstance(profile, unreal.VehicleProfileDataAsset):
        result["failures"].append("VehicleProfile missing")
        return result

    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
        generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated_class is None:
        result["failures"].append("GeneratedClass unavailable")
        return result

    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    vehicle = actor_subsystem.spawn_actor_from_class(
        generated_class,
        location,
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if vehicle is None:
        result["failures"].append("Unable to spawn vehicle")
        return result

    vehicle.set_actor_label(f"G2_Audit_{vehicle_id}")
    vehicle.refresh_part_bindings()
    controller = vehicle.get_editor_property("vehicle_part_controller")
    components = component_map(vehicle)
    profile_rows = profile_part_rows(profile)
    initial_pivots = {}
    initial_centers = {}

    for part_id in PARTS:
        pivot = components.get(PIVOT_NAMES[part_id])
        mesh = components.get(MESH_NAMES[part_id])
        if pivot is None:
            result["failures"].append(f"{part_id}: pivot missing")
            continue
        if mesh is None:
            result["failures"].append(f"{part_id}: mesh missing")
            continue
        if not controller.has_part(part_id):
            result["failures"].append(f"{part_id}: controller part missing")
            continue
        if part_id not in profile_rows:
            result["failures"].append(f"{part_id}: profile definition missing")
        initial_pivots[part_id] = pivot.get_relative_transform()
        initial_centers[part_id] = bounds_center(mesh)

    for part_id in PARTS:
        if part_id not in initial_pivots:
            continue
        pivot = components[PIVOT_NAMES[part_id]]
        mesh = components[MESH_NAMES[part_id]]
        opened = controller.set_part_target(part_id, 1.0, True)
        current = controller.get_part_current_value(part_id)
        rotation_delta = quat_delta_degrees(
            initial_pivots[part_id].rotation,
            pivot.get_relative_transform().rotation,
        )
        before_local = to_vehicle_local(vehicle, initial_centers[part_id])
        after_center = bounds_center(mesh)
        after_local = to_vehicle_local(vehicle, after_center)
        displacement = after_local - before_local
        part_result = {
            "setTargetAccepted": bool(opened),
            "current": round(float(current), 6),
            "rotationDeltaDegrees": round(float(rotation_delta), 4),
            "centerDisplacementVehicleCm": vector_values(displacement),
            "centerRiseCm": round(float(after_center.z - initial_centers[part_id].z), 4),
            "profile": profile_rows.get(part_id),
        }
        result["partResults"][str(part_id)] = part_result

        if not opened:
            result["failures"].append(f"{part_id}: SetPartTarget returned false")
        if abs(current - 1.0) > 1.0e-4:
            result["failures"].append(
                f"{part_id}: current {current:.6f} != 1.0"
            )
        if rotation_delta < 1.0:
            result["failures"].append(
                f"{part_id}: rotation delta {rotation_delta:.4f} < 1 degree"
            )
        if part_id == unreal.VehiclePartId.HOOD:
            if after_center.z - initial_centers[part_id].z <= 3.0:
                result["failures"].append(
                    f"{part_id}: upward center rise "
                    f"{after_center.z - initial_centers[part_id].z:.4f} <= 3 cm"
                )
        else:
            expected_sign = EXPECTED_HORIZONTAL_SIGN[part_id]
            signed_displacement = displacement.y * expected_sign
            if signed_displacement <= 1.0:
                result["failures"].append(
                    f"{part_id}: outward displacement wrong "
                    f"dY={displacement.y:.4f}, expected sign {expected_sign:+.0f}"
                )

    controller.reset_all_parts()
    for part_id in PARTS:
        if part_id not in initial_pivots:
            continue
        pivot = components[PIVOT_NAMES[part_id]]
        reset_delta = quat_delta_degrees(
            initial_pivots[part_id].rotation,
            pivot.get_relative_transform().rotation,
        )
        current = controller.get_part_current_value(part_id)
        result["partResults"][str(part_id)]["resetCurrent"] = round(
            float(current), 6
        )
        result["partResults"][str(part_id)][
            "resetRotationDeltaDegrees"
        ] = round(float(reset_delta), 4)
        if abs(current) > 1.0e-4:
            result["failures"].append(
                f"{part_id}: reset current {current:.6f} != 0"
            )
        if reset_delta > 0.01:
            result["failures"].append(
                f"{part_id}: reset rotation delta {reset_delta:.4f} > 0.01"
            )

    actor_subsystem.destroy_actor(vehicle)
    result["status"] = "PASS" if not result["failures"] else "FAIL"
    return result


def main():
    vehicles = []
    for index, vehicle_id in enumerate(VEHICLE_IDS):
        column = index % 3
        row = index // 3
        location = unreal.Vector(
            float(row * 1200),
            float(column * 700),
            10000.0 + float(index * 1000),
        )
        vehicle_result = audit_vehicle(vehicle_id, location)
        vehicles.append(vehicle_result)
        unreal.log(
            f"G2_VEHICLE_PARTS_AUDIT {vehicle_id}={vehicle_result['status']} "
            f"failures={vehicle_result['failures']}"
        )

    asset_library = unreal.EditorAssetLibrary
    missing_blueprint = not asset_library.does_asset_exist(
        BLUEPRINT_FMT.format(vehicle_id=MISSING_VEHICLE_ID)
    )
    missing_profile = not asset_library.does_asset_exist(
        PROFILE_FMT.format(vehicle_id=MISSING_VEHICLE_ID)
    )
    passed = sum(1 for vehicle in vehicles if vehicle["status"] == "PASS")
    report = {
        "status": (
            "PASS"
            if passed == len(VEHICLE_IDS) and not missing_blueprint
            and not missing_profile
            else "FAIL"
        ),
        "scope": "G2 ten-vehicle four-door and hood audit",
        "expectedVehicleIds": [f"V{index:02d}" for index in range(1, 11)],
        "availableVehicleIds": list(VEHICLE_IDS),
        "availableVehiclesTested": len(VEHICLE_IDS),
        "availableVehiclesPassed": passed,
        "allAvailableVehiclesPassed": passed == len(VEHICLE_IDS),
        "missingVehicleId": MISSING_VEHICLE_ID,
        "missingVehicle": {
            "blueprintMissing": missing_blueprint,
            "profileMissing": missing_profile,
        },
        "tenVehicleAuditComplete": (
            passed == len(VEHICLE_IDS)
            and not missing_blueprint
            and not missing_profile
        ),
        "vehicles": vehicles,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"G2_NINE_VEHICLE_PARTS_AUDIT={report['status']} "
        f"passed={passed}/{len(VEHICLE_IDS)} "
        f"V02BlueprintMissing={missing_blueprint} "
        f"V02ProfileMissing={missing_profile} report={REPORT_PATH}"
    )
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
