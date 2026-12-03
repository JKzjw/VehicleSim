"""Inspect the Honda Odyssey source without modifying it."""

import json
import os
import re

import bpy
from mathutils import Vector


TASK_ROOT = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
SOURCE = os.path.join(
    TASK_ROOT,
    r"02_车辆资产\V06_MPV\01_源模型"
    r"\V06_Honda_Odyssey_Original\source"
    r"\Honda_Odyssey_2018_FM7_Sketchfab.glb",
)
REPORT = os.path.join(
    TASK_ROOT,
    r"02_车辆资产\V06_MPV\06_交接资料"
    r"\V06源结构完整检查_2026-12-03.json",
)


def world_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    minimum = [min(point[index] for point in points) for index in range(3)]
    maximum = [max(point[index] for point in points) for index in range(3)]
    return minimum, maximum


def classify(name):
    patterns = (
        ("door_fl", r"(?:doorCard|doorHandle|doorJamb|speakerDoor)LF|glassLFL?$"),
        ("door_rl", r"(?:doorCard|doorHandle|doorJamb|speakerDoor)LR|glassLRL?$"),
        ("door_fr", r"(?:doorCard|doorHandle|doorJamb|speakerDoor)RF|glassRFL?$"),
        ("door_rr", r"(?:doorCard|doorHandle|doorJamb|speakerDoor)RR|glassRRL?$"),
        ("hood", r"^hood(?:_|Liner)"),
        ("trunk", r"^trunk(?:_|Bay|Liner|SideMarkers)"),
        ("wheel_fl", r"^(?:rim|tyre)_LF|^(?:HON_rotor|HON_caliper)LF"),
        ("wheel_fr", r"^(?:rim|tyre)_RF|^(?:HON_rotor|HON_caliper)RF"),
        ("wheel_rl", r"^(?:rim|tyre)_LR|^(?:HON_rotor|HON_caliper)LR"),
        ("wheel_rr", r"^(?:rim|tyre)_RR|^(?:HON_rotor|HON_caliper)RR"),
        ("steering_wheel", r"^steeringWheel_"),
    )
    for group, pattern in patterns:
        if re.search(pattern, name):
            return group
    return "body"


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SOURCE)
bpy.context.view_layer.update()

meshes = [obj for obj in bpy.data.objects if obj.type == "MESH"]
armatures = [obj for obj in bpy.data.objects if obj.type == "ARMATURE"]
empties = [obj for obj in bpy.data.objects if obj.type == "EMPTY"]
all_points = [
    obj.matrix_world @ Vector(corner)
    for obj in meshes
    for corner in obj.bound_box
]
scene_min = [min(point[index] for point in all_points) for index in range(3)]
scene_max = [max(point[index] for point in all_points) for index in range(3)]

groups = {}
objects = []
for obj in sorted(meshes, key=lambda item: item.name):
    minimum, maximum = world_bounds(obj)
    group = classify(obj.name)
    weighted_groups = {}
    for vertex in obj.data.vertices:
        for membership in vertex.groups:
            if membership.weight <= 0.000001:
                continue
            name = obj.vertex_groups[membership.group].name
            item = weighted_groups.setdefault(
                name, {"vertexCount": 0, "maxWeight": 0.0}
            )
            item["vertexCount"] += 1
            item["maxWeight"] = max(
                item["maxWeight"], float(membership.weight)
            )
    groups.setdefault(group, []).append(obj.name)
    objects.append(
        {
            "name": obj.name,
            "group": group,
            "parent": obj.parent.name if obj.parent else None,
            "vertices": len(obj.data.vertices),
            "polygons": len(obj.data.polygons),
            "materials": [
                slot.material.name if slot.material else None
                for slot in obj.material_slots
            ],
            "vertexGroups": [
                group.name for group in obj.vertex_groups
            ],
            "weightedVertexGroups": {
                name: {
                    "vertexCount": row["vertexCount"],
                    "maxWeight": round(row["maxWeight"], 6),
                }
                for name, row in sorted(weighted_groups.items())
            },
            "armatureModifiers": [
                modifier.object.name
                for modifier in obj.modifiers
                if modifier.type == "ARMATURE" and modifier.object
            ],
            "location": [round(float(value), 6) for value in obj.location],
            "worldBoundsMin": [round(float(value), 6) for value in minimum],
            "worldBoundsMax": [round(float(value), 6) for value in maximum],
        }
    )

report = {
    "source": SOURCE,
    "blenderVersion": bpy.app.version_string,
    "objectCounts": {
        "mesh": len(meshes),
        "armature": len(armatures),
        "empty": len(empties),
    },
    "actions": [action.name for action in bpy.data.actions],
    "materials": [
        {
            "name": material.name,
            "diffuseColor": [
                round(float(value), 6)
                for value in material.diffuse_color
            ],
            "images": sorted(
                {
                    node.image.name
                    for node in material.node_tree.nodes
                    if node.type == "TEX_IMAGE" and node.image
                }
            )
            if material.use_nodes and material.node_tree
            else [],
        }
        for material in sorted(
            bpy.data.materials, key=lambda item: item.name
        )
    ],
    "actionDetails": [
        {
            "name": action.name,
            "frameRange": [
                round(float(value), 3) for value in action.frame_range
            ],
            "boneNames": sorted(
                {
                    curve.data_path.split('"')[1]
                    for curve in action.fcurves
                    if 'pose.bones["' in curve.data_path
                }
            ),
        }
        for action in bpy.data.actions
    ],
    "armatures": [
        {
            "name": armature.name,
            "bones": [
                {
                    "name": bone.name,
                    "parent": bone.parent.name if bone.parent else None,
                    "useDeform": bool(bone.use_deform),
                    "head": [
                        round(float(value), 6)
                        for value in bone.head_local
                    ],
                    "tail": [
                        round(float(value), 6)
                        for value in bone.tail_local
                    ],
                }
                for bone in armature.data.bones
            ],
        }
        for armature in armatures
    ],
    "sceneBounds": {
        "min": [round(float(value), 6) for value in scene_min],
        "max": [round(float(value), 6) for value in scene_max],
        "size": [
            round(float(scene_max[index] - scene_min[index]), 6)
            for index in range(3)
        ],
    },
    "groupCounts": {
        group: len(names) for group, names in sorted(groups.items())
    },
    "groupVertexTotals": {
        group: sum(
            item["vertices"] for item in objects if item["group"] == group
        )
        for group in sorted(groups)
    },
    "groupPolygonTotals": {
        group: sum(
            item["polygons"] for item in objects if item["group"] == group
        )
        for group in sorted(groups)
    },
    "groups": {group: names for group, names in sorted(groups.items())},
    "objects": objects,
}

os.makedirs(os.path.dirname(REPORT), exist_ok=True)
with open(REPORT, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
print("V06_STRUCTURE_REPORT=" + REPORT, flush=True)
print("V06_GROUP_COUNTS=" + json.dumps(report["groupCounts"]), flush=True)
