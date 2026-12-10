import json
import math
import pathlib
import re

import bmesh
import bpy
from mathutils import Matrix, Vector


PROJECT = pathlib.Path(
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
)
SOURCE = (
    PROJECT
    / "99_工具"
    / "VehicleSim_A_Source_20261210"
    / "SourceAssets"
    / "V02_SUV"
    / "02_SourceProject"
    / "golf_gti_my25_lights_on.glb"
)
V03_DIR = PROJECT / "02_车辆资产" / "V03_掀背车"
BLEND_OUT = V03_DIR / "02_Blender工程" / "V03_Hatchback.blend"
RENDER_DIR = V03_DIR / "05_渲染" / "最终检查"
REPORT_OUT = V03_DIR / "06_交接资料" / "V03_Blender工作文件检查.json"

PART_NAMES = (
    "V03_Body",
    "V03_Door_FL",
    "V03_Door_FR",
    "V03_Door_RL",
    "V03_Door_RR",
    "V03_Hood",
    "V03_Trunk",
    "V03_SteeringWheel",
    "V03_Wheel_FL",
    "V03_Wheel_FR",
    "V03_Wheel_RL",
    "V03_Wheel_RR",
)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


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


def mesh_vertex_world_bounds(obj):
    points = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    if not points:
        return Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))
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


def make_empty(name, location, collection, parent=None):
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.16
    obj.matrix_world = Matrix.Translation(location)
    if parent:
        obj.parent = parent
        obj.matrix_parent_inverse = parent.matrix_world.inverted()
    return obj


def parent_keep_world(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = world


def duplicate_mesh(source):
    copy = source.copy()
    copy.data = source.data.copy()
    copy.parent = None
    copy.matrix_world = source.matrix_world.copy()
    copy.hide_render = False
    copy.hide_viewport = False
    copy.hide_set(False)
    bpy.context.scene.collection.objects.link(copy)
    return copy


def join_sources(source_meshes, name, pivot, collection, parent):
    if not source_meshes:
        raise RuntimeError(f"No meshes for {name}")
    copies = [duplicate_mesh(source) for source in source_meshes]
    bpy.ops.object.select_all(action="DESELECT")
    for copy in copies:
        copy.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    if len(copies) > 1:
        bpy.ops.object.join()
    joined = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    joined.name = f"{name}_Mesh"
    joined.data.name = f"{joined.name}_Data"
    bpy.context.scene.cursor.location = pivot
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
    link_only(joined, collection)
    control = make_empty(name, pivot, collection, parent)
    parent_keep_world(joined, control)
    return control, joined


def retain_faces_by_world(obj, predicate):
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    remove_faces = [
        face
        for face in mesh.faces
        if not predicate(obj.matrix_world @ face.calc_center_median())
    ]
    if remove_faces:
        bmesh.ops.delete(mesh, geom=remove_faces, context="FACES")
    mesh.to_mesh(obj.data)
    mesh.free()
    obj.data.update()


def delete_faces_by_world(obj, predicate):
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    remove_faces = [
        face
        for face in mesh.faces
        if predicate(obj.matrix_world @ face.calc_center_median())
    ]
    if remove_faces:
        bmesh.ops.delete(mesh, geom=remove_faces, context="FACES")
    mesh.to_mesh(obj.data)
    mesh.free()
    obj.data.update()


def safe_material_name(name):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", name).strip("_")
    return f"V03_{cleaned or 'Material'}"


def make_material(name, color, metallic=0.0, roughness=0.5):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return material


def make_box(name, location, dimensions, collection, parent, material):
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


def look_at(obj, target):
    obj.rotation_euler = (
        Vector(target) - obj.location
    ).to_track_quat("-Z", "Y").to_euler()


reset()
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 32
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.look = "AgX - Medium High Contrast"

export_collection = ensure_collection("V03_EXPORT")
archive_collection = ensure_collection("ZZ_V03_SOURCE_REFERENCE")
collision_collection = ensure_collection("V03_COLLISION")
lod1_collection = ensure_collection("V03_LOD1")
lod2_collection = ensure_collection("V03_LOD2")
preview_collection = ensure_collection("V03_PREVIEW")

bpy.ops.import_scene.gltf(filepath=str(SOURCE))
bpy.context.view_layer.update()
imported_objects = list(scene.objects)
root_objects = [obj for obj in imported_objects if obj.parent is None]
source_meshes = [obj for obj in imported_objects if obj.type == "MESH"]
if not source_meshes:
    raise RuntimeError("No V03 source meshes")

source_min, source_max = world_bounds(source_meshes)
ground_shift = Matrix.Translation(Vector((0.0, 0.0, -source_min.z)))
for root_obj in root_objects:
    root_obj.matrix_world = ground_shift @ root_obj.matrix_world
bpy.context.view_layer.update()

for material in list(bpy.data.materials):
    if material is None or material.name.startswith("V03_"):
        continue
    original_name = material.name
    new_name = safe_material_name(original_name)
    while (
        new_name in bpy.data.materials
        and bpy.data.materials[new_name] != material
    ):
        new_name += "_X"
    material.name = new_name
    material["source_material_name"] = original_name

for image in bpy.data.images:
    if image.source == "FILE" and image.filepath:
        candidate = pathlib.Path(bpy.path.abspath(image.filepath))
        if candidate.exists():
            image.pack()

source_min, source_max = world_bounds(source_meshes)
vehicle_center = (source_min + source_max) * 0.5
root = make_empty(
    "V03_Root",
    Vector((vehicle_center.x, vehicle_center.y, 0.0)),
    export_collection,
)
root["asset_id"] = "V03"
root["display_name"] = "Volkswagen Golf GTI 2025"
root["source_author"] = "3d_molier International"
root["source_license"] = (
    "CGTrader Royalty Free License (no AI) - private course use only"
)
root["source_front_axis"] = "+Y"
root["source_scale_correction"] = 1.0

by_parent = {}
for obj in source_meshes:
    parent_name = obj.parent.name if obj.parent else ""
    by_parent.setdefault(parent_name, []).append(obj)

door_parents = {
    "V03_Door_FL": ("EXT_DOOR_FL", "INT_DOOR_FL"),
    "V03_Door_FR": ("EXT_DOOR_FR", "INT_DOOR_FR"),
    "V03_Door_RL": ("EXT_DOOR_RL", "INT_DOOR_RL"),
    "V03_Door_RR": ("EXT_DOOR_RR", "INT_DOOR_RR"),
}
wheel_parents = {
    "V03_Wheel_FL": ("JEREZ_19_FL",),
    "V03_Wheel_FR": ("JEREZ_19_FR",),
    "V03_Wheel_RL": ("JEREZ_19_RL",),
    "V03_Wheel_RR": ("JEREZ_19_RR",),
}
steering_parents = ("INT_STEERING_WHEEL",)
trunk_parents = ("EXT_TRUNK_LID", "INT_TRUNK_LID", "EXT_TRUNK")

part_controls = {}
part_meshes = {}

for part_name, parents in door_parents.items():
    meshes = [
        obj
        for parent in parents
        for obj in by_parent.get(parent, [])
    ]
    minimum, maximum = world_bounds(meshes)
    center = (minimum + maximum) * 0.5
    side_x = minimum.x if part_name.endswith("_FL") or part_name.endswith("_RL") else maximum.x
    pivot = Vector((side_x, maximum.y, center.z))
    control, mesh_obj = join_sources(
        meshes,
        part_name,
        pivot,
        export_collection,
        root,
    )
    control["pivot_role"] = "hinge"
    control["part_id"] = part_name[4:]
    part_controls[part_name] = control
    part_meshes[part_name] = mesh_obj

for part_name, parents in wheel_parents.items():
    meshes = [
        obj
        for parent in parents
        for obj in by_parent.get(parent, [])
    ]
    minimum, maximum = world_bounds(meshes)
    pivot = (minimum + maximum) * 0.5
    control, mesh_obj = join_sources(
        meshes,
        part_name,
        pivot,
        export_collection,
        root,
    )
    control["pivot_role"] = "wheel_center"
    control["part_id"] = part_name[4:]
    part_controls[part_name] = control
    part_meshes[part_name] = mesh_obj

steering_meshes = [
    obj
    for parent in steering_parents
    for obj in by_parent.get(parent, [])
]
steering_min, steering_max = world_bounds(steering_meshes)
steering_pivot = (steering_min + steering_max) * 0.5
control, mesh_obj = join_sources(
    steering_meshes,
    "V03_SteeringWheel",
    steering_pivot,
    export_collection,
    root,
)
control["pivot_role"] = "rotate"
control["part_id"] = "SteeringWheel"
part_controls["V03_SteeringWheel"] = control
part_meshes["V03_SteeringWheel"] = mesh_obj

trunk_meshes = [
    obj
    for parent in trunk_parents
    for obj in by_parent.get(parent, [])
]
trunk_min, trunk_max = world_bounds(trunk_meshes)
trunk_pivot = Vector(
    (
        (trunk_min.x + trunk_max.x) * 0.5,
        trunk_max.y,
        trunk_max.z,
    )
)
control, mesh_obj = join_sources(
    trunk_meshes,
    "V03_Trunk",
    trunk_pivot,
    export_collection,
    root,
)
control["pivot_role"] = "hinge"
control["part_id"] = "Trunk"
part_controls["V03_Trunk"] = control
part_meshes["V03_Trunk"] = mesh_obj

assigned = set()
for meshes in list(by_parent.values()):
    for obj in meshes:
        if any(obj in group for group in (
            [
                item
                for parent in door_parents
                for item in by_parent.get(parent, [])
            ],
            [
                item
                for parent in wheel_parents
                for item in by_parent.get(parent, [])
            ],
            [
                item
                for parent in steering_parents
                for item in by_parent.get(parent, [])
            ],
            [
                item
                for parent in trunk_parents
                for item in by_parent.get(parent, [])
            ],
        )):
            assigned.add(obj)

body_meshes = [obj for obj in source_meshes if obj not in assigned]
body_pivot = Vector((vehicle_center.x, vehicle_center.y, 0.0))
body_control, body_mesh = join_sources(
    body_meshes,
    "V03_Body",
    body_pivot,
    export_collection,
    root,
)

def point_in_hood(point):
    x, y, z = point
    return abs(x) < 0.86 and 1.22 < y < 2.04 and z > 0.58


hood_copy = duplicate_mesh(body_mesh)
retain_faces_by_world(hood_copy, point_in_hood)
hood_copy.data.calc_loop_triangles()
if len(hood_copy.data.loop_triangles) < 500:
    raise RuntimeError("Hood extraction produced too few faces")

hood_min, hood_max = mesh_vertex_world_bounds(hood_copy)
hood_pivot = Vector(
    (
        (hood_min.x + hood_max.x) * 0.5,
        hood_min.y,
        hood_max.z,
    )
)
bpy.context.scene.cursor.location = hood_pivot
bpy.ops.object.select_all(action="DESELECT")
hood_copy.select_set(True)
bpy.context.view_layer.objects.active = hood_copy
bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
hood_copy.name = "V03_Hood_Mesh"
hood_copy.data.name = "V03_Hood_Mesh_Data"
link_only(hood_copy, export_collection)
hood_control = make_empty(
    "V03_Hood",
    hood_pivot,
    export_collection,
    root,
)
hood_control["pivot_role"] = "hinge"
hood_control["part_id"] = "Hood"
parent_keep_world(hood_copy, hood_control)
delete_faces_by_world(body_mesh, point_in_hood)

body_control["pivot_role"] = "static"
body_control["part_id"] = "Body"
part_controls["V03_Body"] = body_control
part_meshes["V03_Body"] = body_mesh
part_controls["V03_Hood"] = hood_control
part_meshes["V03_Hood"] = hood_copy

for source in imported_objects:
    if source.name in bpy.context.scene.objects:
        link_only(source, archive_collection)
        source.hide_render = True
        source.hide_viewport = True
        source.hide_set(True)

for collection, ratio, suffix in (
    (lod1_collection, 0.35, "LOD1"),
    (lod2_collection, 0.08, "LOD2"),
):
    for part_name, source_mesh in part_meshes.items():
        copy = source_mesh.copy()
        copy.data = source_mesh.data.copy()
        copy.name = f"SM_{part_name}_{suffix}"
        copy.data.name = f"{copy.name}_Data"
        copy.parent = None
        copy.matrix_world = source_mesh.matrix_world.copy()
        copy.hide_render = True
        copy.hide_viewport = True
        collection.objects.link(copy)
        modifier = copy.modifiers.new(
            name=f"{suffix}_Decimate",
            type="DECIMATE",
        )
        modifier.ratio = ratio
        bpy.ops.object.select_all(action="DESELECT")
        copy.select_set(True)
        bpy.context.view_layer.objects.active = copy
        bpy.ops.object.modifier_apply(modifier=modifier.name)

final_min, final_max = world_bounds(list(part_meshes.values()))
vehicle_center = (final_min + final_max) * 0.5
vehicle_dims = final_max - final_min

collision_root = make_empty(
    "V03_Collision",
    Vector((0.0, 0.0, 0.0)),
    collision_collection,
)
collision_material = make_material(
    "V03_CollisionPreview",
    (0.15, 0.55, 0.2, 1.0),
)
collision_specs = (
    (
        "V03_COL_Chassis",
        Vector((vehicle_center.x, vehicle_center.y, 0.48)),
        Vector((vehicle_dims.x * 0.94, vehicle_dims.y * 0.94, 0.68)),
    ),
    (
        "V03_COL_Cabin",
        Vector((vehicle_center.x, vehicle_center.y - 0.10, 1.02)),
        Vector((vehicle_dims.x * 0.82, vehicle_dims.y * 0.45, 0.62)),
    ),
    (
        "V03_COL_Front",
        Vector((vehicle_center.x, final_max.y - 0.30, 0.46)),
        Vector((vehicle_dims.x * 0.90, 0.58, 0.58)),
    ),
    (
        "V03_COL_Rear",
        Vector((vehicle_center.x, final_min.y + 0.30, 0.51)),
        Vector((vehicle_dims.x * 0.92, 0.58, 0.66)),
    ),
)
for name, location, dimensions in collision_specs:
    make_box(
        name,
        location,
        dimensions,
        collision_collection,
        collision_root,
        collision_material,
    )

studio_material = make_material(
    "V03_StudioFloor",
    (0.025, 0.035, 0.045, 1.0),
)
bpy.ops.mesh.primitive_plane_add(
    size=24.0,
    location=(0.0, vehicle_center.y, -0.012),
)
floor = bpy.context.object
floor.name = "V03_StudioFloor"
link_only(floor, preview_collection)
floor.data.materials.append(studio_material)

for name, location, energy, size in (
    ("V03_Key", (-4.5, 4.5, 4.2), 1400.0, 5.0),
    ("V03_Fill", (4.2, 5.0, 3.5), 900.0, 4.0),
    ("V03_Rim", (-2.0, -5.5, 3.3), 1100.0, 3.5),
):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    link_only(light, preview_collection)
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    look_at(light, (0.0, vehicle_center.y, 0.72))

bpy.ops.object.camera_add(location=(0.0, 0.0, 0.0))
camera = bpy.context.object
camera.name = "V03_Preview_Camera"
link_only(camera, preview_collection)
scene.camera = camera

render_views = {
    "Hero": ((4.4, vehicle_center.y + 5.2, 2.7), (0.0, vehicle_center.y, 0.72), 52.0),
    "Front": ((0.0, 7.4, 1.55), (0.0, vehicle_center.y, 0.72), 50.0),
    "Side": ((8.2, vehicle_center.y, 1.55), (0.0, vehicle_center.y, 0.72), 50.0),
    "RearThreeQuarter": ((-4.5, vehicle_center.y - 5.2, 2.6), (0.0, vehicle_center.y, 0.72), 52.0),
}
render_report = {}
RENDER_DIR.mkdir(parents=True, exist_ok=True)
for label, (location, target, lens) in render_views.items():
    camera.location = location
    camera.data.lens = lens
    look_at(camera, target)
    scene.render.filepath = str(
        RENDER_DIR / f"V03_Hatchback_{label}.png"
    )
    bpy.ops.render.render(write_still=True)
    render_report[label] = scene.render.filepath

camera.location = render_views["Hero"][0]
camera.data.lens = render_views["Hero"][2]
look_at(camera, render_views["Hero"][1])

for image in bpy.data.images:
    if image.source == "FILE" and image.filepath:
        candidate = pathlib.Path(bpy.path.abspath(image.filepath))
        if candidate.exists():
            image.pack()

BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT), compress=True)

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
        lod_triangle_counts[suffix][obj.name] = len(
            obj.data.loop_triangles
        )

report = {
    "assetId": "V03",
    "status": "BLENDER_WORKFILE_CREATED",
    "model": "Volkswagen Golf GTI 2025",
    "source": str(SOURCE),
    "sourceScaleCorrection": 1.0,
    "sourceRotationZDegrees": 0.0,
    "root": {
        "name": root.name,
        "location": [round(value, 6) for value in root.location],
    },
    "bounds": {
        "minimum": [round(value, 6) for value in final_min],
        "maximum": [round(value, 6) for value in final_max],
        "dimensions": [
            round(final_max[index] - final_min[index], 6)
            for index in range(3)
        ],
    },
    "parts": {
        name: {
            "control": name,
            "pivot": [
                round(value, 6)
                for value in part_controls[name].matrix_world.translation
            ],
            "triangles": triangle_counts[name],
        }
        for name in part_meshes
    },
    "hoodExtraction": {
        "method": "fused_ext_body_region",
        "predicate": "abs(x)<0.86 and 1.22<y<2.04 and z>0.58",
        "bounds": {
            "minimum": [round(value, 6) for value in hood_min],
            "maximum": [round(value, 6) for value in hood_max],
        },
        "triangles": triangle_counts["V03_Hood"],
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
    "images": sorted(
        image.name for image in bpy.data.images if image.name
    ),
    "renders": render_report,
    "blend": str(BLEND_OUT),
}
REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
REPORT_OUT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print(f"V03_BUILD_OK={BLEND_OUT}")
print(f"V03_REPORT_OK={REPORT_OUT}")
