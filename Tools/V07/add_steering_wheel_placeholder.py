import math
import os

import bpy
from mathutils import Matrix, Vector


ROOT_DIR = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
V07_DIR = os.path.join(ROOT_DIR, r"02_车辆资产\V07_旅行车")
BLEND = os.path.join(V07_DIR, r"02_Blender工程\V07_Wagon.blend")

CONTROL_NAME = "V07_SteeringWheel"
BASE_MESH_NAME = "V07_SteeringWheel_Mesh"
WHEEL_TILT_X = math.radians(105.0)


def clear_previous_placeholder():
    for obj in list(bpy.data.objects):
        if obj.get("v07_steering_placeholder") or obj.name.startswith(
            "V07_SteeringWheel_"
        ):
            bpy.data.objects.remove(obj, do_unlink=True)


def select_only(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def apply_material(obj, material):
    obj.data.materials.clear()
    obj.data.materials.append(material)


def add_cylinder_between(start, end, radius, vertices, material):
    midpoint = (start + end) * 0.5
    direction = end - start
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=direction.length,
        location=midpoint,
    )
    spoke = bpy.context.object
    spoke.rotation_mode = "QUATERNION"
    spoke.rotation_quaternion = direction.to_track_quat("Z", "Y")
    apply_material(spoke, material)
    return spoke


def build_wheel(center, major_segments, minor_segments, cylinder_segments):
    wheel_material = bpy.data.materials.get("V07_Int_Cab")
    hub_material = bpy.data.materials.get("V07_Mirror")
    if wheel_material is None or hub_material is None:
        raise RuntimeError("V07 interior/mirror materials are missing")

    created = []
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.18,
        minor_radius=0.022,
        major_segments=major_segments,
        minor_segments=minor_segments,
        location=center,
        rotation=(WHEEL_TILT_X, 0.0, 0.0),
    )
    rim = bpy.context.object
    apply_material(rim, wheel_material)
    created.append(rim)

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=cylinder_segments,
        radius=0.043,
        depth=0.038,
        location=center,
        rotation=(WHEEL_TILT_X, 0.0, 0.0),
    )
    hub = bpy.context.object
    apply_material(hub, hub_material)
    created.append(hub)

    wheel_rotation = Matrix.Rotation(WHEEL_TILT_X, 4, "X")
    for angle_degrees in (0.0, 120.0, 240.0):
        angle = math.radians(angle_degrees)
        direction = wheel_rotation @ Vector(
            (math.cos(angle), math.sin(angle), 0.0)
        )
        start = center + direction * 0.028
        end = center + direction * 0.16
        spoke = add_cylinder_between(
            start,
            end,
            radius=0.011,
            vertices=cylinder_segments,
            material=hub_material,
        )
        created.append(spoke)

    select_only(created)
    bpy.ops.object.join()
    joined = bpy.context.object
    joined.name = BASE_MESH_NAME
    joined.data.name = f"{BASE_MESH_NAME}_Data"
    triangulate = joined.modifiers.new("Triangulate", "TRIANGULATE")
    bpy.context.view_layer.objects.active = joined
    bpy.ops.object.modifier_apply(modifier=triangulate.name)
    joined["v07_steering_placeholder"] = True
    return joined


def normalize_origin_to_control(obj, control, output_name):
    bpy.context.scene.cursor.location = control.matrix_world.translation
    select_only([obj])
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
    obj.name = output_name
    obj.data.name = f"{output_name}_Data"
    obj["v07_steering_placeholder"] = True
    return obj


bpy.ops.wm.open_mainfile(filepath=BLEND)
control = bpy.data.objects.get(CONTROL_NAME)
if control is None or control.type != "EMPTY":
    raise RuntimeError(f"{CONTROL_NAME} control empty is missing")

clear_previous_placeholder()
center = control.matrix_world.translation.copy()
base = build_wheel(
    center,
    major_segments=32,
    minor_segments=8,
    cylinder_segments=16,
)
base.parent = control
base.matrix_parent_inverse = control.matrix_world.inverted()
normalize_origin_to_control(base, control, BASE_MESH_NAME)

lod_specs = (
    ("V07_LOD1", "V07_SteeringWheel_LOD1", 24, 6, 12),
    ("V07_LOD2", "V07_SteeringWheel_LOD2", 12, 4, 8),
)
for collection_name, output_name, major, minor, cylinder in lod_specs:
    collection = bpy.data.collections.get(collection_name)
    if collection is None:
        collection = bpy.data.collections.new(collection_name)
        bpy.context.scene.collection.children.link(collection)
    lod = build_wheel(
        center,
        major_segments=major,
        minor_segments=minor,
        cylinder_segments=cylinder,
    )
    normalize_origin_to_control(lod, control, output_name)
    for owner in list(lod.users_collection):
        owner.objects.unlink(lod)
    collection.objects.link(lod)

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print(
    "V07_STEERING_PLACEHOLDER_OK="
    + BASE_MESH_NAME
    + ";LOD0="
    + str(len(base.data.polygons))
    + ";LOD1="
    + str(len(bpy.data.objects['V07_SteeringWheel_LOD1'].data.polygons))
    + ";LOD2="
    + str(len(bpy.data.objects['V07_SteeringWheel_LOD2'].data.polygons))
)
