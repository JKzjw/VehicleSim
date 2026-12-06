"""Inspect the V01 Unreal assets and relevant editor Python APIs."""

import json
import os

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V01_Sedan"
MESH_PATH = f"{BASE_PATH}/Meshes"
BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V01"
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V01"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V01",
    "api_inspection.json",
)

PART_NAMES = (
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
    "Collision",
)


def object_path(value):
    if value is None:
        return None
    try:
        return value.get_path_name()
    except Exception:
        return str(value)


def method_names(class_object):
    return sorted(
        name for name in dir(class_object)
        if any(token in name.lower() for token in ("lod", "material", "collision"))
        and not name.startswith("_")
    )


def main():
    editor_asset = unreal.EditorAssetLibrary
    static_mesh_subsystem = unreal.get_editor_subsystem(
        unreal.StaticMeshEditorSubsystem
    )
    report = {
        "engineVersion": unreal.SystemLibrary.get_engine_version(),
        "staticMeshSubsystemMethods": method_names(
            static_mesh_subsystem
        ),
        "staticMeshClassMethods": method_names(unreal.StaticMesh),
        "materialInstanceMethods": method_names(
            unreal.MaterialEditingLibrary
        ),
        "meshes": {},
    }

    for part_name in PART_NAMES:
        mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_V01_{part_name}")
        if not isinstance(mesh, unreal.StaticMesh):
            report["meshes"][part_name] = {"missing": True}
            continue
        bounds = mesh.get_bounding_box()
        report["meshes"][part_name] = {
            "path": mesh.get_path_name(),
            "boundsMin": [bounds.min.x, bounds.min.y, bounds.min.z],
            "boundsMax": [bounds.max.x, bounds.max.y, bounds.max.z],
            "lodCount": static_mesh_subsystem.get_lod_count(mesh),
            "materialCount": static_mesh_subsystem.get_number_materials(mesh),
            "simpleCollisionCount": (
                static_mesh_subsystem.get_simple_collision_count(mesh)
            ),
        }

    blueprint = editor_asset.load_asset(BP_PATH)
    if isinstance(blueprint, unreal.Blueprint):
        generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
        cdo = unreal.get_default_object(generated_class)
        report["blueprint"] = {
            "generatedClass": generated_class.get_name(),
            "vehicleProfile": object_path(
                cdo.get_editor_property("vehicle_profile")
            ),
            "componentNames": [
                component.get_name()
                for component in cdo.get_components_by_class(
                    unreal.SceneComponent
                )
            ],
        }

    profile = editor_asset.load_asset(PROFILE_PATH)
    if isinstance(profile, unreal.VehicleProfileDataAsset):
        report["vehicleProfile"] = {
            "assetId": str(profile.get_editor_property("asset_id")),
            "displayName": str(profile.get_editor_property("display_name")),
            "status": str(profile.get_editor_property("status")),
            "physicsProfile": object_path(
                profile.get_editor_property("physics_profile")
            ),
            "partCount": len(profile.get_editor_property("parts")),
        }

    physics = editor_asset.load_asset(PHYSICS_PATH)
    if isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
        report["physicsProfile"] = {
            "massKg": physics.get_editor_property("mass_kg"),
            "collisionMesh": object_path(
                physics.get_editor_property("chassis_collision_mesh")
            ),
        }

    registry = editor_asset.load_asset(REGISTRY_PATH)
    if isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
        report["registry"] = {
            "vehicles": [
                object_path(entry)
                for entry in registry.get_editor_property(
                    "vehicle_profiles"
                )
            ],
            "scenes": [
                object_path(entry)
                for entry in registry.get_editor_property(
                    "scene_profiles"
                )
            ],
        }

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(f"V01_API_INSPECTION_OK={REPORT_PATH}")
    unreal.SystemLibrary.quit_editor()


main()
