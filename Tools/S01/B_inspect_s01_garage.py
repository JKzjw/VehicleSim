import json
import pathlib

import bpy


PROJECT = pathlib.Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
SOURCE = (
    PROJECT
    / "99_工具"
    / "VehicleSim_A_Source_20261210"
    / "SourceAssets"
    / "S01_Garage"
    / "02_SourceProject"
    / "untitled.blend"
)
REPORT = (
    PROJECT
    / "04_跨组资产验收"
    / "S01_Garage_SourceHierarchy_2026-12-10.json"
)

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))

collections = []
for collection in bpy.data.collections:
    collections.append(
        {
            "name": collection.name,
            "objects": len(collection.objects),
            "allObjects": len(collection.all_objects),
            "hideViewport": collection.hide_viewport,
            "hideRender": collection.hide_render,
        }
    )

objects = []
for obj in bpy.context.scene.objects:
    collections_for_object = [
        collection.name for collection in obj.users_collection
    ]
    materials = []
    if obj.type == "MESH":
        materials = [
            material.name
            for material in obj.data.materials
            if material is not None
        ]
    objects.append(
        {
            "name": obj.name,
            "type": obj.type,
            "parent": obj.parent.name if obj.parent else None,
            "collections": collections_for_object,
            "hideViewport": obj.hide_viewport,
            "hideRender": obj.hide_render,
            "hideGet": obj.hide_get(),
            "location": [round(value, 6) for value in obj.location],
            "dimensions": [round(value, 6) for value in obj.dimensions],
            "materials": materials,
        }
    )

materials = []
for material in bpy.data.materials:
    images = []
    if material.use_nodes and material.node_tree:
        for node in material.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image:
                images.append(node.image.name)
    materials.append(
        {
            "name": material.name,
            "images": sorted(set(images)),
        }
    )

report = {
    "source": str(SOURCE),
    "scene": bpy.context.scene.name,
    "sceneObjects": len(bpy.context.scene.objects),
    "collections": collections,
    "objects": sorted(objects, key=lambda row: row["name"]),
    "materials": sorted(materials, key=lambda row: row["name"]),
    "images": sorted(
        {
            image.name
            for image in bpy.data.images
            if image.source == "FILE"
        }
    ),
}
REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print(f"S01_HIERARCHY={REPORT}")
