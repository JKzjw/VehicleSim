"""Export standardized V06 MPV parts, LODs, and collision proxy."""

import json
import math
import os

import bpy
from mathutils import Matrix


TASK_ROOT = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
V06_ROOT = os.path.join(TASK_ROOT, r"02_车辆资产\V06_MPV")
BLEND = os.path.join(V06_ROOT, r"02_Blender工程\V06_MPV.blend")
EXPORT_DIR = os.path.join(V06_ROOT, r"04_导出\UnrealParts")
REPORT = os.path.join(V06_ROOT, r"06_交接资料\Unreal部件导出.json")
os.makedirs(EXPORT_DIR, exist_ok=True)

PART_NAMES = (
    "V06_Body",
    "V06_Door_FL",
    "V06_Door_FR",
    "V06_Door_RL",
    "V06_Door_RR",
    "V06_Hood",
    "V06_Trunk",
    "V06_Wheel_FL",
    "V06_Wheel_FR",
    "V06_Wheel_RL",
    "V06_Wheel_RR",
    "V06_SteeringWheel",
)


def descendants(root):
    result = {root}
    frontier = [root]
    while frontier:
        current = frontier.pop()
        for child in current.children:
            if child not in result:
                result.add(child)
                frontier.append(child)
    return result


def mesh_descendants(root):
    return [obj for obj in descendants(root) if obj.type == "MESH"]


def triangle_count(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def join_part(control, output_name):
    source_meshes = mesh_descendants(control)
    if not source_meshes:
        raise RuntimeError(f"No mesh under {control.name}")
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
    joined = bpy.context.object
    joined.name = output_name
    joined.data.name = f"{output_name}_Mesh"
    bpy.context.scene.cursor.location = control.matrix_world.translation
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
    joined["source_control"] = control.name
    return joined


def rotate_to_unreal(obj):
    pivot = obj.matrix_world.translation.copy()
    obj.matrix_world = (
        Matrix.Translation(pivot)
        @ Matrix.Rotation(-math.pi * 0.5, 4, "Z")
        @ Matrix.Translation(-pivot)
    ) @ obj.matrix_world
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)


def export_one(obj, filepath):
    obj.location = (0.0, 0.0, 0.0)
    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.scale = (100.0, 100.0, 100.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.export_scene.fbx(
        filepath=filepath,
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


def unreal_pivot_from_blender(pivot, root_y):
    return [
        round((pivot.y - root_y) * 100.0, 3),
        round(pivot.x * 100.0, 3),
        round(pivot.z * 100.0, 3),
    ]


bpy.ops.wm.open_mainfile(filepath=BLEND)
root = bpy.data.objects.get("V06_Root")
if root is None:
    raise RuntimeError("V06_Root missing")
root_y = root.matrix_world.translation.y
report = {
    "assetId": "V06",
    "axisMapping": {
        "blenderForward": "+Y",
        "blenderRight": "+X",
        "unrealForward": "+X",
        "unrealRight": "+Y",
        "unrealUp": "+Z",
    },
    "parts": {},
    "lods": {},
}

for part_name in PART_NAMES:
    print(f"V06_EXPORT_PART={part_name}", flush=True)
    control = bpy.data.objects.get(part_name)
    if control is None:
        raise RuntimeError(f"Missing {part_name}")
    static_name = f"SM_{part_name}"
    joined = join_part(control, static_name)
    pivot = joined.matrix_world.translation.copy()
    actor_location = unreal_pivot_from_blender(pivot, root_y)
    rotate_to_unreal(joined)
    filepath = os.path.join(EXPORT_DIR, f"{static_name}.fbx")
    export_one(joined, filepath)
    report["parts"][part_name] = {
        "objectName": static_name,
        "file": filepath,
        "motionType": control.get("motion_type", "static"),
        "blenderPivot": [round(value, 6) for value in pivot],
        "unrealActorLocationCm": actor_location,
        "vertices": len(joined.data.vertices),
        "triangles": triangle_count(joined),
        "materials": len(joined.data.materials),
    }
    bpy.data.objects.remove(joined, do_unlink=True)

for collection_name, suffix in (
    ("V06_LOD1", "LOD1"),
    ("V06_LOD2", "LOD2"),
):
    collection = bpy.data.collections.get(collection_name)
    if collection is None:
        raise RuntimeError(f"Missing {collection_name}")
    for source in list(collection.objects):
        if source.type != "MESH":
            continue
        copy = source.copy()
        copy.data = source.data.copy()
        copy.name = f"SM_{source.name}"
        copy.data.name = f"{copy.name}_Mesh"
        copy.parent = None
        copy.matrix_world = source.matrix_world.copy()
        copy.hide_render = False
        copy.hide_set(False)
        bpy.context.scene.collection.objects.link(copy)
        rotate_to_unreal(copy)
        filepath = os.path.join(EXPORT_DIR, f"{copy.name}.fbx")
        export_one(copy, filepath)
        report["lods"][copy.name] = {
            "file": filepath,
            "source": source.name,
            "level": suffix,
            "vertices": len(copy.data.vertices),
            "triangles": triangle_count(copy),
        }
        bpy.data.objects.remove(copy, do_unlink=True)

collision_root = bpy.data.objects.get("V06_Collision")
if collision_root is None:
    raise RuntimeError("V06_Collision missing")
collision_mesh = join_part(collision_root, "SM_V06_Collision")
collision_pivot = collision_mesh.matrix_world.translation.copy()
rotate_to_unreal(collision_mesh)
collision_file = os.path.join(EXPORT_DIR, "SM_V06_Collision.fbx")
export_one(collision_mesh, collision_file)
report["collision"] = {
    "objectName": "SM_V06_Collision",
    "file": collision_file,
    "blenderPivot": [round(value, 6) for value in collision_pivot],
    "unrealActorLocationCm": unreal_pivot_from_blender(
        collision_pivot, root_y
    ),
    "vertices": len(collision_mesh.data.vertices),
    "triangles": triangle_count(collision_mesh),
}
report["expectedFbxCount"] = len(PART_NAMES) * 3 + 1

with open(REPORT, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

print("V06_UNREAL_EXPORT_OK=" + REPORT, flush=True)
