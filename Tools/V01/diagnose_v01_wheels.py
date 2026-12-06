"""Diagnose source wheel transforms before and after axis normalization."""

import math

import bpy
from mathutils import Matrix, Vector


SOURCE = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan\02_解包\source\Tozzo98.fbx"
)


def bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    minimum = Vector(
        tuple(min(point[i] for point in points) for i in range(3))
    )
    maximum = Vector(
        tuple(max(point[i] for point in points) for i in range(3))
    )
    return minimum, maximum, (minimum + maximum) * 0.5


def bake(obj):
    transform = obj.matrix_world.copy()
    obj.parent = None
    obj.data.transform(transform)
    obj.matrix_world = Matrix.Identity(4)


def rotate_mesh_about(obj, matrix, center):
    obj.data.transform(
        Matrix.Translation(center)
        @ matrix
        @ Matrix.Translation(-center)
    )


def orient_axis_to_y(obj):
    minimum, maximum, center = bounds(obj)
    size = maximum - minimum
    smallest_axis = min(range(3), key=lambda index: size[index])
    if smallest_axis == 2:
        rotate_mesh_about(obj, Matrix.Rotation(math.radians(90), 4, "X"), center)
    elif smallest_axis == 0:
        rotate_mesh_about(obj, Matrix.Rotation(math.radians(90), 4, "Z"), center)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SOURCE)
for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    if "WheelStock_" not in obj.name:
        continue
    bake(obj)
    minimum, maximum, center = bounds(obj)
    print(
        "BEFORE",
        obj.name,
        tuple(round(value, 6) for value in minimum),
        tuple(round(value, 6) for value in maximum),
        tuple(round(value, 6) for value in center),
    )
    orient_axis_to_y(obj)
    minimum2, maximum2, center2 = bounds(obj)
    print(
        "AFTER",
        obj.name,
        tuple(round(value, 6) for value in minimum2),
        tuple(round(value, 6) for value in maximum2),
        tuple(round(value, 6) for value in center2),
    )
