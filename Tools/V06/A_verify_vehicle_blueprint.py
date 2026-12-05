"""Verify A's V06 Blueprint, profile, sliders, and registry entry."""

import json
import os

import unreal


BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V06"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V06"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
MESH_ROOT = "/Game/VehicleSim/Art/Vehicles/V06_MPV/Meshes"


def component_by_name(cdo, name):
    normalized = name.replace("_", "").lower()
    for component in cdo.get_components_by_class(unreal.SceneComponent):
        if component.get_name().replace("_", "").lower() == normalized:
            return component
    return None


def enum_name(value):
    text = str(value)
    if "." in text:
        text = text.split(".", 1)[1]
    return text.split(":", 1)[0].strip("<>")


def main():
    failures = []
    blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    if not blueprint:
        raise RuntimeError(f"Missing {BP_PATH}")
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    profile = unreal.EditorAssetLibrary.load_asset(PROFILE_PATH)
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
    if not profile or not registry:
        raise RuntimeError("Missing V06 profile or registry")

    expected = {
        "Body": ("VisualRoot", "SM_V06_Body"),
        "Door_FL": ("Hinge_Door_FL", "SM_V06_Door_FL"),
        "Door_FR": ("Hinge_Door_FR", "SM_V06_Door_FR"),
        "Door_RL": ("Hinge_Door_RL", "SM_V06_Door_RL"),
        "Door_RR": ("Hinge_Door_RR", "SM_V06_Door_RR"),
        "Hood": ("Hinge_Hood", "SM_V06_Hood"),
        "Trunk": ("Hinge_Trunk", "SM_V06_Trunk"),
        "SteeringWheel": (
            "SteeringWheelPivot",
            "SM_V06_SteeringWheel",
        ),
        "Wheel_FL": ("WheelFL_Spin", "SM_V06_Wheel_FL"),
        "Wheel_FR": ("WheelFR_Spin", "SM_V06_Wheel_FR"),
        "Wheel_RL": ("WheelRL_Spin", "SM_V06_Wheel_RL"),
        "Wheel_RR": ("WheelRR_Spin", "SM_V06_Wheel_RR"),
    }

    component_results = {}
    for mesh_name, (parent_name, expected_mesh) in expected.items():
        component = component_by_name(cdo, mesh_name)
        if component is None:
            failures.append(f"missing component {mesh_name}")
            continue
        parent = component.get_attach_parent()
        mesh = component.static_mesh
        parent_ok = parent is not None and parent.get_name() == parent_name
        mesh_ok = mesh is not None and mesh.get_name() == expected_mesh
        if not parent_ok:
            failures.append(
                f"{mesh_name} parent={parent.get_name() if parent else None}"
            )
        if not mesh_ok:
            failures.append(
                f"{mesh_name} mesh={mesh.get_name() if mesh else None}"
            )
        component_results[mesh_name] = {
            "parent": parent.get_name() if parent else None,
            "mesh": mesh.get_path_name() if mesh else None,
            "parentOk": parent_ok,
            "meshOk": mesh_ok,
        }

    definitions = profile.get_editor_property("parts")
    definition_results = {}
    for definition in definitions:
        part_id = enum_name(
            definition.get_editor_property("part_id")
        )
        definition_results[part_id] = {
            "componentName": str(
                definition.get_editor_property("component_name")
            ),
            "motionType": enum_name(
                definition.get_editor_property("motion_type")
            ),
            "axis": enum_name(
                definition.get_editor_property("motion_axis")
            ),
            "maxValue": definition.get_editor_property(
                "max_angle_degrees"
            ),
            "enabled": definition.get_editor_property("enabled"),
        }

    for part_id in ("DOOR_RL", "DOOR_RR"):
        value = definition_results.get(part_id)
        if not value or value["motionType"].upper() != "SLIDER":
            failures.append(f"{part_id} is not Slider: {value}")

    registry_ids = []
    for entry in registry.get_editor_property("vehicle_profiles"):
        if hasattr(entry, "get_path_name"):
            registry_ids.append(entry.get_path_name())
        elif hasattr(entry, "get_asset_name"):
            registry_ids.append(entry.get_asset_name())
        else:
            registry_ids.append(str(entry))
    if not any(
        entry.endswith(
            "/DA_VehicleProfile_V06.DA_VehicleProfile_V06"
        )
        for entry in registry_ids
    ):
        failures.append("V06 missing from registry")

    wheel_radius = cdo.get_editor_property("wheel_radius_meters")
    if wheel_radius <= 0.05:
        failures.append(f"invalid wheel radius {wheel_radius}")

    report = {
        "status": "PASS" if not failures else "FAIL",
        "blueprint": blueprint.get_path_name(),
        "profile": profile.get_path_name(),
        "wheelRadiusMeters": wheel_radius,
        "registry": registry_ids,
        "componentResults": component_results,
        "partDefinitions": definition_results,
        "failures": failures,
    }
    output_path = os.path.join(
        unreal.Paths.project_saved_dir(),
        "V06",
        "A_V06BlueprintVerification.json",
    )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(
        "V06_A_VERIFY: "
        f"status={report['status']} "
        f"wheelRadiusM={wheel_radius:.6f} "
        f"failures={failures} "
        f"report={output_path}"
    )
    if failures:
        raise RuntimeError(f"V06 verification failed: {failures}")


main()
