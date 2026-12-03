import json
import math
import os
import re

import bpy
from mathutils import Matrix, Vector


ROOT_DIR = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
V05_DIR = os.path.join(ROOT_DIR, r"02_车辆资产\V05_跑车")
SOURCE = os.path.join(
    V05_DIR,
    r"01_源模型\V05_Bugatti_Chiron_Original\source"
    r"\Bugatti Chiron Super sports Ske.blend",
)
TEXTURE_DIR = os.path.join(
    V05_DIR, r"01_源模型\V05_Bugatti_Chiron_Original\textures"
)
BLEND_OUT = os.path.join(V05_DIR, r"02_Blender工程\V05_SportsCar.blend")
RENDER_DIR = os.path.join(V05_DIR, r"05_渲染\最终检查")
REPORT_OUT = os.path.join(
    V05_DIR, r"06_交接资料\V05_Blender工作文件检查.json"
)
LENGTH_SCALE = 0.68

for folder in (
    os.path.dirname(BLEND_OUT),
    RENDER_DIR,
    os.path.dirname(REPORT_OUT),
):
    os.makedirs(folder, exist_ok=True)


def ensure_collection(name, parent=None):
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(collection)
    return collection


def link_only(obj, collection):
    for old_collection in list(obj.users_collection):
        old_collection.objects.unlink(obj)
    collection.objects.link(obj)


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


def make_empty(name, location, collection, parent=None):
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.15
    obj.matrix_world = Matrix.Translation(Vector(location))
    if parent:
        parent_keep_world(obj, parent)
    return obj


def parent_keep_world(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = world


def safe_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return cleaned or "Material"


def duplicate_transformed(source, transform):
    copy = source.copy()
    copy.data = source.data.copy()
    copy.parent = None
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
    links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    return material


def look_at(obj, target):
    obj.rotation_euler = (
        Vector(target) - obj.location
    ).to_track_quat("-Z", "Y").to_euler()


bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.look = "Medium High Contrast"

texture_files = {
    item.name.lower(): item.name
    for item in os.scandir(TEXTURE_DIR)
    if item.is_file()
}
linked_images = []
placeholder_images = []
for image in bpy.data.images:
    basename = os.path.basename(image.filepath).lower()
    if basename and basename in texture_files:
        image.filepath = os.path.join(TEXTURE_DIR, texture_files[basename])
        try:
            image.reload()
        except RuntimeError:
            pass
        linked_images.append(image.name)
    elif image.source == "FILE" and image.name != "Render Result":
        lower_name = image.name.lower()
        if "normal" in lower_name or "nrml" in lower_name:
            color = (0.5, 0.5, 1.0, 1.0)
        elif any(token in lower_name for token in ("ao", "opac", "gloss", "ref")):
            color = (1.0, 1.0, 1.0, 1.0)
        else:
            color = (0.08, 0.08, 0.08, 1.0)
        image.source = "GENERATED"
        image.generated_type = "BLANK"
        image.generated_color = color
        placeholder_images.append(image.name)

material_index = 1
for material in sorted(bpy.data.materials, key=lambda item: item.name):
    original_name = material.name
    normalized = re.sub(r"[^A-Za-z0-9_]+", "_", original_name).strip("_")
    final_name = f"V05_{normalized or f'Material_{material_index:03d}'}"
    while bpy.data.materials.get(final_name) not in (None, material):
        final_name += "_X"
    material["source_material_name"] = original_name
    material.name = final_name
    material_index += 1

source_meshes = [
    obj
    for obj in scene.objects
    if obj.type == "MESH" and obj.name not in {"Plane", "_CSB"}
]
if len(source_meshes) != 56:
    raise RuntimeError(f"Expected 56 car meshes, found {len(source_meshes)}")

source_min, source_max = world_bounds(source_meshes)
center_y = (source_min.y + source_max.y) * 0.5
vehicle_transform = (
    Matrix.Translation(Vector((0.0, 0.0, -source_min.z * LENGTH_SCALE)))
    @ Matrix.Scale(LENGTH_SCALE, 4)
    @ Matrix.Rotation(math.pi, 4, "Z")
    @ Matrix.Translation(Vector((0.0, -center_y, 0.0)))
)

export_collection = ensure_collection("V05_EXPORT")
rig_collection = ensure_collection("V05_RIG")
archive_collection = ensure_collection("ZZ_V05_SOURCE_ARCHIVE")
lod1_collection = ensure_collection("V05_LOD1")
lod2_collection = ensure_collection("V05_LOD2")
collision_collection = ensure_collection("V05_COLLISION")
preview_collection = ensure_collection("V05_PREVIEW")

groups = {
    "V05_Door_FL": [
        obj for obj in source_meshes if obj.name.startswith("DoorLF_")
    ],
    "V05_Door_FR": [
        obj for obj in source_meshes if obj.name.startswith("DoorRF_")
    ],
    "V05_Trunk": [
        obj for obj in source_meshes if obj.name.startswith("Trunk_")
    ],
    "V05_SteeringWheel": [
        obj for obj in source_meshes if obj.name.startswith("SteeringWheel_")
    ],
    "V05_Wheel_FL": [
        obj for obj in source_meshes if obj.name == "Wheel_01_LF"
    ],
    "V05_Wheel_FR": [
        obj for obj in source_meshes if obj.name == "Wheel_01_RF"
    ],
    "V05_Wheel_RL": [
        obj for obj in source_meshes if obj.name == "Wheel_01_LR"
    ],
    "V05_Wheel_RR": [
        obj for obj in source_meshes if obj.name == "Wheel_01_RR"
    ],
}
moving_names = {
    obj.name for objects in groups.values() for obj in objects
}
groups["V05_Body"] = [
    obj for obj in source_meshes if obj.name not in moving_names
]

root = make_empty("V05_Root", (0.0, 0.0, 0.0), rig_collection)
root["asset_id"] = "V05"
root["display_name"] = "Bugatti Chiron Sports Car"
root["source_scale_correction"] = LENGTH_SCALE
root["source_front_axis"] = "-Y before 180 degree Z rotation"

transformed_bounds = {}
for group_name, objects in groups.items():
    transformed_points = []
    for source in objects:
        for corner in source.bound_box:
            transformed_points.append(
                vehicle_transform @ source.matrix_world @ Vector(corner)
            )
    transformed_bounds[group_name] = (
        Vector(
            (
                min(point.x for point in transformed_points),
                min(point.y for point in transformed_points),
                min(point.z for point in transformed_points),
            )
        ),
        Vector(
            (
                max(point.x for point in transformed_points),
                max(point.y for point in transformed_points),
                max(point.z for point in transformed_points),
            )
        ),
    )

part_controls = {}
part_meshes = {}

body_pivot = Vector((0.0, 0.0, 0.0))
body_control, body_mesh = join_group(
    groups["V05_Body"],
    "V05_Body",
    body_pivot,
    export_collection,
    root,
    vehicle_transform,
)
part_controls["V05_Body"] = body_control
part_meshes["V05_Body"] = body_mesh

for door_name in ("V05_Door_FL", "V05_Door_FR"):
    minimum, maximum = transformed_bounds[door_name]
    pivot = Vector(
        (
            (minimum.x + maximum.x) * 0.5,
            maximum.y,
            (minimum.z + maximum.z) * 0.5,
        )
    )
    control, mesh_obj = join_group(
        groups[door_name],
        door_name,
        pivot,
        export_collection,
        root,
        vehicle_transform,
    )
    control["pivot_role"] = "front_hinge"
    control["open_axis"] = "Z"
    control["open_min_deg"] = 0.0
    control["open_max_deg"] = 70.0
    part_controls[door_name] = control
    part_meshes[door_name] = mesh_obj

trunk_minimum, trunk_maximum = transformed_bounds["V05_Trunk"]
trunk_pivot = Vector(
    (
        (trunk_minimum.x + trunk_maximum.x) * 0.5,
        trunk_minimum.y,
        trunk_maximum.z,
    )
)
trunk_control, trunk_mesh = join_group(
    groups["V05_Trunk"],
    "V05_Trunk",
    trunk_pivot,
    export_collection,
    root,
    vehicle_transform,
)
trunk_control["pivot_role"] = "rear_hinge"
trunk_control["open_axis"] = "X"
trunk_control["open_min_deg"] = 0.0
trunk_control["open_max_deg"] = 55.0
part_controls["V05_Trunk"] = trunk_control
part_meshes["V05_Trunk"] = trunk_mesh

for wheel_name in (
    "V05_Wheel_FL",
    "V05_Wheel_FR",
    "V05_Wheel_RL",
    "V05_Wheel_RR",
):
    minimum, maximum = transformed_bounds[wheel_name]
    pivot = (minimum + maximum) * 0.5
    control, mesh_obj = join_group(
        groups[wheel_name],
        wheel_name,
        pivot,
        export_collection,
        root,
        vehicle_transform,
    )
    control["pivot_role"] = "wheel_center"
    control["spin_axis"] = "X"
    if wheel_name.startswith("V05_Wheel_F"):
        control["steer_axis"] = "Z"
    part_controls[wheel_name] = control
    part_meshes[wheel_name] = mesh_obj

steering_minimum, steering_maximum = transformed_bounds["V05_SteeringWheel"]
steering_pivot = (steering_minimum + steering_maximum) * 0.5
steering_control, steering_mesh = join_group(
    groups["V05_SteeringWheel"],
    "V05_SteeringWheel",
    steering_pivot,
    export_collection,
    root,
    vehicle_transform,
)
steering_control["pivot_role"] = "steering_wheel_center"
steering_control["rotate_axis"] = "Y"
part_controls["V05_SteeringWheel"] = steering_control
part_meshes["V05_SteeringWheel"] = steering_mesh

for source in list(scene.objects):
    if source in source_meshes or source.type in {"CAMERA", "LIGHT"}:
        if source.name in {"Camera", "Light"}:
            bpy.data.objects.remove(source, do_unlink=True)
            continue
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

vehicle_minimum, vehicle_maximum = world_bounds(list(part_meshes.values()))
vehicle_center = (vehicle_minimum + vehicle_maximum) * 0.5
vehicle_dimensions = vehicle_maximum - vehicle_minimum
collision_root = make_empty(
    "V05_Collision", (0.0, 0.0, 0.0), collision_collection
)
collision_material = make_material(
    "V05_CollisionPreview", (0.2, 0.65, 0.25, 1.0)
)
collision_specs = (
    (
        "V05_COL_Chassis",
        (vehicle_center.x, vehicle_center.y, 0.36),
        (vehicle_dimensions.x * 0.94, vehicle_dimensions.y * 0.82, 0.48),
    ),
    (
        "V05_COL_Cabin",
        (vehicle_center.x, vehicle_center.y - 0.25, 0.78),
        (vehicle_dimensions.x * 0.72, vehicle_dimensions.y * 0.34, 0.48),
    ),
    (
        "V05_COL_Front",
        (vehicle_center.x, vehicle_maximum.y - 0.35, 0.42),
        (vehicle_dimensions.x * 0.88, 0.62, 0.48),
    ),
    (
        "V05_COL_Rear",
        (vehicle_center.x, vehicle_minimum.y + 0.34, 0.46),
        (vehicle_dimensions.x * 0.92, 0.62, 0.52),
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
    "V05_StudioFloor", (0.025, 0.035, 0.045, 1.0)
)
bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -0.01))
floor = bpy.context.object
floor.name = "V05_StudioFloor"
link_only(floor, preview_collection)
floor.data.materials.append(studio_material)

for name, location, energy, size in (
    ("V05_Key", (-4.0, 5.0, 4.0), 1600.0, 5.0),
    ("V05_Fill", (4.0, 4.0, 3.0), 1000.0, 4.0),
    ("V05_Rim", (1.0, -5.0, 3.5), 1400.0, 4.0),
):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    link_only(light, preview_collection)
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    look_at(light, (0.0, 0.0, 0.58))

bpy.ops.object.camera_add(location=(0.0, 0.0, 0.0))
camera = bpy.context.object
camera.name = "V05_Preview_Camera"
link_only(camera, preview_collection)
camera.data.lens = 52.0
scene.camera = camera

render_views = {
    "Hero": ((4.2, 5.2, 2.2), (0.0, 0.1, 0.58), 54.0),
    "Front": ((0.0, 7.2, 1.4), (0.0, 0.0, 0.58), 50.0),
    "Side": ((7.5, 0.0, 1.35), (0.0, 0.0, 0.58), 52.0),
    "RearThreeQuarter": ((-4.2, -5.2, 2.1), (0.0, 0.0, 0.58), 54.0),
}
render_report = {}
for label, (location, target, lens) in render_views.items():
    camera.location = location
    camera.data.lens = lens
    look_at(camera, target)
    path = os.path.join(RENDER_DIR, f"V05_SportsCar_{label}.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    render_report[label] = path

pose_views = {
    "DoorsOpen": (
        (4.2, 5.2, 2.2),
        (0.0, 0.1, 0.58),
        54.0,
        {
            "V05_Door_FL": ("Z", -60.0),
            "V05_Door_FR": ("Z", 60.0),
        },
    ),
    "TrunkOpen": (
        (-4.2, -5.2, 2.1),
        (0.0, 0.0, 0.7),
        54.0,
        {
            "V05_Trunk": ("X", 55.0),
        },
    ),
}
for label, (location, target, lens, poses) in pose_views.items():
    for part_name, (axis, degrees) in poses.items():
        control = part_controls[part_name]
        control.rotation_mode = "XYZ"
        axis_index = {"X": 0, "Y": 1, "Z": 2}[axis]
        control.rotation_euler[axis_index] = math.radians(degrees)
    camera.location = location
    camera.data.lens = lens
    look_at(camera, target)
    bpy.context.view_layer.update()
    path = os.path.join(RENDER_DIR, f"V05_SportsCar_{label}.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    render_report[label] = path
    for part_name, (axis, _) in poses.items():
        control = part_controls[part_name]
        axis_index = {"X": 0, "Y": 1, "Z": 2}[axis]
        control.rotation_euler[axis_index] = 0.0

camera.location = render_views["Hero"][0]
camera.data.lens = render_views["Hero"][2]
look_at(camera, render_views["Hero"][1])

for image in bpy.data.images:
    if image.source == "FILE" and image.has_data:
        try:
            image.pack()
        except RuntimeError:
            pass
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT, compress=True)

final_minimum, final_maximum = world_bounds(list(part_meshes.values()))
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
    "assetId": "V05",
    "status": "BLENDER_WORKFILE_CREATED_LOD_COLLISION_RENDER_PASSED",
    "source": SOURCE,
    "sourceScaleCorrection": LENGTH_SCALE,
    "sourceRotationZDegrees": 180.0,
    "bounds": {
        "minimum": [round(value, 6) for value in final_minimum],
        "maximum": [round(value, 6) for value in final_maximum],
        "dimensions": [
            round(final_maximum[index] - final_minimum[index], 6)
            for index in range(3)
        ],
    },
    "parts": {
        name: {
            "pivot": [
                round(value, 6)
                for value in part_controls[name].matrix_world.translation
            ],
            "triangles": triangle_counts[name],
        }
        for name in part_meshes
    },
    "notApplicable": {
        "hood": "Mid-engine source has no removable hood geometry; it remains static in Body.",
        "door_rl": "The coupe source has two doors.",
        "door_rr": "The coupe source has two doors.",
    },
    "lodTriangles": lod_triangle_counts,
    "collisionObjects": [
        obj.name
        for obj in collision_collection.objects
        if obj.type == "MESH"
    ],
    "materials": sorted(
        material.name
        for material in bpy.data.materials
        if material is not None
    ),
    "linkedImages": sorted(linked_images),
    "placeholderImages": sorted(placeholder_images),
    "renders": render_report,
    "blend": BLEND_OUT,
}
with open(REPORT_OUT, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

print("V05_BUILD_OK=" + BLEND_OUT)
print("V05_REPORT_OK=" + REPORT_OUT)
