import json
from pathlib import Path

import unreal


PROJECT_DIR = Path(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
)
MANIFEST_PATH = PROJECT_DIR / "Docs" / "V05" / "manifest.json"
OUTPUT_PATH = PROJECT_DIR / "Saved" / "V05" / "runtime_assembly_fix.json"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"

asset_library = unreal.EditorAssetLibrary
subobject_subsystem = unreal.get_engine_subsystem(
    unreal.SubobjectDataSubsystem
)
subobject_library = unreal.SubobjectDataBlueprintFunctionLibrary

manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
part_locations = {
    part["partId"]: part.get("unrealActorLocationCm", [0.0, 0.0, 0.0])
    for part in manifest["parts"]
}
rear_axle_x = part_locations["Wheel_FL"][0] - 306.6
part_locations["Wheel_RL"] = [
    rear_axle_x,
    part_locations["Wheel_RL"][1],
    part_locations["Wheel_RL"][2],
]
part_locations["Wheel_RR"] = [
    rear_axle_x,
    part_locations["Wheel_RR"][1],
    part_locations["Wheel_RR"][2],
]
pivot_names = {
    "Body": "Body",
    "Door_FL": "Hinge_Door_FL",
    "Door_FR": "Hinge_Door_FR",
    "Door_RL": "Hinge_Door_RL",
    "Door_RR": "Hinge_Door_RR",
    "Hood": "Hinge_Hood",
    "Trunk": "Hinge_Trunk",
    "SteeringWheel": "SteeringWheelPivot",
    "Wheel_FL": "WheelFL_Steer",
    "Wheel_FR": "WheelFR_Steer",
    "Wheel_RL": "WheelRL_Spin",
    "Wheel_RR": "WheelRR_Spin",
}
door_mesh_scales = {
    "Door_FL": [1.0, -1.0, 1.0],
    "Door_FR": [1.0, -1.0, 1.0],
    "Door_RL": [1.0, -1.0, 1.0],
    "Door_RR": [1.0, -1.0, 1.0],
}
rear_wheel_mesh_replacements = {
    "Wheel_RL": "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/Meshes/SM_V05_Wheel_FL.SM_V05_Wheel_FL",
    "Wheel_RR": "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/Meshes/SM_V05_Wheel_FR.SM_V05_Wheel_FR",
}

blueprint = asset_library.load_asset(BLUEPRINT_PATH)
if not isinstance(blueprint, unreal.Blueprint):
    raise RuntimeError(f"Unable to load {BLUEPRINT_PATH}")

blueprint.modify()
handles = subobject_subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
objects_by_name = {}
for handle in handles:
    data = subobject_subsystem.k2_find_subobject_data_from_handle(handle)
    if data is None:
        continue
    name = str(subobject_library.get_variable_name(data))
    component = subobject_library.get_object_for_blueprint(data, blueprint)
    objects_by_name[name] = component

results = {}
for part_name, expected in part_locations.items():
    pivot_name = pivot_names[part_name]
    pivot = objects_by_name.get(pivot_name)
    mesh = objects_by_name.get(part_name)
    if not isinstance(pivot, unreal.SceneComponent):
        raise RuntimeError(f"Missing pivot component {pivot_name}")
    if not isinstance(mesh, unreal.StaticMeshComponent):
        raise RuntimeError(f"{part_name} is not a StaticMeshComponent")

    pivot_before = pivot.get_editor_property("relative_location")
    mesh_before = mesh.get_editor_property("relative_location")
    target_location = unreal.Vector(*part_locations[part_name])
    pivot.modify()
    pivot.set_editor_property("relative_location", target_location)
    pivot.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
    pivot.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))

    mesh.modify()
    mesh.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 0.0))
    mesh.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
    mesh.set_editor_property(
        "relative_scale3d",
        unreal.Vector(*door_mesh_scales.get(part_name, [1.0, 1.0, 1.0])),
    )
    replacement_path = rear_wheel_mesh_replacements.get(part_name)
    if replacement_path:
        replacement_mesh = asset_library.load_asset(replacement_path)
        if not isinstance(replacement_mesh, unreal.StaticMesh):
            raise RuntimeError(f"Unable to load replacement mesh {replacement_path}")
        mesh.set_static_mesh(replacement_mesh)

    pivot_after = pivot.get_editor_property("relative_location")
    mesh_after = mesh.get_editor_property("relative_location")
    results[part_name] = {
        "pivot": pivot_name,
        "pivotBefore": [pivot_before.x, pivot_before.y, pivot_before.z],
        "pivotAfter": [pivot_after.x, pivot_after.y, pivot_after.z],
        "meshBefore": [mesh_before.x, mesh_before.y, mesh_before.z],
        "meshAfter": [mesh_after.x, mesh_after.y, mesh_after.z],
        "replacementMesh": replacement_path,
        "expectedPivot": expected,
    }

physics_profile = asset_library.load_asset(
    "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V05"
)
if not isinstance(physics_profile, unreal.VehiclePhysicsProfileDataAsset):
    raise RuntimeError("Unable to load DA_VehiclePhysics_V05")
physics_profile.modify()
physics_profile.set_editor_property(
    "rear_left_wheel_offset",
    unreal.Vector(*part_locations["Wheel_RL"]),
)
physics_profile.set_editor_property(
    "rear_right_wheel_offset",
    unreal.Vector(*part_locations["Wheel_RR"]),
)
asset_library.save_loaded_asset(physics_profile, False)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
asset_library.save_loaded_asset(blueprint, False)

missing = sorted(set(part_locations) - set(results))
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH.write_text(
    json.dumps(
        {
            "status": "PASS" if not missing and len(results) == 12 else "FAIL",
            "blueprint": BLUEPRINT_PATH,
            "missingParts": missing,
            "parts": results,
            "wheelbaseCm": (
                part_locations["Wheel_FL"][0] - part_locations["Wheel_RL"][0]
            ),
            "physicsProfile": physics_profile.get_path_name(),
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
unreal.log(f"V05_RUNTIME_ASSEMBLY_FIX={OUTPUT_PATH}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
