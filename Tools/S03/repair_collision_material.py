import json
import os

import unreal


PACKAGE_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/Collision"
ASSET_NAME = "MI_S03_CollisionPreview"
ASSET_PATH = f"{PACKAGE_PATH}/{ASSET_NAME}"
PARENT_PATH = "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
COLLISION_MESH_PATH = (
    "/Game/VehicleSim/Art/Scenes/S03_Showroom/Collision/"
    "SM_S03_Collision.SM_S03_Collision"
)
PROJECT_DIR = unreal.Paths.project_dir()
REPORT_PATH = os.path.join(
    PROJECT_DIR, "Saved", "S03", "CollisionMaterialRepair.json"
)


def save_asset(asset):
    if not unreal.EditorAssetLibrary.save_loaded_asset(asset, False):
        raise RuntimeError(f"Failed to save {asset.get_path_name()}")


def ensure_material():
    if unreal.EditorAssetLibrary.does_asset_exist(ASSET_PATH):
        material = unreal.EditorAssetLibrary.load_asset(ASSET_PATH)
        created = False
    else:
        factory = unreal.MaterialInstanceConstantFactoryNew()
        asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
        material = asset_tools.create_asset(
            ASSET_NAME,
            PACKAGE_PATH,
            unreal.MaterialInstanceConstant,
            factory,
        )
        if not material:
            raise RuntimeError(f"Failed to create {ASSET_PATH}")
        created = True

    parent = unreal.EditorAssetLibrary.load_asset(PARENT_PATH)
    if not parent:
        raise RuntimeError(f"Missing parent material {PARENT_PATH}")
    unreal.MaterialEditingLibrary.set_material_instance_parent(material, parent)
    save_asset(material)
    return material, created


def main():
    material, created = ensure_material()
    mesh = unreal.EditorAssetLibrary.load_asset(COLLISION_MESH_PATH)
    if not mesh:
        raise RuntimeError(f"Missing collision mesh {COLLISION_MESH_PATH}")

    slots = []
    for index, slot in enumerate(mesh.get_editor_property("static_materials")):
        material_interface = slot.get_editor_property("material_interface")
        slots.append(
            {
                "index": index,
                "slotName": str(slot.get_editor_property("material_slot_name")),
                "material": (
                    material_interface.get_path_name()
                    if material_interface
                    else None
                ),
            }
        )
    save_asset(mesh)

    report = {
        "status": "PASS",
        "createdMaterial": created,
        "materialPath": material.get_path_name(),
        "parentPath": material.get_editor_property("parent").get_path_name(),
        "collisionMeshPath": mesh.get_path_name(),
        "materialSlots": slots,
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(f"S03_COLLISION_MATERIAL_REPAIR_OK={REPORT_PATH}")


main()
