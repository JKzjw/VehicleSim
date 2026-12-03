"""Verify A's V05 Blueprint, profile, and registry integration."""

import unreal


BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"


def component_by_name(cdo, name):
    normalized = name.replace("_", "").lower()
    for component in cdo.get_components_by_class(unreal.SceneComponent):
        if component.get_name().replace("_", "").lower() == normalized:
            return component
    return None


def main():
    blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    profile = unreal.EditorAssetLibrary.load_asset(PROFILE_PATH)
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)

    expected = {
        "Body": "VisualRoot",
        "Door_FL": "Hinge_Door_FL",
        "Door_FR": "Hinge_Door_FR",
        "Trunk": "Hinge_Trunk",
        "SteeringWheel": "SteeringWheelPivot",
        "Wheel_FL": "WheelFL_Spin",
        "Wheel_FR": "WheelFR_Spin",
        "Wheel_RL": "WheelRL_Spin",
        "Wheel_RR": "WheelRR_Spin",
    }
    failures = []
    for mesh_name, parent_name in expected.items():
        component = component_by_name(cdo, mesh_name)
        if component is None:
            failures.append(f"missing component {mesh_name}")
            continue
        parent = component.get_attach_parent()
        if parent is None or parent.get_name() != parent_name:
            failures.append(
                f"{mesh_name} parent="
                f"{parent.get_name() if parent else None}"
            )
        mesh = component.static_mesh
        if mesh is None or f"SM_V05_{mesh_name.replace('Body', 'Body')}" not in mesh.get_name():
            failures.append(f"{mesh_name} mesh={mesh.get_name() if mesh else None}")

    parts = profile.get_editor_property("parts")
    disabled = {
        str(part.get_editor_property("part_id"))
        for part in parts
        if not part.get_editor_property("enabled")
    }
    if len(disabled) != 3:
        failures.append(f"disabled part count={len(disabled)}")

    registry_ids = []
    for entry in registry.get_editor_property("vehicle_profiles"):
        registry_ids.append(
            entry.get_asset_name()
            if hasattr(entry, "get_asset_name")
            else entry.get_name()
            if hasattr(entry, "get_name")
            else str(entry)
        )
    if "DA_VehicleProfile_V05" not in registry_ids:
        failures.append("V05 missing from registry")

    unreal.log(
        "V05_A_VERIFY: "
        f"status={'PASS' if not failures else 'FAIL'} "
        f"failures={failures} "
        f"disabled={sorted(disabled)} "
        f"registry={registry_ids}"
    )


main()
