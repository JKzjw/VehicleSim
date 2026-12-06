"""Verify V01 Blueprint hierarchy, pivots, profile, physics, and registry."""

import json
import os

import unreal


BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V01"
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V01"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
MESH_PATH = "/Game/VehicleSim/Art/Vehicles/V01_Sedan/Meshes"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V01",
    "blueprint_verify.json",
)

EXPECTED = {
    "Body": ("VisualRoot", "SM_V01_Body", (0, 0, 0)),
    "Door_FL": ("Hinge_Door_FL", "SM_V01_Door_FL", None),
    "Door_FR": ("Hinge_Door_FR", "SM_V01_Door_FR", None),
    "Door_RL": ("Hinge_Door_RL", "SM_V01_Door_RL", None),
    "Door_RR": ("Hinge_Door_RR", "SM_V01_Door_RR", None),
    "Hood": ("Hinge_Hood", "SM_V01_Hood", None),
    "Trunk": ("Hinge_Trunk", "SM_V01_Trunk", None),
    "SteeringWheel": (
        "SteeringWheelPivot",
        "SM_V01_SteeringWheel",
        None,
    ),
    "Wheel_FL": ("WheelFL_Spin", "SM_V01_Wheel_FL", None),
    "Wheel_FR": ("WheelFR_Spin", "SM_V01_Wheel_FR", None),
    "Wheel_RL": ("WheelRL_Spin", "SM_V01_Wheel_RL", None),
    "Wheel_RR": ("WheelRR_Spin", "SM_V01_Wheel_RR", None),
}

PIVOTS = {
    "Hinge_Door_FL": (112.3621, -70.0, 82.0),
    "Hinge_Door_FR": (112.3622, 70.0, 82.0),
    "Hinge_Door_RL": (-119.4536, -70.0, 82.0),
    "Hinge_Door_RR": (-119.4536, 70.0, 82.0),
    "Hinge_Hood": (73.8304, -0.0176, 82.0),
    "Hinge_Trunk": (-84.5691, -0.0176, 82.0),
    "SteeringWheelPivot": (34.5315, 34.8219, 76.0995),
    "WheelFL_Steer": (129.4496, -71.9176, 30.5644),
    "WheelFR_Steer": (129.4496, 71.9176, 30.5644),
    "WheelRL_Spin": (-129.4496, -71.9176, 30.5644),
    "WheelRR_Spin": (-129.4496, 71.9176, 30.5644),
}


def component_by_name(owner, name):
    normalized = name.replace("_", "").lower()
    for component in owner.get_components_by_class(
        unreal.SceneComponent
    ):
        if component.get_name().replace("_", "").lower() == normalized:
            return component
    return None


def near(actual, expected, tolerance=0.2):
    return (
        abs(float(actual.x) - expected[0]) <= tolerance
        and abs(float(actual.y) - expected[1]) <= tolerance
        and abs(float(actual.z) - expected[2]) <= tolerance
    )


def main():
    blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    if not isinstance(blueprint, unreal.Blueprint):
        raise RuntimeError("V01 Blueprint missing")
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    profile = unreal.EditorAssetLibrary.load_asset(PROFILE_PATH)
    physics = unreal.EditorAssetLibrary.load_asset(PHYSICS_PATH)
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)

    failures = []
    component_report = {}
    for component_name, (parent_name, mesh_name, expected_location) in EXPECTED.items():
        component = component_by_name(cdo, component_name)
        if component is None:
            failures.append(f"missing component {component_name}")
            continue
        parent = component.get_attach_parent()
        if parent is None or parent.get_name() != parent_name:
            failures.append(
                f"{component_name} parent="
                f"{parent.get_name() if parent else None}"
            )
        mesh = component.get_editor_property("static_mesh")
        if mesh is None or mesh.get_name() != mesh_name:
            failures.append(
                f"{component_name} mesh="
                f"{mesh.get_name() if mesh else None}"
            )
        elif mesh.get_editor_property("static_materials"):
            for index, slot in enumerate(
                mesh.get_editor_property("static_materials")
            ):
                material = component.get_material(index)
                if not material:
                    failures.append(
                        f"{component_name} empty material slot {index}"
                    )
        if expected_location and not near(
            component.relative_location,
            expected_location,
        ):
            failures.append(f"{component_name} location")
        component_report[component_name] = {
            "mesh": mesh.get_name() if mesh else None,
            "parent": parent.get_name() if parent else None,
            "location": [
                round(float(component.relative_location.x), 3),
                round(float(component.relative_location.y), 3),
                round(float(component.relative_location.z), 3),
            ],
        }

    for pivot_name, expected_location in PIVOTS.items():
        pivot = component_by_name(cdo, pivot_name)
        if pivot is None:
            failures.append(f"missing pivot {pivot_name}")
            continue
        actual = pivot.relative_location
        if not near(actual, expected_location):
            failures.append(f"{pivot_name} location")
        component_report[pivot_name] = {
            "location": [
                round(float(actual.x), 3),
                round(float(actual.y), 3),
                round(float(actual.z), 3),
            ]
        }

    root = component_by_name(cdo, "VehicleRoot")
    collision = unreal.EditorAssetLibrary.load_asset(
        f"{MESH_PATH}/SM_V01_Collision"
    )
    if root is None or root.get_editor_property("static_mesh") != collision:
        failures.append("VehicleRoot collision mesh mismatch")
    static_mesh_subsystem = unreal.get_editor_subsystem(
        unreal.StaticMeshEditorSubsystem
    )
    if (
        collision
        and static_mesh_subsystem.get_simple_collision_count(collision) <= 0
    ):
        failures.append("collision mesh has no simple collision")

    if not isinstance(profile, unreal.VehicleProfileDataAsset):
        failures.append("vehicle profile missing")
    else:
        if profile.get_editor_property("asset_id") != "V01":
            failures.append("profile asset_id mismatch")
        if profile.get_editor_property("physics_profile") != physics:
            failures.append("profile physics binding mismatch")
        parts = profile.get_editor_property("parts")
        if len(parts) != 12 or not all(
            part.get_editor_property("enabled") for part in parts
        ):
            failures.append("profile part definitions invalid")

    if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
        failures.append("physics profile missing")
    elif physics.get_editor_property("chassis_collision_mesh") != collision:
        failures.append("physics collision binding mismatch")

    registry_names = []
    if registry:
        for entry in registry.get_editor_property("vehicle_profiles"):
            registry_names.append(entry.get_name())
    if "DA_VehicleProfile_V01" not in registry_names:
        failures.append("V01 missing from registry")

    report = {
        "status": "PASS" if not failures else "FAIL",
        "failures": failures,
        "blueprint": BP_PATH,
        "generatedClass": generated_class.get_name(),
        "components": component_report,
        "registryProfiles": registry_names,
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(
        "V01_VERIFY: "
        f"status={report['status']} failures={failures}"
    )


main()
