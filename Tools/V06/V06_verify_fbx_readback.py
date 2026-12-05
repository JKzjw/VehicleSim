"""Re-import every V06 FBX and compare triangle counts and bounds."""

import json
import os

import bpy
from mathutils import Vector


V06_DIR = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V06_MPV"
)
EXPORT_DIR = os.path.join(V06_DIR, r"04_导出\UnrealParts")
EXPORT_INDEX = os.path.join(V06_DIR, r"06_交接资料\Unreal部件导出.json")
REPORT_PATH = os.path.join(V06_DIR, r"06_交接资料\导出回读验收.json")


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.images,
        bpy.data.cameras,
        bpy.data.lights,
    ):
        for datablock in list(datablocks):
            if datablock.users == 0:
                datablocks.remove(datablock)


def world_bounds(objects):
    minimum = Vector((float("inf"),) * 3)
    maximum = Vector((float("-inf"),) * 3)
    for obj in objects:
        for corner in obj.bound_box:
            point = obj.matrix_world @ Vector(corner)
            for axis in range(3):
                minimum[axis] = min(minimum[axis], point[axis])
                maximum[axis] = max(maximum[axis], point[axis])
    return minimum, maximum


with open(EXPORT_INDEX, "r", encoding="utf-8") as handle:
    expected_index = json.load(handle)

expected_triangles = {}
for part in expected_index["parts"].values():
    expected_triangles[part["objectName"]] = part["triangles"]
for object_name, lod in expected_index["lods"].items():
    expected_triangles[object_name] = lod["triangles"]
expected_triangles[expected_index["collision"]["objectName"]] = (
    expected_index["collision"]["triangles"]
)

results = []
for filename in sorted(
    file_name
    for file_name in os.listdir(EXPORT_DIR)
    if file_name.lower().endswith(".fbx")
):
    clear_scene()
    filepath = os.path.join(EXPORT_DIR, filename)
    bpy.ops.import_scene.fbx(filepath=filepath)
    mesh_objects = [
        obj for obj in bpy.context.scene.objects if obj.type == "MESH"
    ]
    triangle_total = 0
    material_slots = set()
    for obj in mesh_objects:
        obj.data.calc_loop_triangles()
        triangle_total += len(obj.data.loop_triangles)
        material_slots.update(
            material.name
            for material in obj.data.materials
            if material is not None
        )
    if mesh_objects:
        minimum, maximum = world_bounds(mesh_objects)
        dims = [
            round(value, 6) for value in (maximum - minimum)
        ]
    else:
        dims = [0.0, 0.0, 0.0]

    stem = os.path.splitext(filename)[0]
    expected = expected_triangles.get(stem)
    delta = triangle_total - expected if expected is not None else None
    passed = (
        bool(mesh_objects)
        and all(value > 0.0 for value in dims)
        and (expected is None or triangle_total == expected)
        and (filename == "SM_V06_Collision.fbx" or bool(material_slots))
    )
    results.append(
        {
            "file": filename,
            "meshObjects": [obj.name for obj in mesh_objects],
            "meshObjectCount": len(mesh_objects),
            "triangles": triangle_total,
            "expectedTriangles": expected,
            "triangleDelta": delta,
            "materialCount": len(material_slots),
            "dimensions": dims,
            "pass": passed,
        }
    )

report = {
    "status": (
        "PASS"
        if results and all(item["pass"] for item in results)
        else "FAIL"
    ),
    "fileCount": len(results),
    "expectedFileCount": expected_index["expectedFbxCount"],
    "files": results,
}
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

print(f"V06_FBX_READBACK_OK={REPORT_PATH}", flush=True)
print(f"V06_FBX_READBACK_STATUS={report['status']}", flush=True)
