import json
import os

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V05_SportsCar"
MESH_PATH = f"{BASE_PATH}/Meshes"
COLLISION_PATH = (
    f"{BASE_PATH}/Collision/SM_V05_Collision.SM_V05_Collision"
)
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V05",
    "unreal_verification.json",
)

PART_NAMES = (
    "V05_Body",
    "V05_Door_FL",
    "V05_Door_FR",
    "V05_Trunk",
    "V05_SteeringWheel",
    "V05_Wheel_FL",
    "V05_Wheel_FR",
    "V05_Wheel_RL",
    "V05_Wheel_RR",
)

editor_asset = unreal.EditorAssetLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
report = {
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "parts": {},
    "collision": None,
    "materialAssets": list(
        editor_asset.list_assets(f"{BASE_PATH}/Materials", recursive=True)
    ),
    "textureAssets": list(
        editor_asset.list_assets(f"{BASE_PATH}/Textures", recursive=True)
    ),
}

for part_name in PART_NAMES:
    mesh_path = f"{MESH_PATH}/SM_{part_name}.SM_{part_name}"
    mesh = editor_asset.load_asset(mesh_path)
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError(f"Missing StaticMesh {mesh_path}")
    lod_count = static_mesh_subsystem.get_lod_count(mesh)
    materials = []
    for index in range(static_mesh_subsystem.get_number_materials(mesh)):
        material = mesh.get_material(index)
        materials.append(
            {
                "slot": index,
                "name": material.get_name() if material else None,
                "path": material.get_path_name() if material else None,
            }
        )
    bounds = mesh.get_bounding_box()
    dimensions = bounds.max - bounds.min
    report["parts"][part_name] = {
        "assetPath": mesh.get_path_name(),
        "lodCount": lod_count,
        "lodTriangles": [
            mesh.get_num_triangles(index) for index in range(lod_count)
        ],
        "lodVertices": [
            mesh.get_num_vertices(index) for index in range(lod_count)
        ],
        "materials": materials,
        "boundsMinCm": [bounds.min.x, bounds.min.y, bounds.min.z],
        "boundsMaxCm": [bounds.max.x, bounds.max.y, bounds.max.z],
        "dimensionsCm": [dimensions.x, dimensions.y, dimensions.z],
    }

collision = editor_asset.load_asset(COLLISION_PATH)
if not isinstance(collision, unreal.StaticMesh):
    raise RuntimeError(f"Missing collision mesh {COLLISION_PATH}")
report["collision"] = {
    "assetPath": collision.get_path_name(),
    "triangles": collision.get_num_triangles(0),
    "vertices": collision.get_num_vertices(0),
    "materials": [
        {
            "slot": index,
            "name": (
                collision.get_material(index).get_name()
                if collision.get_material(index)
                else None
            ),
            "path": (
                collision.get_material(index).get_path_name()
                if collision.get_material(index)
                else None
            ),
        }
        for index in range(
            static_mesh_subsystem.get_number_materials(collision)
        )
    ],
}
report["checks"] = {
    "allNinePartMeshes": len(report["parts"]) == len(PART_NAMES),
    "allPartsHaveThreeLods": all(
        item["lodCount"] == 3 for item in report["parts"].values()
    ),
    "collisionPresent": True,
    "collisionMaterialAssigned": all(
        slot["path"] for slot in report["collision"]["materials"]
    ),
    "allMaterialSlotsAssigned": all(
        all(slot["path"] for slot in item["materials"])
        for item in report["parts"].values()
    ),
    "steeringWheelPresent": editor_asset.does_asset_exist(
        f"{MESH_PATH}/SM_V05_SteeringWheel"
    ),
    "vehicleLength468Cm": abs(
        report["parts"]["V05_Body"]["dimensionsCm"][0] - 468.3227
    )
    < 1.0,
}
report["status"] = (
    "PASS"
    if all(
        (
            report["checks"]["allNinePartMeshes"],
            report["checks"]["allPartsHaveThreeLods"],
            report["checks"]["collisionPresent"],
            report["checks"]["collisionMaterialAssigned"],
            report["checks"]["steeringWheelPresent"],
            report["checks"]["vehicleLength468Cm"],
        )
    )
    else "PARTIAL"
)
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V05_UNREAL_VERIFY_OK=" + REPORT_PATH)

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
