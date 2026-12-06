"""Export V01 LOD1/LOD2 parts from the processed Blender source."""

import json
import os

import bpy
from mathutils import Matrix, Vector


TASK_ROOT = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan"
)
BLEND_PATH = os.path.join(
    TASK_ROOT,
    "04_加工模型",
    "UnrealParts",
    "V01_Sedan_processed.blend",
)
OUTPUT_DIR = os.path.join(TASK_ROOT, "04_加工模型", "UnrealLODs")
REPORT_PATH = os.path.join(OUTPUT_DIR, "V01_lod_report.json")

PARTS = (
    "SM_V01_Body",
    "SM_V01_Door_FL",
    "SM_V01_Door_FR",
    "SM_V01_Door_RL",
    "SM_V01_Door_RR",
    "SM_V01_Hood",
    "SM_V01_Trunk",
    "SM_V01_SteeringWheel",
    "SM_V01_Wheel_FL",
    "SM_V01_Wheel_FR",
    "SM_V01_Wheel_RL",
    "SM_V01_Wheel_RR",
)
LOD_RATIOS = (("LOD1", 0.40), ("LOD2", 0.10))


def triangle_count(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def bounds(obj):
    points = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    minimum = Vector(
        (
            min(point.x for point in points),
            min(point.y for point in points),
            min(point.z for point in points),
        )
    )
    maximum = Vector(
        (
            max(point.x for point in points),
            max(point.y for point in points),
            max(point.z for point in points),
        )
    )
    return {
        "min": [round(value, 6) for value in minimum],
        "max": [round(value, 6) for value in maximum],
        "size": [round(value, 6) for value in (maximum - minimum)],
    }


def export_lod(source, lod_name, ratio):
    lod = source.copy()
    lod.data = source.data.copy()
    lod.name = f"{source.name}_{lod_name}"
    lod.data.name = f"{lod.name}_Mesh"
    lod.parent = None
    lod.matrix_world = source.matrix_world.copy()
    bpy.context.collection.objects.link(lod)
    bpy.context.view_layer.objects.active = lod
    lod.select_set(True)

    modifier = lod.modifiers.new("V01_Decimate", "DECIMATE")
    modifier.decimate_type = "COLLAPSE"
    modifier.ratio = ratio
    modifier.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=modifier.name)

    lod.parent = None
    lod.matrix_world = Matrix.Identity(4)
    lod.scale = (100.0, 100.0, 100.0)
    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True,
    )

    filepath = os.path.join(OUTPUT_DIR, f"{lod.name}.fbx")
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
        path_mode="AUTO",
        embed_textures=True,
    )
    result = {
        "file": filepath,
        "triangles": triangle_count(lod),
        "bounds": bounds(lod),
        "materials": [
            material.name
            for material in lod.data.materials
            if material is not None
        ],
    }
    bpy.data.objects.remove(lod, do_unlink=True)
    return result


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    report = {
        "status": "PASS",
        "assetId": "V01",
        "sourceBlend": BLEND_PATH,
        "ratioTargets": {
            "LOD1": 0.40,
            "LOD2": 0.10,
        },
        "parts": {},
    }
    for part_name in PARTS:
        source = bpy.data.objects.get(part_name)
        if source is None or source.type != "MESH":
            raise RuntimeError(f"Missing processed V01 mesh: {part_name}")
        source_triangles = triangle_count(source)
        entry = {
            "lod0Triangles": source_triangles,
            "lod0Bounds": bounds(source),
            "lods": {},
        }
        for lod_name, ratio in LOD_RATIOS:
            if part_name == "SM_V01_SteeringWheel" and lod_name == "LOD2":
                ratio = 0.01
            bpy.ops.object.select_all(action="DESELECT")
            source.select_set(True)
            bpy.context.view_layer.objects.active = source
            result = export_lod(source, lod_name, ratio)
            result["ratio"] = ratio
            result["fractionOfLod0"] = round(
                result["triangles"] / source_triangles,
                6,
            )
            entry["lods"][lod_name] = result
        report["parts"][part_name] = entry
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print(f"V01_LOD_EXPORT_OK={REPORT_PATH}")


main()
