import bpy
import json
import math
import os
from mathutils import Matrix


BLEND_FILE = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\03_场景资产\S03_车辆展厅\02_场景工程\S03_Showroom.blend"
)
OUTPUT_DIR = (
    r"C:\Users\lhjnc\Documents\Codex\2026-12-05\b-s03-floor"
    r"\work\VehicleSim_s03_floor\Docs\S03"
)
OUTPUT_FBX = os.path.join(OUTPUT_DIR, "SM_S03_Collision_NoFloor.fbx")
REPORT_PATH = os.path.join(
    OUTPUT_DIR, "S03_CollisionNoFloor_Export.json"
)
FLOOR_OBJECT = "S03_COL_Floor"


def triangle_count(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def join_collision_without_floor():
    collection = bpy.data.collections.get("S03_COLLISION")
    if collection is None:
        raise RuntimeError("Missing S03_COLLISION collection")
    source_meshes = [
        obj
        for obj in collection.objects
        if obj.type == "MESH" and obj.name != FLOOR_OBJECT
    ]
    if not source_meshes:
        raise RuntimeError("No retained collision meshes found")

    copies = []
    for source in source_meshes:
        copy = source.copy()
        copy.data = source.data.copy()
        copy.parent = None
        copy.matrix_world = source.matrix_world.copy()
        copy.hide_render = False
        copy.hide_set(False)
        bpy.context.scene.collection.objects.link(copy)
        copies.append(copy)

    bpy.ops.object.select_all(action="DESELECT")
    for copy in copies:
        copy.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = "SM_S03_Collision"
    joined.data.name = "SM_S03_Collision_Mesh"
    bpy.context.scene.cursor.location = (0.0, 0.0, 0.0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
    return joined, [source.name for source in source_meshes]


def transform_for_unreal(obj):
    obj.scale = (100.0, 100.0, 100.0)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(
        location=False, rotation=False, scale=True
    )
    obj.matrix_world = (
        Matrix.Rotation(-math.pi * 0.5, 4, "Z") @ obj.matrix_world
    )
    bpy.ops.object.transform_apply(
        location=False, rotation=True, scale=False
    )
    obj.location = (0.0, 0.0, 0.0)


def export_fbx(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=OUTPUT_FBX,
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Z",
        axis_up="Y",
        bake_anim=False,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        use_tspace=True,
        add_leaf_bones=False,
        path_mode="AUTO",
    )


os.makedirs(OUTPUT_DIR, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BLEND_FILE)
collision, retained_sources = join_collision_without_floor()
triangles = triangle_count(collision)
transform_for_unreal(collision)
export_fbx(collision)

report = {
    "status": "PASS",
    "sourceBlend": BLEND_FILE,
    "outputFbx": OUTPUT_FBX,
    "removedObject": FLOOR_OBJECT,
    "retainedObjects": retained_sources,
    "retainedObjectCount": len(retained_sources),
    "triangleCount": triangles,
    "axisConversion": (
        "bake 100x UE unit scale, rotate -90 degrees around Blender Z"
    ),
}
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

print("S03_COLLISION_NO_FLOOR_EXPORT_OK=" + REPORT_PATH)
