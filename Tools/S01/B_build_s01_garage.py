import json
import math
import pathlib

import bpy
from mathutils import Matrix, Vector


PROJECT = pathlib.Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
SOURCE = (
    PROJECT
    / "99_工具"
    / "VehicleSim_A_Source_20261210"
    / "SourceAssets"
    / "S01_Garage"
    / "02_SourceProject"
    / "untitled.blend"
)
S01_DIR = PROJECT / "03_场景资产" / "S01_地下车库"
BLEND_OUT = S01_DIR / "02_Blender工程" / "S01_Garage.blend"
EXPORT_DIR = S01_DIR / "04_导出"
RENDER_DIR = S01_DIR / "05_渲染"
REPORT_OUT = S01_DIR / "07_交接资料" / "S01_Blender场景检查.json"

EXCLUDED_COLLECTIONS = ("Door classic", "Muscle car", "Muscle car_hidden")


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


def look_at(obj, target):
    obj.rotation_euler = (
        Vector(target) - obj.location
    ).to_track_quat("-Z", "Y").to_euler()


def make_material(name, color, metallic=0.0, roughness=0.5):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return material


def make_box(name, location, dimensions, collection, material):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    link_only(obj, collection)
    obj.data.materials.append(material)
    obj.hide_render = True
    return obj


def rotate_to_unreal(obj):
    pivot = obj.matrix_world.translation.copy()
    obj.matrix_world = (
        Matrix.Translation(pivot)
        @ Matrix.Rotation(-math.pi * 0.5, 4, "Z")
        @ Matrix.Translation(-pivot)
    ) @ obj.matrix_world
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(
        location=False,
        rotation=True,
        scale=False,
    )


def export_mesh(obj, path):
    copy = obj.copy()
    copy.data = obj.data.copy()
    copy.parent = None
    copy.matrix_world = obj.matrix_world.copy()
    copy.hide_render = False
    copy.hide_viewport = False
    bpy.context.scene.collection.objects.link(copy)
    rotate_to_unreal(copy)
    copy.location = (0.0, 0.0, 0.0)
    copy.scale = (100.0, 100.0, 100.0)
    bpy.ops.object.select_all(action="DESELECT")
    copy.select_set(True)
    bpy.context.view_layer.objects.active = copy
    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True,
    )
    bpy.ops.export_scene.fbx(
        filepath=str(path),
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Z",
        axis_up="Y",
        bake_anim=False,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        use_tspace=True,
        add_leaf_bones=False,
        path_mode="AUTO",
    )
    copy.data.calc_loop_triangles()
    result = {
        "vertices": len(copy.data.vertices),
        "triangles": len(copy.data.loop_triangles),
        "materials": len(copy.data.materials),
    }
    bpy.data.objects.remove(copy, do_unlink=True)
    return result


bpy.ops.wm.open_mainfile(filepath=str(SOURCE))

for collection_name in EXCLUDED_COLLECTIONS:
    collection = bpy.data.collections.get(collection_name)
    if collection is None:
        continue
    for obj in list(collection.all_objects):
        if obj.name in bpy.context.scene.objects:
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(collection)

for obj in list(bpy.context.scene.objects):
    if obj.type == "MESH":
        obj["source_name"] = obj.name
        obj.matrix_world = Matrix.Scale(0.1, 4) @ obj.matrix_world
bpy.context.view_layer.update()

garage_meshes = [
    obj
    for obj in bpy.context.scene.objects
    if obj.type == "MESH" and obj.visible_get()
]
minimum, maximum = world_bounds(garage_meshes)
center = (minimum + maximum) * 0.5
translation = Vector((-center.x, -center.y, -minimum.z))
for obj in garage_meshes:
    obj.matrix_world = Matrix.Translation(translation) @ obj.matrix_world
bpy.context.view_layer.update()

for image in bpy.data.images:
    if image.source == "FILE" and image.filepath:
        candidate = pathlib.Path(bpy.path.abspath(image.filepath))
        if candidate.exists():
            image.pack()

export_collection = ensure_collection("S01_EXPORT")
collision_collection = ensure_collection("S01_COLLISION")
preview_collection = ensure_collection("S01_PREVIEW")

bpy.ops.object.select_all(action="DESELECT")
for obj in garage_meshes:
    obj.select_set(True)
bpy.context.view_layer.objects.active = garage_meshes[0]
bpy.ops.object.join()
visual = bpy.context.object
visual.name = "SM_S01_Garage"
visual.data.name = "SM_S01_Garage_Data"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
link_only(visual, export_collection)
bpy.context.scene.cursor.location = (0.0, 0.0, 0.0)
bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")

minimum, maximum = world_bounds([visual])
dimensions = maximum - minimum
half_x = dimensions.x * 0.5
half_y = dimensions.y * 0.5
height = dimensions.z

collision_material = make_material(
    "S01_CollisionPreview",
    (0.12, 0.50, 0.18, 1.0),
)
make_box(
    "S01_COL_Floor",
    (0.0, 0.0, -0.10),
    (dimensions.x, dimensions.y, 0.20),
    collision_collection,
    collision_material,
)
make_box(
    "S01_COL_Wall_Back",
    (0.0, -half_y + 0.10, height * 0.50),
    (dimensions.x, 0.20, height),
    collision_collection,
    collision_material,
)
make_box(
    "S01_COL_Wall_Left",
    (-half_x + 0.10, 0.0, height * 0.50),
    (0.20, dimensions.y, height),
    collision_collection,
    collision_material,
)
make_box(
    "S01_COL_Wall_Right",
    (half_x - 0.10, 0.0, height * 0.50),
    (0.20, dimensions.y, height),
    collision_collection,
    collision_material,
)
front_segment_width = max(1.0, (dimensions.x - 4.0) * 0.5)
make_box(
    "S01_COL_Wall_Front_Left",
    (-half_x + front_segment_width * 0.5, half_y - 0.10, height * 0.50),
    (front_segment_width, 0.20, height),
    collision_collection,
    collision_material,
)
make_box(
    "S01_COL_Wall_Front_Right",
    (half_x - front_segment_width * 0.5, half_y - 0.10, height * 0.50),
    (front_segment_width, 0.20, height),
    collision_collection,
    collision_material,
)

studio_material = make_material(
    "S01_PreviewFloorMaterial",
    (0.03, 0.035, 0.04, 1.0),
)
bpy.ops.mesh.primitive_plane_add(
    size=max(dimensions.x, dimensions.y) * 1.5,
    location=(0.0, 0.0, -0.12),
)
preview_floor = bpy.context.object
preview_floor.name = "S01_PreviewFloor"
link_only(preview_floor, preview_collection)
preview_floor.data.materials.append(studio_material)

for name, location, energy, size in (
    ("S01_Key", (-5.0, 4.0, 5.0), 1200.0, 4.0),
    ("S01_Fill", (5.0, -3.0, 4.0), 800.0, 3.5),
    ("S01_Rim", (0.0, 6.0, 3.8), 900.0, 3.0),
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
camera.name = "S01_Preview_Camera"
link_only(camera, preview_collection)
bpy.context.scene.camera = camera

views = {
    "Overview": ((0.0, 3.2, 2.00), (0.0, -5.5, 0.90), 30.0),
    "Front": ((0.0, 0.8, 1.55), (0.0, -6.0, 0.95), 24.0),
    "Side": ((-3.5, 0.5, 1.60), (0.0, -6.0, 0.95), 30.0),
    "Reverse": ((3.5, 0.5, 1.60), (0.0, -6.0, 0.95), 30.0),
    "CollisionTest": ((2.0, 0.8, 1.55), (-1.0, -6.0, 0.55), 30.0),
}

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 32
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.look = "Medium High Contrast"
RENDER_DIR.mkdir(parents=True, exist_ok=True)
render_report = {}
for label, (location, target, lens) in views.items():
    camera.location = location
    camera.data.lens = lens
    look_at(camera, target)
    scene.render.filepath = str(RENDER_DIR / f"S01_Garage_{label}.png")
    bpy.ops.render.render(write_still=True)
    render_report[label] = scene.render.filepath

camera.location = views["Overview"][0]
camera.data.lens = views["Overview"][2]
look_at(camera, views["Overview"][1])

BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT), compress=True)

collision_objects = [
    obj
    for obj in collision_collection.objects
    if obj.type == "MESH"
]
collision_object_names = [obj.name for obj in collision_objects]
bpy.ops.object.select_all(action="DESELECT")
for obj in collision_objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = collision_objects[0]
bpy.ops.object.join()
collision_joined = bpy.context.object
collision_joined.name = "SM_S01_Collision"
collision_joined.data.name = "SM_S01_Collision_Data"

EXPORT_DIR.mkdir(parents=True, exist_ok=True)
visual_metrics = export_mesh(
    visual,
    EXPORT_DIR / "SM_S01_Garage.fbx",
)
collision_metrics = export_mesh(
    collision_joined,
    EXPORT_DIR / "SM_S01_Collision.fbx",
)

report = {
    "assetId": "S01",
    "sceneType": "Garage",
    "status": "BLENDER_SCENE_CREATED",
    "source": str(SOURCE),
    "sourceScaleCorrection": 0.1,
    "excludedCollections": list(EXCLUDED_COLLECTIONS),
    "dimensionsM": [round(value, 6) for value in dimensions],
    "visual": visual_metrics,
    "collision": collision_metrics,
    "collisionObjects": collision_object_names,
    "spawnPoints": [
        [-2.0, 0.0, 0.10],
        [2.0, 0.0, 0.10],
    ],
    "cameraViews": views,
    "renders": render_report,
    "materials": sorted(
        material.name
        for material in visual.data.materials
        if material is not None
    ),
    "blend": str(BLEND_OUT),
}
REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
REPORT_OUT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print(f"S01_BUILD_OK={BLEND_OUT}")
print(f"S01_REPORT_OK={REPORT_OUT}")
