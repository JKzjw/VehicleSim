import json
from pathlib import Path

import bpy


PROJECT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
V05_DIR = PROJECT / "02_车辆资产" / "V05_跑车"
EXPORT_REPORT = V05_DIR / "06_交接资料" / "V05_Unreal部件导出.json"
OUTPUT = V05_DIR / "06_交接资料" / "V05_FBX回读验收.json"

report = json.loads(EXPORT_REPORT.read_text(encoding="utf-8"))
records = {}
failures = []


def inspect_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(
        filepath=str(path),
        use_custom_normals=True,
        automatic_bone_orientation=True,
    )
    meshes = [
        obj for obj in bpy.context.scene.objects if obj.type == "MESH"
    ]
    triangles = 0
    vertices = 0
    materials = set()
    for obj in meshes:
        obj.data.calc_loop_triangles()
        triangles += len(obj.data.loop_triangles)
        vertices += len(obj.data.vertices)
        materials.update(
            material.name
            for material in obj.data.materials
            if material is not None
        )
    return {
        "meshObjects": len(meshes),
        "vertices": vertices,
        "triangles": triangles,
        "materials": sorted(materials),
    }


for part_name, expected in report["parts"].items():
    actual = inspect_fbx(Path(expected["file"]))
    tolerance = max(4, round(expected["triangles"] * 0.005))
    passed = (
        actual["meshObjects"] >= 1
        and abs(actual["triangles"] - expected["triangles"]) <= tolerance
    )
    records[part_name] = {
        "expectedTriangles": expected["triangles"],
        "actual": actual,
        "passed": passed,
    }
    if not passed:
        failures.append(f"{part_name} base triangle mismatch")

for lod_name, expected in report["lods"].items():
    actual = inspect_fbx(Path(expected["file"]))
    tolerance = max(4, round(expected["triangles"] * 0.01))
    passed = (
        actual["meshObjects"] >= 1
        and abs(actual["triangles"] - expected["triangles"]) <= tolerance
    )
    records[lod_name] = {
        "expectedTriangles": expected["triangles"],
        "actual": actual,
        "passed": passed,
    }
    if not passed:
        failures.append(f"{lod_name} triangle mismatch")

collision = inspect_fbx(Path(report["collision"]["file"]))
collision_passed = (
    collision["meshObjects"] >= 1
    and collision["triangles"] == 48
)
records["Collision"] = {
    "expectedTriangles": 48,
    "actual": collision,
    "passed": collision_passed,
}
if not collision_passed:
    failures.append("Collision triangle count mismatch")

result = {
    "status": "PASS" if not failures else "FAIL",
    "failures": failures,
    "fbxFilesChecked": len(records),
    "records": records,
}
OUTPUT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print(f"V05_FBX_READBACK={result['status']}")
print(f"V05_FBX_READBACK_FILES={len(records)}")
print(f"V05_FBX_READBACK_REPORT={OUTPUT}")
