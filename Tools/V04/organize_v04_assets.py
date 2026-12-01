import json
import os
import re

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V04_Pickup"
MESH_PATH = f"{BASE_PATH}/Meshes"
SOURCE_PATH = f"{BASE_PATH}/SourceMaterials"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
LOD_SOURCE_PATH = f"{BASE_PATH}/LODSources"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "asset_organization_report.json",
)

editor_asset = unreal.EditorAssetLibrary


def ensure_directory(path):
    if not editor_asset.does_directory_exist(path):
        editor_asset.make_directory(path)


def safe_texture_name(name):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", name).strip("_")
    if not cleaned:
        cleaned = "Texture"
    if not cleaned.startswith("T_V04_"):
        cleaned = f"T_V04_{cleaned}"
    return cleaned


def rename_asset(source, destination):
    if source == destination:
        return True
    if editor_asset.does_asset_exist(destination):
        return False
    return bool(editor_asset.rename_asset(source, destination))


ensure_directory(MATERIAL_PATH)
ensure_directory(TEXTURE_PATH)

report = {
    "deletedBlankMaterials": [],
    "movedMaterials": [],
    "movedTextures": [],
    "deletedSourceMeshes": [],
    "failed": [],
}

for asset_path in list(editor_asset.list_assets(MESH_PATH, recursive=False)):
    asset = editor_asset.load_asset(asset_path)
    if isinstance(asset, unreal.MaterialInterface):
        if editor_asset.delete_asset(asset_path):
            report["deletedBlankMaterials"].append(asset_path)
        else:
            report["failed"].append(f"delete {asset_path}")

if editor_asset.does_directory_exist(LOD_SOURCE_PATH):
    if not editor_asset.delete_directory(LOD_SOURCE_PATH):
        report["failed"].append(f"delete {LOD_SOURCE_PATH}")

material_assets = []
texture_assets = []
source_meshes = []
for asset_path in list(editor_asset.list_assets(SOURCE_PATH, recursive=True)):
    asset = editor_asset.load_asset(asset_path)
    if isinstance(asset, unreal.MaterialInterface):
        material_assets.append(asset)
    elif isinstance(asset, unreal.Texture2D):
        texture_assets.append(asset)
    elif isinstance(asset, unreal.StaticMesh):
        source_meshes.append(asset_path)

for material in material_assets:
    old_path = material.get_path_name().split(".")[0]
    new_path = f"{MATERIAL_PATH}/{material.get_name()}"
    if rename_asset(old_path, new_path):
        report["movedMaterials"].append(new_path)
    else:
        report["failed"].append(f"move {old_path} -> {new_path}")

used_texture_names = set()
for texture in texture_assets:
    base_name = safe_texture_name(texture.get_name())
    final_name = base_name
    suffix = 2
    while final_name.lower() in used_texture_names:
        final_name = f"{base_name}_{suffix:02d}"
        suffix += 1
    used_texture_names.add(final_name.lower())
    old_path = texture.get_path_name().split(".")[0]
    new_path = f"{TEXTURE_PATH}/{final_name}"
    if rename_asset(old_path, new_path):
        report["movedTextures"].append(new_path)
    else:
        report["failed"].append(f"move {old_path} -> {new_path}")

for mesh_path in source_meshes:
    if editor_asset.delete_asset(mesh_path):
        report["deletedSourceMeshes"].append(mesh_path)
    else:
        report["failed"].append(f"delete {mesh_path}")

if editor_asset.does_directory_exist(SOURCE_PATH):
    editor_asset.delete_directory(SOURCE_PATH)

report.update(
    {
        "finalMaterials": len(editor_asset.list_assets(MATERIAL_PATH, recursive=True)),
        "finalTextures": len(editor_asset.list_assets(TEXTURE_PATH, recursive=True)),
        "finalMeshes": [
            path
            for path in editor_asset.list_assets(MESH_PATH, recursive=False)
            if isinstance(editor_asset.load_asset(path), unreal.StaticMesh)
        ],
    }
)
report["status"] = "PASS" if not report["failed"] else "PARTIAL"
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V04_ASSET_ORGANIZATION_OK=" + REPORT_PATH)
