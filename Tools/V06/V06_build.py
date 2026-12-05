"""Build the standardized V06 MPV Blender asset from the Honda source."""

import json
import math
import os
import re

import bpy
from mathutils import Matrix, Vector


TASK_ROOT = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
V06_ROOT = os.path.join(TASK_ROOT, r"02_车辆资产\V06_MPV")
SOURCE = os.path.join(
    V06_ROOT,
    r"01_源模型\V06_Honda_Odyssey_Original\source"
    r"\Honda_Odyssey_2018_FM7_Sketchfab.glb",
)
BLEND_OUT = os.path.join(V06_ROOT, r"02_Blender工程\V06_MPV.blend")
RENDER_DIR = os.path.join(V06_ROOT, r"05_渲染\最终检查")
REPORT_OUT = os.path.join(
    V06_ROOT, r"06_交接资料\V06_Blender工作文件检查_2026-12-03.json"
)


def ensure_collection(name):
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
    return collection


def link_only(obj, collection):
    for old_collection in list(obj.users_collection):
        old_collection.objects.unlink(obj)
    collection.objects.link(obj)


def parent_keep_world(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = world


def make_empty(name, location, collection, parent=None):
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.15
    obj.matrix_world = Matrix.Translation(Vector(location))
    bpy.context.view_layer.update()
    if parent:
        parent_keep_world(obj, parent)
    return obj


def world_bounds(objects):
    minimum = Vector((math.inf, math.inf, math.inf))
    maximum = Vector((-math.inf, -math.inf, -math.inf))
    for obj in objects:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            point = obj.matrix_world @ Vector(corner)
            for axis in range(3):
                minimum[axis] = min(minimum[axis], point[axis])
                maximum[axis] = max(maximum[axis], point[axis])
    return minimum, maximum


def duplicate_transformed(source, transform):
    copy = source.copy()
    copy.data = source.data.copy()
    copy.parent = None
    copy.modifiers.clear()
    copy.matrix_world = transform @ source.matrix_world
    copy.hide_render = False
    copy.hide_set(False)
    bpy.context.scene.collection.objects.link(copy)
    bpy.ops.object.select_all(action="DESELECT")
    copy.select_set(True)
    bpy.context.view_layer.objects.active = copy
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return copy


def join_group(source_objects, name, pivot, collection, parent, transform):
    if not source_objects:
        raise RuntimeError(f"Empty source group: {name}")
    copies = [duplicate_transformed(source, transform) for source in source_objects]
    bpy.ops.object.select_all(action="DESELECT")
    for copy in copies:
        copy.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    mesh_obj = bpy.context.object
    mesh_obj.name = f"{name}_Mesh"
    mesh_obj.data.name = f"{mesh_obj.name}_Data"
    bpy.context.scene.cursor.location = pivot
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
    control = make_empty(name, pivot, collection, parent)
    link_only(mesh_obj, collection)
    parent_keep_world(mesh_obj, control)
    mesh_obj["source_part"] = name
    return control, mesh_obj


def add_box(name, location, dimensions, collection, parent, material):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    link_only(obj, collection)
    parent_keep_world(obj, parent)
    obj.data.materials.append(material)
    obj.hide_render = True
    return obj


def make_material(name, color):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = color
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = 0.5
    links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    return material


def look_at(obj, target):
    obj.rotation_euler = (
        Vector(target) - obj.location
    ).to_track_quat("-Z", "Y").to_euler()


def transformed_bounds(objects, transform):
    points = [
        transform @ source.matrix_world @ Vector(corner)
        for source in objects
        for corner in source.bound_box
    ]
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
    return minimum, maximum


def weighted_bones(obj):
    result = set()
    for vertex in obj.data.vertices:
        for membership in vertex.groups:
            if membership.weight > 0.000001:
                result.add(obj.vertex_groups[membership.group].name)
    return result


for folder in (
    os.path.dirname(BLEND_OUT),
    RENDER_DIR,
    os.path.dirname(REPORT_OUT),
):
    os.makedirs(folder, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SOURCE)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.look = "AgX - Medium High Contrast"

armatures = [obj for obj in scene.objects if obj.type == "ARMATURE"]
for armature in armatures:
    armature.data.pose_position = "REST"

source_meshes = [obj for obj in scene.objects if obj.type == "MESH"]
source_min, source_max = world_bounds(source_meshes)
center_y = (source_min.y + source_max.y) * 0.5
vehicle_transform = (
    Matrix.Translation(Vector((0.0, 0.0, -source_min.z)))
    @ Matrix.Rotation(math.pi, 4, "Z")
    @ Matrix.Translation(Vector((0.0, -center_y, 0.0)))
)

weighted = {obj.name: weighted_bones(obj) for obj in source_meshes}
groups = {
    "V06_Door_FL": [],
    "V06_Door_FR": [],
    "V06_Door_RL": [],
    "V06_Door_RR": [],
    "V06_Hood": [],
    "V06_Trunk": [],
    "V06_SteeringWheel": [],
    "V06_Wheel_FL": [],
    "V06_Wheel_FR": [],
    "V06_Wheel_RL": [],
    "V06_Wheel_RR": [],
}

bone_groups = {
    "boneDoorLF": "V06_Door_FL",
    "boneDoorRF": "V06_Door_FR",
    "boneDoorLR": "V06_Door_RL",
    "boneDoorRR": "V06_Door_RR",
    "boneHood": "V06_Hood",
    "bonehoodLinerStrut": "V06_Hood",
    "boneTrunk": "V06_Trunk",
}

for obj in source_meshes:
    name = obj.name
    assigned = False
    for bone, group_name in bone_groups.items():
        if bone in weighted[name]:
            groups[group_name].append(obj)
            assigned = True
            break
    if assigned:
        continue
    if name.startswith("steeringWheel_"):
        groups["V06_SteeringWheel"].append(obj)
        continue
    wheel_match = re.match(
        r"^(?:rim|tyre)_([LR][FR])_|^(?:HON_rotor|HON_caliper)([LR][FR])_",
        name,
    )
    if wheel_match:
        suffix = wheel_match.group(1) or wheel_match.group(2)
        part_suffix = {
            "LF": "FL",
            "RF": "FR",
            "LR": "RL",
            "RR": "RR",
        }[suffix]
        groups[f"V06_Wheel_{part_suffix}"].append(obj)

assigned_names = {
    obj.name for objects in groups.values() for obj in objects
}
groups["V06_Body"] = [
    obj
    for obj in source_meshes
    if obj.name not in assigned_names and obj.name not in {"Icosphere", "_CSB"}
]
print("V06_STAGE_GROUPS_READY=" + json.dumps({
    group_name: len(objects) for group_name, objects in groups.items()
}), flush=True)

expected_minimums = {
    "V06_Door_FL": 30,
    "V06_Door_FR": 30,
    "V06_Door_RL": 20,
    "V06_Door_RR": 20,
    "V06_Hood": 5,
    "V06_Trunk": 30,
    "V06_SteeringWheel": 17,
    "V06_Wheel_FL": 17,
    "V06_Wheel_FR": 17,
    "V06_Wheel_RL": 17,
    "V06_Wheel_RR": 17,
}
for group_name, minimum_count in expected_minimums.items():
    if len(groups[group_name]) < minimum_count:
        raise RuntimeError(
            f"{group_name} has {len(groups[group_name])} objects, "
            f"expected at least {minimum_count}"
        )

export_collection = ensure_collection("V06_EXPORT")
rig_collection = ensure_collection("V06_RIG")
archive_collection = ensure_collection("ZZ_V06_SOURCE_ARCHIVE")
lod1_collection = ensure_collection("V06_LOD1")
lod2_collection = ensure_collection("V06_LOD2")
collision_collection = ensure_collection("V06_COLLISION")
preview_collection = ensure_collection("V06_PREVIEW")

root = make_empty("V06_Root", (0.0, 0.0, 0.0), rig_collection)
root["asset_id"] = "V06"
root["display_name"] = "Honda Odyssey 2018 MPV"
root["source_front_axis"] = "-Y before 180 degree Z rotation"
root["source_units"] = "meters"

bounds = {
    group_name: transformed_bounds(objects, vehicle_transform)
    for group_name, objects in groups.items()
}

controls = {}
part_meshes = {}

body_control, body_mesh = join_group(
    groups["V06_Body"],
    "V06_Body",
    Vector((0.0, 0.0, 0.0)),
    export_collection,
    root,
    vehicle_transform,
)
print("V06_STAGE_BODY_JOINED", flush=True)
body_control["motion_type"] = "static"
controls["V06_Body"] = body_control
part_meshes["V06_Body"] = body_mesh

for door_name in (
    "V06_Door_FL",
    "V06_Door_FR",
    "V06_Door_RL",
    "V06_Door_RR",
):
    minimum, maximum = bounds[door_name]
    if door_name.endswith("_FL") or door_name.endswith("_FR"):
        pivot = Vector(
            (
                (minimum.x + maximum.x) * 0.5,
                maximum.y,
                (minimum.z + maximum.z) * 0.5,
            )
        )
        motion = "hinge"
    else:
        pivot = (minimum + maximum) * 0.5
        motion = "slider"
    control, mesh_obj = join_group(
        groups[door_name],
        door_name,
        pivot,
        export_collection,
        root,
        vehicle_transform,
    )
    control["motion_type"] = motion
    control["part_id"] = door_name.replace("V06_", "").lower()
    if motion == "hinge":
        control["open_axis"] = "Z"
        control["open_min_deg"] = 0.0
        control["open_max_deg"] = 70.0
    else:
        control["slide_axis"] = "Y"
        control["slide_min_m"] = -0.70
        control["slide_max_m"] = 0.0
    controls[door_name] = control
    part_meshes[door_name] = mesh_obj
    print(f"V06_STAGE_PART_JOINED={door_name}", flush=True)

hood_minimum, hood_maximum = bounds["V06_Hood"]
hood_pivot = Vector(
    (
        (hood_minimum.x + hood_maximum.x) * 0.5,
        hood_minimum.y,
        hood_maximum.z,
    )
)
hood_control, hood_mesh = join_group(
    groups["V06_Hood"],
    "V06_Hood",
    hood_pivot,
    export_collection,
    root,
    vehicle_transform,
)
hood_control["motion_type"] = "hinge"
hood_control["open_axis"] = "X"
hood_control["open_min_deg"] = 0.0
hood_control["open_max_deg"] = 55.0
controls["V06_Hood"] = hood_control
part_meshes["V06_Hood"] = hood_mesh
print("V06_STAGE_PART_JOINED=V06_Hood", flush=True)

trunk_minimum, trunk_maximum = bounds["V06_Trunk"]
trunk_pivot = Vector(
    (
        (trunk_minimum.x + trunk_maximum.x) * 0.5,
        trunk_maximum.y,
        trunk_maximum.z,
    )
)
trunk_control, trunk_mesh = join_group(
    groups["V06_Trunk"],
    "V06_Trunk",
    trunk_pivot,
    export_collection,
    root,
    vehicle_transform,
)
trunk_control["motion_type"] = "hinge"
trunk_control["open_axis"] = "X"
trunk_control["open_min_deg"] = 0.0
trunk_control["open_max_deg"] = 80.0
controls["V06_Trunk"] = trunk_control
part_meshes["V06_Trunk"] = trunk_mesh
print("V06_STAGE_PART_JOINED=V06_Trunk", flush=True)

for wheel_name in (
    "V06_Wheel_FL",
    "V06_Wheel_FR",
    "V06_Wheel_RL",
    "V06_Wheel_RR",
):
    minimum, maximum = bounds[wheel_name]
    pivot = (minimum + maximum) * 0.5
    control, mesh_obj = join_group(
        groups[wheel_name],
        wheel_name,
        pivot,
        export_collection,
        root,
        vehicle_transform,
    )
    control["motion_type"] = "steer_spin" if wheel_name[-2] == "F" else "spin"
    control["spin_axis"] = "X"
    if control["motion_type"] == "steer_spin":
        control["steer_axis"] = "Z"
    controls[wheel_name] = control
    part_meshes[wheel_name] = mesh_obj
    print(f"V06_STAGE_PART_JOINED={wheel_name}", flush=True)

steering_minimum, steering_maximum = bounds["V06_SteeringWheel"]
steering_pivot = (steering_minimum + steering_maximum) * 0.5
steering_control, steering_mesh = join_group(
    groups["V06_SteeringWheel"],
    "V06_SteeringWheel",
    steering_pivot,
    export_collection,
    root,
    vehicle_transform,
)
steering_control["motion_type"] = "rotate"
steering_control["rotate_axis"] = "Y"
controls["V06_SteeringWheel"] = steering_control
part_meshes["V06_SteeringWheel"] = steering_mesh
print("V06_STAGE_PART_JOINED=V06_SteeringWheel", flush=True)

for source in list(scene.objects):
    if source in source_meshes or source.type in {"ARMATURE", "EMPTY"}:
        link_only(source, archive_collection)
        source.hide_render = True
        source.hide_set(True)

for collection, ratio, suffix in (
    (lod1_collection, 0.35, "LOD1"),
    (lod2_collection, 0.08, "LOD2"),
):
    for part_name, source_mesh in part_meshes.items():
        copy = source_mesh.copy()
        copy.data = source_mesh.data.copy()
        copy.name = f"{part_name}_{suffix}"
        copy.data.name = f"{copy.name}_Data"
        copy.parent = None
        copy.matrix_world = source_mesh.matrix_world.copy()
        copy.hide_render = True
        collection.objects.link(copy)
        bpy.context.view_layer.update()
        copy.hide_set(True)
        modifier = copy.modifiers.new(name=f"{suffix}_Decimate", type="DECIMATE")
        modifier.ratio = ratio
        bpy.context.view_layer.objects.active = copy
        bpy.ops.object.select_all(action="DESELECT")
        copy.select_set(True)
        bpy.ops.object.modifier_apply(modifier=modifier.name)
print("V06_STAGE_LOD_READY", flush=True)

vehicle_minimum, vehicle_maximum = world_bounds(list(part_meshes.values()))
vehicle_center = (vehicle_minimum + vehicle_maximum) * 0.5
vehicle_dimensions = vehicle_maximum - vehicle_minimum
collision_root = make_empty(
    "V06_Collision", (0.0, 0.0, 0.0), collision_collection
)
collision_material = make_material(
    "V06_CollisionPreview", (0.2, 0.65, 0.25, 1.0)
)
collision_specs = (
    (
        "V06_COL_Chassis",
        (vehicle_center.x, vehicle_center.y, 0.42),
        (vehicle_dimensions.x * 0.94, vehicle_dimensions.y * 0.84, 0.58),
    ),
    (
        "V06_COL_Cabin",
        (vehicle_center.x, vehicle_center.y - 0.15, 1.05),
        (vehicle_dimensions.x * 0.78, vehicle_dimensions.y * 0.52, 0.72),
    ),
    (
        "V06_COL_Front",
        (vehicle_center.x, vehicle_maximum.y - 0.42, 0.52),
        (vehicle_dimensions.x * 0.90, 0.76, 0.64),
    ),
    (
        "V06_COL_Rear",
        (vehicle_center.x, vehicle_minimum.y + 0.38, 0.62),
        (vehicle_dimensions.x * 0.92, 0.66, 0.82),
    ),
)
for name, location, dimensions in collision_specs:
    add_box(
        name,
        location,
        dimensions,
        collision_collection,
        collision_root,
        collision_material,
    )

studio_material = make_material(
    "V06_StudioFloor", (0.025, 0.035, 0.045, 1.0)
)
bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -0.01))
floor = bpy.context.object
floor.name = "V06_StudioFloor"
link_only(floor, preview_collection)
floor.data.materials.append(studio_material)

for name, location, energy, size in (
    ("V06_Key", (-4.0, 5.0, 5.0), 1900.0, 5.0),
    ("V06_Fill", (4.5, 3.0, 4.0), 1200.0, 4.5),
    ("V06_Rim", (2.0, -5.5, 4.5), 1600.0, 4.0),
):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    link_only(light, preview_collection)
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    look_at(light, (0.0, 0.0, 1.0))

bpy.ops.object.camera_add(location=(0.0, 0.0, 0.0))
camera = bpy.context.object
camera.name = "V06_Preview_Camera"
link_only(camera, preview_collection)
camera.data.lens = 52.0
scene.camera = camera

render_views = {
    "Hero": ((5.0, 7.0, 3.0), (0.0, 0.0, 1.05), 52.0),
    "Front": ((0.0, 9.0, 2.2), (0.0, 0.0, 1.0), 50.0),
    "Side": ((9.0, 0.0, 2.1), (0.0, 0.0, 1.0), 52.0),
    "RearThreeQuarter": ((-5.0, -7.0, 3.0), (0.0, 0.0, 1.0), 52.0),
}
render_report = {}
for label, (location, target, lens) in render_views.items():
    print(f"V06_STAGE_RENDERING={label}", flush=True)
    camera.location = location
    camera.data.lens = lens
    look_at(camera, target)
    path = os.path.join(RENDER_DIR, f"V06_MPV_{label}.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    render_report[label] = path

for control in controls.values():
    control.rotation_mode = "XYZ"

door_signs = {
    "V06_Door_FL": -1.0,
    "V06_Door_FR": 1.0,
}
for name, sign in door_signs.items():
    controls[name].rotation_euler.z = math.radians(55.0 * sign)
for name in ("V06_Door_RL", "V06_Door_RR"):
    controls[name].location.y = -0.58
controls["V06_Hood"].rotation_euler.x = math.radians(45.0)
controls["V06_Trunk"].rotation_euler.x = math.radians(-55.0)
bpy.context.view_layer.update()
camera.location = (5.0, 7.0, 3.0)
camera.data.lens = 52.0
look_at(camera, (0.0, 0.0, 1.05))
scene.render.filepath = os.path.join(RENDER_DIR, "V06_MPV_AllOpen.png")
print("V06_STAGE_RENDERING=AllOpen", flush=True)
bpy.ops.render.render(write_still=True)
render_report["AllOpen"] = scene.render.filepath

for name in door_signs:
    controls[name].rotation_euler.z = 0.0
for name in ("V06_Door_RL", "V06_Door_RR"):
    controls[name].location.y = 0.0
controls["V06_Hood"].rotation_euler.x = 0.0
controls["V06_Trunk"].rotation_euler.x = 0.0

for image in bpy.data.images:
    if image.source == "FILE" and image.has_data:
        try:
            image.pack()
        except RuntimeError:
            pass

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT, compress=True)

triangle_counts = {}
for part_name, mesh_obj in part_meshes.items():
    mesh_obj.data.calc_loop_triangles()
    triangle_counts[part_name] = len(mesh_obj.data.loop_triangles)

lod_triangle_counts = {"LOD1": {}, "LOD2": {}}
for collection, suffix in (
    (lod1_collection, "LOD1"),
    (lod2_collection, "LOD2"),
):
    for obj in collection.objects:
        if obj.type != "MESH":
            continue
        obj.data.calc_loop_triangles()
        lod_triangle_counts[suffix][obj.name] = len(obj.data.loop_triangles)

report = {
    "assetId": "V06",
    "status": "BLENDER_WORKFILE_CREATED_LOD_COLLISION_RENDER_PASSED",
    "source": SOURCE,
    "sourceUnits": "meters",
    "sourceRotationZDegrees": 180.0,
    "bounds": {
        "minimum": [round(value, 6) for value in vehicle_minimum],
        "maximum": [round(value, 6) for value in vehicle_maximum],
        "dimensions": [
            round(vehicle_maximum[index] - vehicle_minimum[index], 6)
            for index in range(3)
        ],
    },
    "sourceGroupCounts": {
        group_name: len(objects) for group_name, objects in groups.items()
    },
    "parts": {
        name: {
            "pivot": [
                round(value, 6)
                for value in controls[name].matrix_world.translation
            ],
            "motionType": controls[name].get("motion_type", "static"),
            "triangles": triangle_counts[name],
        }
        for name in part_meshes
    },
    "doorMappings": {
        "door_fl": "boneDoorLF / hinge",
        "door_fr": "boneDoorRF / hinge",
        "door_rl": "boneDoorLR / slider",
        "door_rr": "boneDoorRR / slider",
    },
    "lodTriangles": lod_triangle_counts,
    "collisionObjects": [
        obj.name
        for obj in collision_collection.objects
        if obj.type == "MESH"
    ],
    "renders": render_report,
    "blend": BLEND_OUT,
}
with open(REPORT_OUT, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

print("V06_BUILD_OK=" + BLEND_OUT, flush=True)
print("V06_REPORT_OK=" + REPORT_OUT, flush=True)
