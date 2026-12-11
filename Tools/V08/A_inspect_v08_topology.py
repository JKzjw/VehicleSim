"""Inspect the V08 source hierarchy and connected surface islands."""

from __future__ import annotations

import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


PROJECT_DIR = Path(bpy.data.filepath).parent if bpy.data.filepath else Path(
    r"C:\Users\zhujingwen\.codex\worktrees\Parts_Entry_20261211\VehicleSim"
)
SOURCE = (
    PROJECT_DIR
    / "SourceAssets"
    / "V08_HondaFit_Hybrid_2020"
    / "02_Extracted"
    / "InnerSource"
    / "FinalModel"
    / "FINAL_MODEL_1.fbx"
)
REPORT = PROJECT_DIR / "Docs" / "V08" / "V08_source_topology.json"


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def bounds(points):
    minimum = Vector((math.inf, math.inf, math.inf))
    maximum = Vector((-math.inf, -math.inf, -math.inf))
    for point in points:
        for axis in range(3):
            minimum[axis] = min(minimum[axis], point[axis])
            maximum[axis] = max(maximum[axis], point[axis])
    return minimum, maximum


def object_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return bounds(points)


def vector_json(value):
    return [round(float(item), 6) for item in value]


def connected_components(obj):
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    mesh.faces.ensure_lookup_table()
    remaining = set(mesh.faces)
    components = []
    while remaining:
        seed = remaining.pop()
        stack = [seed]
        faces = [seed]
        while stack:
            face = stack.pop()
            for edge in face.edges:
                for linked in edge.link_faces:
                    if linked in remaining:
                        remaining.remove(linked)
                        stack.append(linked)
                        faces.append(linked)
        points = [
            obj.matrix_world @ vertex.co
            for face in faces
            for vertex in face.verts
        ]
        minimum, maximum = bounds(points)
        material_indices = sorted({face.material_index for face in faces})
        material_names = sorted(
            {
                obj.material_slots[index].material.name
                for index in material_indices
                if index < len(obj.material_slots)
                and obj.material_slots[index].material
            }
        )
        components.append(
            {
                "faces": len(faces),
                "boundsMin": vector_json(minimum),
                "boundsMax": vector_json(maximum),
                "center": vector_json((minimum + maximum) * 0.5),
                "materials": material_names,
            }
        )
    mesh.free()
    components.sort(key=lambda row: row["faces"], reverse=True)
    return components


clear_scene()
bpy.ops.import_scene.fbx(filepath=str(SOURCE), use_custom_normals=True)
bpy.context.view_layer.update()

roots = [obj for obj in bpy.context.scene.objects if obj.parent is None]
transform = Matrix.Scale(40.0, 4) @ Matrix.Rotation(math.pi, 4, "Z")
for root in roots:
    root.matrix_world = transform @ root.matrix_world
bpy.context.view_layer.update()

meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
all_points = [
    obj.matrix_world @ Vector(corner)
    for obj in meshes
    for corner in obj.bound_box
]
minimum, _ = bounds(all_points)
ground_shift = Matrix.Translation(Vector((0.0, 0.0, -minimum.z)))
for root in roots:
    root.matrix_world = ground_shift @ root.matrix_world
bpy.context.view_layer.update()

rows = []
for obj in sorted(meshes, key=lambda item: item.name):
    minimum, maximum = object_bounds(obj)
    components = connected_components(obj)
    rows.append(
        {
            "name": obj.name,
            "parent": obj.parent.name if obj.parent else None,
            "vertices": len(obj.data.vertices),
            "polygons": len(obj.data.polygons),
            "materials": [
                slot.material.name if slot.material else None
                for slot in obj.material_slots
            ],
            "boundsMin": vector_json(minimum),
            "boundsMax": vector_json(maximum),
            "size": vector_json(maximum - minimum),
            "componentCount": len(components),
            "components": components[:20],
        }
    )

def descendants(root):
    result = {root}
    stack = list(root.children)
    while stack:
        current = stack.pop()
        result.add(current)
        stack.extend(current.children)
    return result


def duplicate_mesh(source):
    copy = source.copy()
    copy.data = source.data.copy()
    copy.parent = None
    copy.matrix_world = source.matrix_world.copy()
    bpy.context.scene.collection.objects.link(copy)
    return copy


def region_for_point(point):
    x, y, z = point
    if abs(x) > 0.55 and -2.35 < y < -1.05 and 0.35 < z < 1.55:
        return "Door_FL" if x < 0 else "Door_FR"
    if abs(x) > 0.55 and -3.40 < y < -2.35 and 0.35 < z < 1.55:
        return "Door_RL" if x < 0 else "Door_RR"
    if abs(x) < 0.95 and -1.28 < y < -0.22 and 0.68 < z < 1.30:
        return "Hood"
    if abs(x) < 0.95 and -4.02 < y < -3.35 and 0.68 < z < 1.45:
        return "Trunk"
    return "Body"


wheel_roots = [
    bpy.data.objects[name]
    for name in (
        "Toyota_Hubcap1",
        "Toyota_Hubcap2",
        "Toyota_Hubcap3",
        "Toyota_Hubcap4",
    )
    if name in bpy.data.objects
]
wheel_objects = set()
for wheel_root in wheel_roots:
    wheel_objects.update(descendants(wheel_root))
body_sources = [obj for obj in meshes if obj not in wheel_objects]
copies = [duplicate_mesh(obj) for obj in body_sources]
bpy.ops.object.select_all(action="DESELECT")
for copy in copies:
    copy.select_set(True)
bpy.context.view_layer.objects.active = copies[0]
bpy.ops.object.join()
body_joined = bpy.context.object
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
body_components = connected_components(body_joined)
component_classification = {
    "Door_FL": {"whole": 0, "intersect": 0},
    "Door_FR": {"whole": 0, "intersect": 0},
    "Door_RL": {"whole": 0, "intersect": 0},
    "Door_RR": {"whole": 0, "intersect": 0},
    "Hood": {"whole": 0, "intersect": 0},
    "Trunk": {"whole": 0, "intersect": 0},
    "Body": {"whole": 0, "intersect": 0},
}
for component in body_components:
    center_region = region_for_point(Vector(component["center"]))
    component_classification[center_region]["whole"] += 1
    if center_region != "Body":
        minimum = Vector(component["boundsMin"])
        maximum = Vector(component["boundsMax"])
        corners = [
            Vector((x, y, z))
            for x in (minimum.x, maximum.x)
            for y in (minimum.y, maximum.y)
            for z in (minimum.z, maximum.z)
        ]
        if not all(
            region_for_point(corner) == center_region for corner in corners
        ):
            component_classification[center_region]["intersect"] += 1

REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text(
    json.dumps(
        {
            "source": str(SOURCE),
            "rootObjects": [
                {
                    "name": obj.name,
                    "children": [child.name for child in obj.children],
                }
                for obj in roots
            ],
            "meshCount": len(meshes),
            "meshes": rows,
            "joinedBodyComponents": body_components,
            "joinedBodyClassification": component_classification,
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
print(f"V08_TOPOLOGY_REPORT={REPORT}")
