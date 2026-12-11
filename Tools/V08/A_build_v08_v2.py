import json
import math
import os
import pathlib
import re

import bmesh
import bpy
from mathutils import Matrix, Vector


PROJECT_DIR = pathlib.Path(__file__).resolve().parents[2]
V08_DIR = PROJECT_DIR / "Docs" / "V08" / "A_Remesh_2026-12-11"
SOURCE = (
    PROJECT_DIR
    / "SourceAssets"
    / "V08_HondaFit_Hybrid_2020"
    / "02_Extracted"
    / "InnerSource"
    / "FinalModel"
    / "FINAL_MODEL_1.fbx"
)
BLEND_OUT = V08_DIR / "V08_CompactCar_A_Remesh.blend"
RENDER_DIR = V08_DIR / "Renders"
REPORT_OUT = V08_DIR / "V08_Remesh_Build.json"

PART_NAMES = (
    "V08_Body",
    "V08_Door_FL",
    "V08_Door_FR",
    "V08_Door_RL",
    "V08_Door_RR",
    "V08_Hood",
    "V08_Trunk",
    "V08_SteeringWheel",
    "V08_Wheel_FL",
    "V08_Wheel_FR",
    "V08_Wheel_RL",
    "V08_Wheel_RR",
)

ORIGINAL_PIVOTS = {
    "V08_Body": Vector((0.000519, -2.026482, 0.0)),
    "V08_Door_FL": Vector((-0.768799, -1.050982, 0.927942)),
    "V08_Door_FR": Vector((0.769259, -1.050026, 0.927942)),
    "V08_Door_RL": Vector((-0.704476, -2.350064, 0.927024)),
    "V08_Door_RR": Vector((0.705212, -2.350064, 0.927024)),
    "V08_Hood": Vector((0.000519, -1.279926, 1.222111)),
    "V08_Trunk": Vector((0.000336, -3.350239, 1.449890)),
    "V08_SteeringWheel": Vector((-0.34, -1.44, 1.02)),
    "V08_Wheel_FL": Vector((-0.763586, -0.818080, 0.307749)),
    "V08_Wheel_FR": Vector((0.764624, -0.818080, 0.307749)),
    "V08_Wheel_RL": Vector((-0.763803, -3.382555, 0.307748)),
    "V08_Wheel_RR": Vector((0.764841, -3.382556, 0.307748)),
}


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.materials,
        bpy.data.images,
        bpy.data.cameras,
        bpy.data.lights,
    ):
        for datablock in list(datablocks):
            if datablock.users == 0:
                datablocks.remove(datablock)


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


def descendants(obj):
    result = {obj}
    stack = list(obj.children)
    while stack:
        current = stack.pop()
        result.add(current)
        stack.extend(current.children)
    return result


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
    obj.empty_display_size = 0.18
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
    copy.hide_set(False)
    bpy.context.scene.collection.objects.link(copy)
    return copy


def join_meshes(source_meshes, name, pivot, collection, parent):
    if not source_meshes:
        raise RuntimeError(f"No meshes for {name}")
    copies = [duplicate_mesh(source) for source in source_meshes]
    bpy.ops.object.select_all(action="DESELECT")
    for copy in copies:
        copy.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.name = f"{name}_Mesh"
    obj.data.name = f"{obj.name}_Data"
    bpy.context.scene.cursor.location = pivot
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
    link_only(obj, collection)
    control = make_empty(name, pivot, collection, parent)
    parent_keep_world(obj, control)
    return control, obj


def select_faces_by_world(obj, predicate, invert=False):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for polygon in obj.data.polygons:
        polygon.select = bool(predicate(obj.matrix_world @ polygon.center))
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    if invert:
        bpy.ops.mesh.select_all(action="INVERT")
    bpy.ops.object.mode_set(mode="OBJECT")


def delete_selected_faces(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.mesh.delete(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")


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


def split_regions_at_exact_planes(obj):
    """Split every region boundary so no face crosses a door/cover cut."""
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    planes = (
        ((0.55, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ((-0.55, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ((0.95, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ((-0.95, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ((0.0, -1.05, 0.0), (0.0, 1.0, 0.0)),
        ((0.0, -2.35, 0.0), (0.0, 1.0, 0.0)),
        ((0.0, -3.40, 0.0), (0.0, 1.0, 0.0)),
        ((0.0, -1.28, 0.0), (0.0, 1.0, 0.0)),
        ((0.0, -0.22, 0.0), (0.0, 1.0, 0.0)),
        ((0.0, -4.02, 0.0), (0.0, 1.0, 0.0)),
        ((0.0, -3.35, 0.0), (0.0, 1.0, 0.0)),
        ((0.0, 0.0, 0.35), (0.0, 0.0, 1.0)),
        ((0.0, 0.0, 0.68), (0.0, 0.0, 1.0)),
        ((0.0, 0.0, 1.30), (0.0, 0.0, 1.0)),
        ((0.0, 0.0, 1.45), (0.0, 0.0, 1.0)),
        ((0.0, 0.0, 1.55), (0.0, 0.0, 1.0)),
    )
    for origin, normal in planes:
        geometry = list(mesh.verts) + list(mesh.edges) + list(mesh.faces)
        bmesh.ops.bisect_plane(
            mesh,
            geom=geometry,
            dist=1.0e-6,
            plane_co=Vector(origin),
            plane_no=Vector(normal),
            clear_inner=False,
            clear_outer=False,
        )
    mesh.to_mesh(obj.data)
    mesh.free()
    obj.data.update()


def extract_region(source, name, predicate, pivot, collection, parent):
    copy = duplicate_mesh(source)
    retain_faces_by_world(copy, predicate)
    copy.name = f"{name}_Mesh"
    copy.data.name = f"{copy.name}_Data"
    bpy.context.scene.cursor.location = pivot
    bpy.ops.object.select_all(action="DESELECT")
    copy.select_set(True)
    bpy.context.view_layer.objects.active = copy
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
    link_only(copy, collection)
    control = make_empty(name, pivot, collection, parent)
    parent_keep_world(copy, control)
    return control, copy


def safe_material_name(name):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", name).strip("_")
    return f"V08_{cleaned or 'Material'}"


def make_material(name, color, metallic=0.0, roughness=0.5):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return material


def look_at(obj, target):
    obj.rotation_euler = (
        Vector(target) - obj.location
    ).to_track_quat("-Z", "Y").to_euler()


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


def point_in_door_front(point):
    x, y, z = point
    return (
        abs(x) > 0.55
        and -2.35 < y < -1.05
        and 0.35 < z < 1.55
    )


def point_in_door_rear(point):
    x, y, z = point
    return (
        abs(x) > 0.55
        and -3.40 < y < -2.35
        and 0.35 < z < 1.55
    )


def point_in_hood(point):
    x, y, z = point
    return abs(x) < 0.95 and -1.28 < y < -0.22 and 0.68 < z < 1.30


def point_in_trunk(point):
    x, y, z = point
    return abs(x) < 0.95 and -4.02 < y < -3.35 and 0.68 < z < 1.45


def classify_point(point):
    x, y, z = point
    if point_in_door_front(point):
        return "V08_Door_FL" if x < 0 else "V08_Door_FR"
    if point_in_door_rear(point):
        return "V08_Door_RL" if x < 0 else "V08_Door_RR"
    if point_in_hood(point):
        return "V08_Hood"
    if point_in_trunk(point):
        return "V08_Trunk"
    return "V08_Body"


clear_scene()
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 16
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.look = "AgX - Medium High Contrast"

export_collection = ensure_collection("V08_EXPORT")
archive_collection = ensure_collection("ZZ_V08_SOURCE_REFERENCE")
collision_collection = ensure_collection("V08_COLLISION")
lod1_collection = ensure_collection("V08_LOD1")
lod2_collection = ensure_collection("V08_LOD2")
preview_collection = ensure_collection("V08_PREVIEW")

bpy.ops.import_scene.fbx(filepath=str(SOURCE), use_custom_normals=True)
bpy.context.view_layer.update()
imported_objects = list(scene.objects)
root_sources = [obj for obj in imported_objects if obj.parent is None]
if not root_sources:
    raise RuntimeError("No root source objects")

transform = Matrix.Scale(40.0, 4) @ Matrix.Rotation(math.pi, 4, "Z")
for root_source in root_sources:
    root_source.matrix_world = transform @ root_source.matrix_world
bpy.context.view_layer.update()

all_source_meshes = [obj for obj in imported_objects if obj.type == "MESH"]
source_min, source_max = world_bounds(all_source_meshes)
ground_shift = Matrix.Translation(Vector((0.0, 0.0, -source_min.z)))
for root_source in root_sources:
    root_source.matrix_world = ground_shift @ root_source.matrix_world
bpy.context.view_layer.update()
source_min, source_max = world_bounds(all_source_meshes)
vehicle_center = (source_min + source_max) * 0.5

wheel_roots = {
    name: bpy.data.objects[name]
    for name in (
        "Toyota_Hubcap1",
        "Toyota_Hubcap2",
        "Toyota_Hubcap3",
        "Toyota_Hubcap4",
    )
}
wheel_objects = set()
for root in wheel_roots.values():
    wheel_objects.update(descendants(root))

wheel_extras = {name: [] for name in wheel_roots}
for source in all_source_meshes:
    if source in wheel_objects:
        continue
    material_names = {
        slot.material.name.lower()
        for slot in source.material_slots
        if slot.material is not None
    }
    if not any("tire" in name or "tyre" in name for name in material_names):
        continue
    source_min, source_max = world_bounds([source])
    source_center = (source_min + source_max) * 0.5
    nearest_name = None
    nearest_distance = math.inf
    for name, root in wheel_roots.items():
        meshes = [
            obj for obj in descendants(root) if obj.type == "MESH"
        ]
        minimum, maximum = world_bounds(meshes)
        center = (minimum + maximum) * 0.5
        distance = (center - source_center).length
        if distance < nearest_distance:
            nearest_name = name
            nearest_distance = distance
    wheel_extras[nearest_name].append(source)
    wheel_objects.add(source)

body_sources = [
    obj for obj in all_source_meshes if obj not in wheel_objects
]
if not body_sources:
    raise RuntimeError("No body meshes")

for material in list(bpy.data.materials):
    if material is None or material.name.startswith("V08_"):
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

root = make_empty(
    "V08_Root",
    ORIGINAL_PIVOTS["V08_Body"],
    export_collection,
)
root["asset_id"] = "V08"
root["display_name"] = "2020 Honda Fit Hybrid"
root["source_scale_correction"] = 40.0
root["source_front_axis"] = "-Y before 180 degree Z rotation"
root["source_author"] = "Nieve5677"
root["source_license"] = "CC Attribution"

body_copy = duplicate_mesh(body_sources[0])
bpy.ops.object.select_all(action="DESELECT")
body_copy.select_set(True)
for source in body_sources[1:]:
    copy = duplicate_mesh(source)
    copy.select_set(True)
bpy.context.view_layer.objects.active = body_copy
bpy.ops.object.join()
body_joined = bpy.context.object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
split_regions_at_exact_planes(body_joined)

region_predicates = {
    "V08_Door_FL": lambda p: point_in_door_front(p) and p.x < 0,
    "V08_Door_FR": lambda p: point_in_door_front(p) and p.x > 0,
    "V08_Door_RL": lambda p: point_in_door_rear(p) and p.x < 0,
    "V08_Door_RR": lambda p: point_in_door_rear(p) and p.x > 0,
    "V08_Hood": point_in_hood,
    "V08_Trunk": point_in_trunk,
}

part_controls = {}
part_meshes = {}
region_face_counts = {}

for part_name, predicate in region_predicates.items():
    faces = [
        polygon
        for polygon in body_joined.data.polygons
        if predicate(body_joined.matrix_world @ polygon.center)
    ]
    if not faces:
        raise RuntimeError(f"Region produced no faces: {part_name}")
    bounds_min = Vector((math.inf, math.inf, math.inf))
    bounds_max = Vector((-math.inf, -math.inf, -math.inf))
    for polygon in faces:
        point = body_joined.matrix_world @ polygon.center
        for axis in range(3):
            bounds_min[axis] = min(bounds_min[axis], point[axis])
            bounds_max[axis] = max(bounds_max[axis], point[axis])
    pivot = ORIGINAL_PIVOTS[part_name]
    control, mesh_obj = extract_region(
        body_joined,
        part_name,
        predicate,
        pivot,
        export_collection,
        root,
    )
    control["pivot_role"] = "hinge"
    part_controls[part_name] = control
    part_meshes[part_name] = mesh_obj
    region_face_counts[part_name] = len(faces)

delete_faces_by_world(
    body_joined,
    lambda point: classify_point(point) != "V08_Body",
)
body_joined.name = "V08_Body_Mesh"
body_joined.data.name = "V08_Body_Mesh_Data"
bpy.context.scene.cursor.location = root.matrix_world.translation
bpy.ops.object.select_all(action="DESELECT")
body_joined.select_set(True)
bpy.context.view_layer.objects.active = body_joined
bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
link_only(body_joined, export_collection)
body_control = make_empty(
    "V08_Body",
    root.matrix_world.translation,
    export_collection,
    root,
)
parent_keep_world(body_joined, body_control)
part_controls["V08_Body"] = body_control
part_meshes["V08_Body"] = body_joined

wheel_records = []
for original_name, wheel_root in wheel_roots.items():
    wheel_meshes = [
        obj for obj in descendants(wheel_root) if obj.type == "MESH"
    ]
    wheel_meshes.extend(wheel_extras[original_name])
    bounds_min, bounds_max = world_bounds(wheel_meshes)
    center = (bounds_min + bounds_max) * 0.5
    if center.y > vehicle_center.y:
        axle = "F"
    else:
        axle = "R"
    side = "L" if center.x < 0 else "R"
    part_name = f"V08_Wheel_{axle}{side}"
    center = ORIGINAL_PIVOTS[part_name]
    control, mesh_obj = join_meshes(
        wheel_meshes,
        part_name,
        center,
        export_collection,
        root,
    )
    control["pivot_role"] = "wheel_center"
    part_controls[part_name] = control
    part_meshes[part_name] = mesh_obj
    wheel_records.append(
        {
            "sourceRoot": original_name,
            "part": part_name,
            "pivot": [round(value, 6) for value in center],
        }
    )

# A small programmatic steering wheel keeps the shared 12-part Blueprint
# contract when the source cabinet is not a separately identifiable mesh.
interior_material = make_material(
    "V08_Interior",
    (0.035, 0.028, 0.024, 1.0),
    metallic=0.0,
    roughness=0.55,
)
chrome_material = make_material(
    "V08_Chrome",
    (0.28, 0.30, 0.34, 1.0),
    metallic=1.0,
    roughness=0.25,
)
steering_location = Vector((-0.34, -1.44, 1.02))
bpy.ops.mesh.primitive_torus_add(
    major_radius=0.18,
    minor_radius=0.025,
    location=steering_location,
    rotation=(math.pi * 0.5, 0.0, 0.0),
)
steering_ring = bpy.context.object
bpy.ops.mesh.primitive_cylinder_add(
    radius=0.055,
    depth=0.035,
    location=steering_location,
    rotation=(math.pi * 0.5, 0.0, 0.0),
)
steering_hub = bpy.context.object
bpy.ops.object.select_all(action="DESELECT")
steering_ring.select_set(True)
steering_hub.select_set(True)
bpy.context.view_layer.objects.active = steering_ring
bpy.ops.object.join()
steering_mesh = bpy.context.object
steering_mesh.name = "V08_SteeringWheel_Mesh"
steering_mesh.data.name = "V08_SteeringWheel_Mesh_Data"
steering_mesh.data.materials.append(interior_material)
steering_mesh.data.materials.append(chrome_material)
bpy.context.scene.cursor.location = steering_location
bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
link_only(steering_mesh, export_collection)
steering_control = make_empty(
    "V08_SteeringWheel",
    steering_location,
    export_collection,
    root,
)
parent_keep_world(steering_mesh, steering_control)
steering_control["placeholder"] = True
steering_control["source_part_missing"] = True
part_controls["V08_SteeringWheel"] = steering_control
part_meshes["V08_SteeringWheel"] = steering_mesh

for source in imported_objects:
    if source.name in bpy.context.scene.objects:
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
        copy.hide_viewport = True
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
    "V08_Collision",
    Vector((0.0, 0.0, 0.0)),
    collision_collection,
)
collision_material = make_material(
    "V08_CollisionPreview",
    (0.15, 0.55, 0.2, 1.0),
)
collision_specs = (
    (
        "V08_COL_Chassis",
        Vector((vehicle_center.x, vehicle_center.y, 0.50)),
        Vector((vehicle_dims.x * 0.93, vehicle_dims.y * 0.94, 0.70)),
    ),
    (
        "V08_COL_Cabin",
        Vector((vehicle_center.x, vehicle_center.y + 0.20, 1.02)),
        Vector((vehicle_dims.x * 0.80, vehicle_dims.y * 0.43, 0.62)),
    ),
    (
        "V08_COL_Front",
        Vector((vehicle_center.x, final_max.y - 0.32, 0.45)),
        Vector((vehicle_dims.x * 0.90, 0.60, 0.60)),
    ),
    (
        "V08_COL_Rear",
        Vector((vehicle_center.x, final_min.y + 0.32, 0.53)),
        Vector((vehicle_dims.x * 0.91, 0.60, 0.70)),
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
    "V08_StudioFloor",
    (0.025, 0.035, 0.045, 1.0),
)
bpy.ops.mesh.primitive_plane_add(
    size=30.0,
    location=(0.0, vehicle_center.y, -0.01),
)
floor = bpy.context.object
floor.name = "V08_StudioFloor"
link_only(floor, preview_collection)
floor.data.materials.append(studio_material)

for name, location, energy, size in (
    ("V08_Key", (-4.5, 4.5, 4.0), 1300.0, 5.0),
    ("V08_Fill", (4.0, 5.0, 3.3), 900.0, 4.0),
    ("V08_Rim", (-2.0, -5.0, 3.2), 1000.0, 3.5),
):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    link_only(light, preview_collection)
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    look_at(light, (0.0, vehicle_center.y, 0.7))

bpy.ops.object.camera_add(location=(0.0, 0.0, 0.0))
camera = bpy.context.object
camera.name = "V08_Preview_Camera"
link_only(camera, preview_collection)
scene.camera = camera

render_views = {
    "Hero": (
        (4.3, vehicle_center.y + 5.0, 2.6),
        (0.0, vehicle_center.y, 0.72),
        52.0,
    ),
    "Front": (
        (0.0, 7.4, 1.55),
        (0.0, vehicle_center.y, 0.72),
        50.0,
    ),
    "Side": (
        (8.0, vehicle_center.y, 1.55),
        (0.0, vehicle_center.y, 0.72),
        50.0,
    ),
    "RearThreeQuarter": (
        (-4.4, vehicle_center.y - 5.0, 2.5),
        (0.0, vehicle_center.y, 0.72),
        52.0,
    ),
}
render_report = {}
RENDER_DIR.mkdir(parents=True, exist_ok=True)
for label, (location, target, lens) in render_views.items():
    camera.location = location
    camera.data.lens = lens
    look_at(camera, target)
    scene.render.filepath = str(
        RENDER_DIR / f"V08_CompactCar_{label}.png"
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
    "assetId": "V08",
    "status": "BLENDER_WORKFILE_CREATED",
    "model": "2020 Honda Fit Hybrid",
    "source": str(SOURCE),
    "sourceScaleCorrection": 40.0,
    "sourceRotationZDegrees": 180.0,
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
    "regionFaceCounts": region_face_counts,
    "wheelSources": wheel_records,
    "steeringWheel": {
        "control": "V08_SteeringWheel",
        "placeholder": True,
        "sourcePartMissing": True,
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
print(f"V08_BUILD_OK={BLEND_OUT}")
print(f"V08_REPORT_OK={REPORT_OUT}")
