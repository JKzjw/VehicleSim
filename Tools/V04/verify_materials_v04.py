import json
import os

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V04_Pickup"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "material_verification.json",
)

editor_asset = unreal.EditorAssetLibrary
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

materials = []
material_without_texture = []
unique_textures = set()
for asset_path in editor_asset.list_assets(MATERIAL_PATH, recursive=True):
    asset = editor_asset.load_asset(asset_path)
    if not isinstance(asset, unreal.MaterialInterface):
        continue
    texture_paths = []
    for parameter in (
        unreal.MaterialEditingLibrary.get_texture_parameter_names(asset)
    ):
        texture = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
            asset, parameter
        )
        if texture:
            texture_paths.append(texture.get_path_name())
    unique_textures.update(texture_paths)
    if not texture_paths:
        material_without_texture.append(asset.get_name())
    materials.append(
        {
            "name": asset.get_name(),
            "path": asset_path,
            "textureCount": len(texture_paths),
            "textures": texture_paths,
        }
    )

mesh_links = {}
missing_links = []
for asset_path in editor_asset.list_assets(f"{BASE_PATH}/Meshes", recursive=False):
    mesh = editor_asset.load_asset(asset_path)
    if not isinstance(mesh, unreal.StaticMesh):
        continue
    links = []
    for index in range(sms.get_number_materials(mesh)):
        material = mesh.get_material(index)
        material_path = material.get_path_name() if material else ""
        links.append(material_path)
        if not material_path or "/V04_Pickup/Materials/" not in material_path:
            missing_links.append(
                {"mesh": mesh.get_name(), "slot": index, "material": material_path}
            )
    mesh_links[mesh.get_name()] = links

report = {
    "materialCount": len(materials),
    "uniqueTextureReferences": len(unique_textures),
    "materialsWithoutTexture": material_without_texture,
    "meshMaterialLinks": mesh_links,
    "missingOrUnremappedLinks": missing_links,
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V04_MATERIAL_VERIFY_OK=" + REPORT_PATH)
