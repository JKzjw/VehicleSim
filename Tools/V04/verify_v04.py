import json
import os

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V04_Pickup"
MESH_PATH = f"{BASE_PATH}/Meshes"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "unreal_verification.json",
)
PART_NAMES = (
    "V04_Body",
    "V04_Door_FL",
    "V04_Door_FR",
    "V04_Door_RL",
    "V04_Door_RR",
    "V04_Hood",
    "V04_Trunk",
    "V04_Wheel_FL",
    "V04_Wheel_FR",
    "V04_Wheel_RL",
    "V04_Wheel_RR",
    "V04_SteeringWheel",
)

editor_asset = unreal.EditorAssetLibrary
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)


def vector_dict(vector):
    return {
        "x": round(float(vector.x), 6),
        "y": round(float(vector.y), 6),
        "z": round(float(vector.z), 6),
    }


report = {"assets": {}, "materialAssets": [], "textureAssets": []}

for part_name in PART_NAMES:
    asset_path = f"{MESH_PATH}/SM_{part_name}"
    mesh = editor_asset.load_asset(asset_path)
    if not isinstance(mesh, unreal.StaticMesh):
        report["assets"][part_name] = {"error": "asset not found"}
        continue
    bounds = mesh.get_bounding_box()
    report["assets"][part_name] = {
        "assetPath": asset_path,
        "lodCount": sms.get_lod_count(mesh),
        "vertexCountLod0": sms.get_number_verts(mesh, 0),
        "materialSlots": sms.get_number_materials(mesh),
        "boundsMin": vector_dict(bounds.min),
        "boundsMax": vector_dict(bounds.max),
    }

for asset_path in editor_asset.list_assets(BASE_PATH, recursive=True):
    asset = editor_asset.load_asset(asset_path)
    if isinstance(asset, unreal.MaterialInterface):
        report["materialAssets"].append(
            {
                "path": asset_path,
                "class": asset.get_class().get_name(),
            }
        )
    elif isinstance(asset, unreal.Texture2D):
        report["textureAssets"].append(asset_path)

report["counts"] = {
    "meshes": len(report["assets"]),
    "materials": len(report["materialAssets"]),
    "textures": len(report["textureAssets"]),
}

os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V04_UNREAL_VERIFY_OK=" + REPORT_PATH)
