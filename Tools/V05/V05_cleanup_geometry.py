import bmesh
import bpy
import json
import os


ROOT = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
V05_DIR = os.path.join(ROOT, r"02_车辆资产\V05_跑车")
BLEND = os.path.join(V05_DIR, r"02_Blender工程\V05_SportsCar.blend")
REPORT = os.path.join(V05_DIR, r"06_交接资料\网格清理检查.json")

PART_COLLECTIONS = ("V05_EXPORT", "V05_LOD1", "V05_LOD2", "V05_COLLISION")

bpy.ops.wm.open_mainfile(filepath=BLEND)
report = {"status": "PASS", "objects": []}

for collection_name in PART_COLLECTIONS:
    collection = bpy.data.collections.get(collection_name)
    if collection is None:
        raise RuntimeError(f"Missing {collection_name}")
    for obj in list(collection.objects):
        if obj.type != "MESH":
            continue
        before = len(obj.data.polygons)
        mesh = bmesh.new()
        mesh.from_mesh(obj.data)
        bmesh.ops.dissolve_degenerate(
            mesh, dist=1.0e-8, edges=list(mesh.edges)
        )
        bmesh.ops.recalc_face_normals(mesh, faces=list(mesh.faces))
        mesh.to_mesh(obj.data)
        mesh.free()
        obj.data.validate(clean_customdata=False)
        obj.data.update()
        non_zero_normals = all(
            vertex.normal.length_squared > 1.0e-16
            for vertex in obj.data.vertices
        )
        report["objects"].append(
            {
                "collection": collection_name,
                "object": obj.name,
                "facesBefore": before,
                "facesAfter": len(obj.data.polygons),
                "vertexNormalsNonZero": non_zero_normals,
            }
        )
        if not non_zero_normals:
            report["status"] = "PARTIAL"

bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
with open(REPORT, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
print("V05_GEOMETRY_CLEAN_OK=" + REPORT)
