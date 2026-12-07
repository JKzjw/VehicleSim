"""Verify V07 Blueprint, profiles, collision proxy, and registry entry."""

import json
import os

import unreal


BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V07"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V07"
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V07"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
PROXY_PATH = "/Game/VehicleSim/Data/Collision/SM_V07_PhysicsProxy"
REPORT_PATH = "Docs/Reports/C/V07BlueprintIntegration.json"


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


def vector_values(vector):
    return [vector.x, vector.y, vector.z]


def main():
    failures = []
    blueprint = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    vehicle_profile = unreal.EditorAssetLibrary.load_asset(PROFILE_PATH)
    physics_profile = unreal.EditorAssetLibrary.load_asset(PHYSICS_PATH)
    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
    proxy = unreal.EditorAssetLibrary.load_asset(PROXY_PATH)
    if not all((blueprint, vehicle_profile, physics_profile, registry, proxy)):
        raise RuntimeError("One or more V07 integration assets are missing")

    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    expected = {
        "Body": ("VisualRoot", "SM_V07_Body"),
        "Door_FL": ("Hinge_Door_FL", "SM_V07_Door_FL"),
        "Door_FR": ("Hinge_Door_FR", "SM_V07_Door_FR"),
        "Door_RL": ("Hinge_Door_RL", "SM_V07_Door_RL"),
        "Door_RR": ("Hinge_Door_RR", "SM_V07_Door_RR"),
        "Hood": ("Hinge_Hood", "SM_V07_Hood"),
        "Trunk": ("Hinge_Trunk", "SM_V07_Trunk"),
        "SteeringWheel": (
            "SteeringWheelPivot",
            "SM_V07_SteeringWheel",
        ),
        "Wheel_FL": ("WheelFL_Spin", "SM_V07_Wheel_FL"),
        "Wheel_FR": ("WheelFR_Spin", "SM_V07_Wheel_FR"),
        "Wheel_RL": ("WheelRL_Spin", "SM_V07_Wheel_RL"),
        "Wheel_RR": ("WheelRR_Spin", "SM_V07_Wheel_RR"),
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
        collision_ok = (
            component.get_collision_enabled()
            == unreal.CollisionEnabled.NO_COLLISION
        )
        if not parent_ok:
            failures.append(
                f"{mesh_name} parent={parent.get_name() if parent else None}"
            )
        if not mesh_ok:
            failures.append(
                f"{mesh_name} mesh={mesh.get_name() if mesh else None}"
            )
        if not collision_ok:
            failures.append(f"{mesh_name} collision is not NoCollision")
        component_results[mesh_name] = {
            "parent": parent.get_name() if parent else None,
            "mesh": mesh.get_path_name() if mesh else None,
            "parentOk": parent_ok,
            "meshOk": mesh_ok,
            "collisionValue": str(component.get_collision_enabled()),
            "collisionDisabled": collision_ok,
        }

    definitions = vehicle_profile.get_editor_property("parts")
    definition_results = {}
    for definition in definitions:
        part_id = enum_name(definition.get_editor_property("part_id"))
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
    if len(definition_results) != 12:
        failures.append(f"part definition count={len(definition_results)}")
    for part_id in ("DOOR_FL", "DOOR_FR", "DOOR_RL", "DOOR_RR"):
        definition = definition_results.get(part_id)
        if not definition or definition["motionType"].upper() != "HINGE":
            failures.append(f"{part_id} is not Hinge: {definition}")

    root = cdo.get_editor_property("vehicle_root")
    root_mesh = root.get_editor_property("static_mesh")
    root_mesh_ok = (
        root_mesh is not None
        and root_mesh.get_name() == "SM_V07_PhysicsProxy"
    )
    if not root_mesh_ok:
        failures.append(
            "VehicleRoot mesh="
            f"{root_mesh.get_name() if root_mesh else None}"
        )

    body_setup = proxy.get_editor_property("body_setup")
    agg_geom = body_setup.get_editor_property("agg_geom")
    box_count = len(agg_geom.get_editor_property("box_elems"))
    if box_count != 4:
        failures.append(f"simple collision box count={box_count}")
    if proxy.get_num_triangles(0) != 48:
        failures.append(
            f"collision triangles={proxy.get_num_triangles(0)}"
        )

    physics_values = {
        "massKg": physics_profile.get_editor_property("mass_kg"),
        "centerOfMass": vector_values(
            physics_profile.get_editor_property("center_of_mass")
        ),
        "chassisFloorClearanceCm": physics_profile.get_editor_property(
            "chassis_floor_clearance_cm"
        ),
        "wheelRadiusCm": physics_profile.get_editor_property(
            "wheel_radius_cm"
        ),
        "maxEngineTorqueNm": physics_profile.get_editor_property(
            "max_engine_torque_nm"
        ),
        "maxBrakeTorqueNm": physics_profile.get_editor_property(
            "max_brake_torque_nm"
        ),
    }
    if abs(physics_values["massKg"] - 2059.0) > 0.1:
        failures.append("mass mismatch")
    if abs(physics_values["chassisFloorClearanceCm"] - 13.0) > 0.1:
        failures.append("chassis clearance mismatch")
    if abs(physics_values["wheelRadiusCm"] - 33.400005) > 0.01:
        failures.append("wheel radius mismatch")

    registry_ids = []
    for entry in registry.get_editor_property("vehicle_profiles"):
        loaded = (
            entry.load_synchronous()
            if hasattr(entry, "load_synchronous")
            else entry
        )
        if loaded:
            registry_ids.append(
                str(loaded.get_editor_property("asset_id"))
            )
    if "V07" not in registry_ids:
        failures.append("V07 missing from registry")
    if len(registry_ids) != len(set(registry_ids)):
        failures.append(f"registry contains duplicates: {registry_ids}")

    report = {
        "status": "PASS" if not failures else "FAIL",
        "blueprint": blueprint.get_path_name(),
        "vehicleProfile": vehicle_profile.get_path_name(),
        "physicsProfile": physics_profile.get_path_name(),
        "collisionMesh": proxy.get_path_name(),
        "wheelRadiusMeters": cdo.get_editor_property(
            "wheel_radius_meters"
        ),
        "registryAssetIds": registry_ids,
        "componentResults": component_results,
        "partDefinitions": definition_results,
        "physicsValues": physics_values,
        "simpleCollisionBoxCount": box_count,
        "collisionTriangles": proxy.get_num_triangles(0),
        "failures": failures,
    }
    output_path = os.path.join(
        unreal.Paths.project_dir(),
        REPORT_PATH,
    )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(
        f"V07_INTEGRATION_VERIFY={report['status']} "
        f"failures={failures} report={output_path}"
    )
    if failures:
        raise RuntimeError(f"V07 verification failed: {failures}")
    if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
        unreal.SystemLibrary.quit_editor()


main()
