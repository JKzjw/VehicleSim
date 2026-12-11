import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix


PROJECT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
V05_DIR = PROJECT / "02_车辆资产" / "V05_跑车"
BLEND = V05_DIR / "02_Blender工程" / "V05_SportsCar_2026-12-11.blend"
EXPORT_DIR = V05_DIR / "04_导出" / "UnrealParts"
REPORT = V05_DIR / "06_交接资料" / "V05_Unreal部件导出.json"

PART_NAMES = (
    "V05_Body",
    "V05_Door_FL",
    "V05_Door_FR",
    "V05_Door_RL",
    "V05_Door_RR",
    "V05_Hood",
    "V05_Trunk",
    "V05_SteeringWheel",
    "V05_Wheel_FL",
    "V05_Wheel_FR",
    "V05_Wheel_RL",
    "V05_Wheel_RR",
)

EXPORT_DIR.mkdir(parents=True, exist_ok=True)
for old_file in EXPORT_DIR.glob("*.fbx"):
    old_file.unlink()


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
    return [
        obj
        for obj in descendants(root)
        if obj.type == "MESH"
    ]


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
        copy.hide_viewport = False
        bpy.context.scene.collection.objects.link(copy)
        copies.append(copy)
    bpy.ops.object.select_all(action="DESELECT")
    for copy in copies:
        copy.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    if len(copies) > 1:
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
        @ Matrix.Rotation(math.pi * 0.5, 4, "Z")
        @ Matrix.Translation(-pivot)
    ) @ obj.matrix_world
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(
        location=False,
        rotation=True,
        scale=False,
    )


def export_one(obj, filepath):
    obj.location = (0.0, 0.0, 0.0)
    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_set(False)
    obj.hide_viewport = False
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.scale = (100.0, 100.0, 100.0)
    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True,
    )
    triangulate = obj.modifiers.new(
        name="ExportTriangulate",
        type="TRIANGULATE",
    )
    bpy.ops.object.modifier_apply(modifier=triangulate.name)
    bpy.ops.export_scene.fbx(
        filepath=str(filepath),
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
    obj.data.calc_loop_triangles()
    return len(obj.data.vertices), len(obj.data.loop_triangles)


def unreal_actor_location(pivot):
    # Source front is -Y. Rotate +90 degrees around Z so front becomes +X.
    return [
        round(-pivot.y * 100.0, 3),
        round(pivot.x * 100.0, 3),
        round(pivot.z * 100.0, 3),
    ]


bpy.ops.wm.open_mainfile(filepath=str(BLEND))
root = bpy.data.objects.get("V05_Root")
if root is None:
    raise RuntimeError("V05_Root missing")

report = {"parts": {}, "lods": {}}
for part_name in PART_NAMES:
    control = bpy.data.objects.get(part_name)
    if control is None:
        raise RuntimeError(f"Missing {part_name}")
    static_name = f"SM_{part_name}"
    joined = join_part(control, static_name)
    pivot = joined.matrix_world.translation.copy()
    actor_location = unreal_actor_location(pivot)
    rotate_to_unreal(joined)
    filepath = EXPORT_DIR / f"{static_name}.fbx"
    vertices, triangles = export_one(joined, filepath)
    report["parts"][part_name] = {
        "objectName": static_name,
        "file": str(filepath),
        "blenderPivot": [round(value, 6) for value in pivot],
        "unrealActorLocationCm": actor_location,
        "vertices": vertices,
        "triangles": triangles,
        "materials": len(joined.data.materials),
    }
    bpy.data.objects.remove(joined, do_unlink=True)

for collection_name, suffix in (
    ("V05_LOD1", "LOD1"),
    ("V05_LOD2", "LOD2"),
):
    collection = bpy.data.collections.get(collection_name)
    if collection is None:
        raise RuntimeError(f"Missing {collection_name}")
    for source in list(collection.objects):
        if source.type != "MESH":
            continue
        normalized_name = source.name
        while normalized_name.endswith((".001", ".002", ".003")):
            normalized_name = normalized_name.rsplit(".", 1)[0]
        copy = source.copy()
        copy.data = source.data.copy()
        copy.name = f"EXPORT_{normalized_name}"
        copy.data.name = f"{copy.name}_Data"
        copy.parent = None
        copy.matrix_world = source.matrix_world.copy()
        copy.hide_render = False
        copy.hide_viewport = False
        bpy.context.scene.collection.objects.link(copy)
        rotate_to_unreal(copy)
        filepath = EXPORT_DIR / f"{normalized_name}.fbx"
        vertices, triangles = export_one(copy, filepath)
        report["lods"][copy.name] = {
            "file": str(filepath),
            "source": source.name,
            "level": suffix,
            "vertices": vertices,
            "triangles": triangles,
        }
        bpy.data.objects.remove(copy, do_unlink=True)

collision_root = bpy.data.objects.get("V05_Collision")
if collision_root is None:
    raise RuntimeError("V05_Collision missing")
collision_mesh = join_part(collision_root, "SM_V05_Collision")
collision_pivot = collision_mesh.matrix_world.translation.copy()
rotate_to_unreal(collision_mesh)
collision_file = EXPORT_DIR / "SM_V05_Collision.fbx"
vertices, triangles = export_one(collision_mesh, collision_file)
report["collision"] = {
    "objectName": "SM_V05_Collision",
    "file": str(collision_file),
    "blenderPivot": [
        round(value, 6) for value in collision_pivot
    ],
    "unrealActorLocationCm": unreal_actor_location(
        collision_pivot
    ),
    "vertices": vertices,
    "triangles": triangles,
}

expected_files = len(PART_NAMES) * 3 + 1
actual_files = len(list(EXPORT_DIR.glob("*.fbx")))
report["status"] = (
    "PASS"
    if (
        len(report["parts"]) == len(PART_NAMES)
        and len(report["lods"]) == len(PART_NAMES) * 2
        and actual_files == expected_files
    )
    else "FAIL"
)
report["fbxFileCount"] = actual_files
report["expectedFbxFileCount"] = expected_files
REPORT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print(f"V05_EXPORT_STATUS={report['status']}")
print(f"V05_FBX_COUNT={actual_files}")
print(f"V05_EXPORT_REPORT={REPORT}")
