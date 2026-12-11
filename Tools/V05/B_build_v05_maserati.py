import json
import math
import re
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


PROJECT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
V05_DIR = PROJECT / "02_车辆资产" / "V05_跑车"
SOURCE_DIR = (
    V05_DIR
    / "01_源模型"
    / "V05_Maserati_Quattroporte_M139_2026-12-11"
)
SOURCE_OBJ = SOURCE_DIR / "V05_Maserati.obj"
FALLBACK_GLB = SOURCE_DIR / "V05_Maserati_fallback.glb"
BLEND_OUT = V05_DIR / "02_Blender工程" / "V05_SportsCar_2026-12-11.blend"
RENDER_DIR = V05_DIR / "05_渲染" / "最终检查"
HANDOFF_DIR = V05_DIR / "06_交接资料"
MATERIAL_REPORT = HANDOFF_DIR / "V05_MaterialProperties.json"
SLOT_REPORT = HANDOFF_DIR / "V05_MaterialSlots.json"
BUILD_REPORT = HANDOFF_DIR / "V05_Blender工作文件检查.json"

PART_NAMES = (
    "V05_Body",
    "V05_Door_FL",
    "V05_Door_FR",
    "V05_Door_RL",
    "V05_Door_RR",
    "V05_Hood",
    "V05_Trunk",
    "V05_SteeringWheel",
    "V05_Wheel_FL",
    "V05_Wheel_FR",
    "V05_Wheel_RL",
    "V05_Wheel_RR",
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


def bounds(objects):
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


def center_of(obj):
    minimum, maximum = bounds([obj])
    return (minimum + maximum) * 0.5


def make_empty(name, location, collection, parent=None):
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.15
    obj.matrix_world = Matrix.Translation(location)
    if parent:
        parent_keep_world(obj, parent)
    return obj


def parent_keep_world(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = world


def join_group(objects, name, pivot, collection, parent):
    if not objects:
        raise RuntimeError(f"No source objects for {name}")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.hide_set(False)
        obj.hide_viewport = False
        obj.hide_render = False
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    joined = bpy.context.object
    bpy.ops.object.transform_apply(
        location=False,
        rotation=True,
        scale=True,
    )
    joined.name = f"{name}_Mesh"
    joined.data.name = f"{joined.name}_Data"
    bpy.context.scene.cursor.location = pivot
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR", center="MEDIAN")
    link_only(joined, collection)
    control = make_empty(name, pivot, collection, parent)
    parent_keep_world(joined, control)
    return control, joined


def safe_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return cleaned or "Material"


def read_glb_materials(path):
    import struct

    with path.open("rb") as stream:
        stream.read(12)
        chunk_length, _ = struct.unpack("<II", stream.read(8))
        payload = json.loads(
            stream.read(chunk_length).decode("utf-8").rstrip("\x00 \t\r\n")
        )
    result = {}
    for material in payload.get("materials", []):
        pbr = material.get("pbrMetallicRoughness", {})
        result[material.get("name", "")] = {
            "baseColor": pbr.get(
                "baseColorFactor",
                [0.72, 0.72, 0.72, 1.0],
            ),
            "metallic": pbr.get("metallicFactor", 0.0),
            "roughness": pbr.get("roughnessFactor", 0.5),
        }
    return result


def configure_material(material, properties):
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    color = properties["baseColor"]
    rgba = tuple(
        float(value)
        for value in (
            color[:4] if len(color) >= 4 else color[:3] + [1.0]
        )
    )
    shader.inputs["Base Color"].default_value = rgba
    shader.inputs["Metallic"].default_value = float(
        properties.get("metallic", 0.0)
    )
    shader.inputs["Roughness"].default_value = float(
        properties.get("roughness", 0.5)
    )
    lowered = material.name.lower()
    if any(
        token in lowered
        for token in ("glass", "window", "windshield")
    ):
        shader.inputs["Alpha"].default_value = min(
            0.42,
            max(0.25, rgba[3]),
        )
        if "Transmission Weight" in shader.inputs:
            shader.inputs["Transmission Weight"].default_value = 0.35
        material.diffuse_color = (
            rgba[0],
            rgba[1],
            rgba[2],
            0.42,
        )
    else:
        material.diffuse_color = rgba


def make_material(name, color, metallic=0.0, roughness=0.5):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return material


def make_box(name, location, dimensions, collection, parent, material):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True,
    )
    link_only(obj, collection)
    parent_keep_world(obj, parent)
    obj.data.materials.append(material)
    obj.hide_render = True
    return obj


def look_at(obj, target):
    obj.rotation_euler = (
        Vector(target) - obj.location
    ).to_track_quat("-Z", "Y").to_euler()


def classify_wheel(obj):
    point = center_of(obj)
    side = "L" if point.x >= 0 else "R"
    axle = "F" if point.y < 0 else "R"
    return f"V05_Wheel_{axle}{side}"


def material_slots(mesh):
    rows = []
    for index, material in enumerate(mesh.data.materials):
        if material is None:
            continue
        rows.append(
            {
                "index": index,
                "material": material.name,
            }
        )
    return rows


reset()
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 32
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.6

export_collection = ensure_collection("V05_EXPORT")
collision_collection = ensure_collection("V05_COLLISION")
lod1_collection = ensure_collection("V05_LOD1")
lod2_collection = ensure_collection("V05_LOD2")
preview_collection = ensure_collection("V05_PREVIEW")

bpy.ops.wm.obj_import(
    filepath=str(SOURCE_OBJ),
    forward_axis="Y",
    up_axis="Z",
    use_split_objects=True,
    use_split_groups=True,
)
bpy.context.view_layer.update()
source_meshes = [
    obj for obj in bpy.context.scene.objects if obj.type == "MESH"
]
if len(source_meshes) < 500:
    raise RuntimeError(
        f"Unexpected source object count: {len(source_meshes)}"
    )

scale_matrix = Matrix.Scale(0.01, 4)
for obj in source_meshes:
    obj.matrix_world = scale_matrix @ obj.matrix_world
bpy.context.view_layer.update()

wheel_objects = [
    obj
    for obj in source_meshes
    if re.match(r"^(tire_|rim_part|disc_)", obj.name, re.IGNORECASE)
]
front_wheels = [
    obj for obj in wheel_objects if center_of(obj).y < 0
]
if len(front_wheels) < 4:
    raise RuntimeError("Unable to identify front wheel groups")
front_centers = [center_of(obj) for obj in front_wheels]
front_axle_y = sum(point.y for point in front_centers) / len(
    front_centers
)
root_x = (
    max(point.x for point in front_centers)
    + min(point.x for point in front_centers)
) * 0.5
all_minimum, _ = bounds(source_meshes)
root_origin = Vector((root_x, front_axle_y, all_minimum.z))
shift = Matrix.Translation(-root_origin)
for obj in source_meshes:
    obj.matrix_world = shift @ obj.matrix_world
bpy.context.view_layer.update()

glb_properties = read_glb_materials(FALLBACK_GLB)
for material in list(bpy.data.materials):
    if material is None:
        continue
    original_name = material.name
    properties = glb_properties.get(
        original_name,
        {
            "baseColor": list(material.diffuse_color),
            "metallic": 0.0,
            "roughness": 0.5,
        },
    )
    target_name = f"V05_{safe_name(original_name)}"
    if (
        target_name in bpy.data.materials
        and bpy.data.materials[target_name] != material
    ):
        raise RuntimeError(f"Duplicate source material name: {original_name}")
    material.name = target_name
    material["source_material_name"] = original_name
    configure_material(material, properties)

groups = {name: [] for name in PART_NAMES}
for obj in source_meshes:
    lowered = obj.name.lower()
    if lowered.startswith("door_front_left"):
        groups["V05_Door_FL"].append(obj)
    elif lowered.startswith("door_front_right"):
        groups["V05_Door_FR"].append(obj)
    elif lowered.startswith("door_rear_left"):
        groups["V05_Door_RL"].append(obj)
    elif lowered.startswith("door_rear_right"):
        groups["V05_Door_RR"].append(obj)
    elif lowered == "door_rear_handle":
        groups[
            "V05_Door_RL"
            if center_of(obj).x >= 0
            else "V05_Door_RR"
        ].append(obj)
    elif lowered.startswith("steerling_wheel"):
        groups["V05_SteeringWheel"].append(obj)
    elif lowered.startswith("trunk_door_part"):
        groups["V05_Trunk"].append(obj)
    elif lowered == "cowl":
        groups["V05_Hood"].append(obj)
    elif re.match(r"^(tire_|rim_part|disc_)", lowered):
        groups[classify_wheel(obj)].append(obj)
    else:
        groups["V05_Body"].append(obj)

root = make_empty(
    "V05_Root",
    Vector((0.0, 0.0, 0.0)),
    export_collection,
)
root["asset_id"] = "V05"
root["display_name"] = "2004 Maserati Quattroporte (M139)"
root["source_author"] = "Nieve5677"
root["source_license"] = "CC Attribution"
root["source_front_axis"] = "-Y"
root["source_scale_correction"] = 0.01
root["root_origin"] = "ground_center_between_front_wheels"

part_controls = {}
part_meshes = {}
for part_name in PART_NAMES:
    objects = groups[part_name]
    minimum, maximum = bounds(objects)
    center = (minimum + maximum) * 0.5
    if part_name.startswith("V05_Door_"):
        left = part_name.endswith("_FL") or part_name.endswith("_RL")
        pivot = Vector(
            (
                maximum.x if left else minimum.x,
                minimum.y,
                center.z,
            )
        )
        pivot_role = "hinge"
    elif part_name == "V05_Hood":
        pivot = Vector((center.x, maximum.y, maximum.z))
        pivot_role = "hinge"
    elif part_name == "V05_Trunk":
        pivot = Vector((center.x, minimum.y, maximum.z))
        pivot_role = "hinge"
    elif part_name.startswith("V05_Wheel_"):
        pivot = center
        pivot_role = "wheel_center"
    elif part_name == "V05_SteeringWheel":
        pivot = center
        pivot_role = "rotate"
    else:
        pivot = Vector((0.0, 0.0, 0.0))
        pivot_role = "static"
    control, mesh = join_group(
        objects,
        part_name,
        pivot,
        export_collection,
        root,
    )
    control["part_id"] = part_name[4:]
    control["pivot_role"] = pivot_role
    part_controls[part_name] = control
    part_meshes[part_name] = mesh

final_min, final_max = bounds(list(part_meshes.values()))
vehicle_center = (final_min + final_max) * 0.5
vehicle_dimensions = final_max - final_min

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
        copy.hide_set(False)
        copy.select_set(True)
        bpy.context.view_layer.objects.active = copy
        bpy.ops.object.modifier_apply(modifier=modifier.name)

collision_root = make_empty(
    "V05_Collision",
    Vector((0.0, 0.0, 0.0)),
    collision_collection,
)
collision_material = make_material(
    "V05_CollisionPreview",
    (0.12, 0.55, 0.18),
    roughness=0.55,
)
collision_specs = (
    (
        "V05_COL_Chassis",
        Vector((vehicle_center.x, vehicle_center.y, 0.48)),
        Vector(
            (
                vehicle_dimensions.x * 0.94,
                vehicle_dimensions.y * 0.90,
                0.62,
            )
        ),
    ),
    (
        "V05_COL_Cabin",
        Vector((vehicle_center.x, vehicle_center.y + 0.25, 1.02)),
        Vector(
            (
                vehicle_dimensions.x * 0.82,
                vehicle_dimensions.y * 0.42,
                0.52,
            )
        ),
    ),
    (
        "V05_COL_Front",
        Vector((vehicle_center.x, final_min.y + 0.35, 0.47)),
        Vector((vehicle_dimensions.x * 0.90, 0.70, 0.58)),
    ),
    (
        "V05_COL_Rear",
        Vector((vehicle_center.x, final_max.y - 0.35, 0.52)),
        Vector((vehicle_dimensions.x * 0.90, 0.70, 0.64)),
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

floor_material = make_material(
    "V05_StudioFloor",
    (0.025, 0.03, 0.04),
    roughness=0.45,
)
bpy.ops.mesh.primitive_plane_add(
    size=24.0,
    location=(0.0, vehicle_center.y * 0.35, -0.012),
)
floor = bpy.context.object
floor.name = "V05_StudioFloor"
link_only(floor, preview_collection)
floor.data.materials.append(floor_material)

world = bpy.data.worlds.new("V05_StudioWorld")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[
    "Color"
].default_value = (0.025, 0.035, 0.05, 1.0)
world.node_tree.nodes["Background"].inputs[
    "Strength"
].default_value = 0.55
scene.world = world

for name, location, energy, size in (
    ("V05_Key", (-4.8, -5.2, 4.8), 1700.0, 5.0),
    ("V05_Fill", (4.8, -1.0, 4.0), 1100.0, 4.5),
    ("V05_Rim", (0.5, 7.0, 3.8), 1400.0, 4.0),
):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    link_only(light, preview_collection)
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    look_at(light, (0.0, vehicle_center.y * 0.3, 0.75))

bpy.ops.object.camera_add(location=(0.0, 0.0, 0.0))
camera = bpy.context.object
camera.name = "V05_Preview_Camera"
link_only(camera, preview_collection)
scene.camera = camera

render_views = {
    "Hero": ((5.2, -6.2, 2.9), (0.0, 0.3, 0.72), 52.0),
    "Front": ((0.0, -8.4, 1.55), (0.0, -0.2, 0.72), 50.0),
    "Side": ((8.8, 0.3, 1.55), (0.0, 0.3, 0.72), 50.0),
    "RearThreeQuarter": ((-5.2, 6.2, 2.9), (0.0, 0.3, 0.72), 52.0),
}

RENDER_DIR.mkdir(parents=True, exist_ok=True)
render_report = {}
for label, (location, target, lens) in render_views.items():
    camera.location = location
    camera.data.lens = lens
    look_at(camera, target)
    scene.render.filepath = str(
        RENDER_DIR / f"V05_Maserati_{label}.png"
    )
    bpy.ops.render.render(write_still=True)
    render_report[label] = scene.render.filepath

open_rotations = {
    "V05_Door_FL": (0.0, 0.0, math.radians(48.0)),
    "V05_Door_FR": (0.0, 0.0, math.radians(-48.0)),
    "V05_Door_RL": (0.0, 0.0, math.radians(42.0)),
    "V05_Door_RR": (0.0, 0.0, math.radians(-42.0)),
}
for name, rotation in open_rotations.items():
    part_controls[name].rotation_euler = rotation
part_controls["V05_Hood"].rotation_euler = (
    math.radians(-42.0),
    0.0,
    0.0,
)
part_controls["V05_Trunk"].rotation_euler = (
    math.radians(50.0),
    0.0,
    0.0,
)
part_controls["V05_SteeringWheel"].rotation_euler = (
    0.0,
    0.0,
    math.radians(18.0),
)
bpy.context.view_layer.update()
camera.location = (5.8, -6.8, 3.0)
camera.data.lens = 50.0
look_at(camera, (0.0, 0.25, 0.82))
scene.render.filepath = str(
    RENDER_DIR / "V05_Maserati_AllOpen.png"
)
bpy.ops.render.render(write_still=True)
render_report["AllOpen"] = scene.render.filepath

for name, control in part_controls.items():
    control.rotation_euler = (0.0, 0.0, 0.0)
bpy.context.view_layer.update()
camera.location = (5.2, -6.2, 2.9)
camera.data.lens = 52.0
look_at(camera, (0.0, 0.3, 0.72))

triangle_counts = {}
for part_name, mesh in part_meshes.items():
    mesh.data.calc_loop_triangles()
    triangle_counts[part_name] = len(mesh.data.loop_triangles)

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

properties_report = {"materials": {}}
for material in bpy.data.materials:
    if material is None or not material.use_nodes:
        continue
    shader = material.node_tree.nodes.get("Principled BSDF")
    if shader is None:
        continue
    color = list(
        shader.inputs["Base Color"].default_value
    )
    properties_report["materials"][material.name] = {
        "sourceMaterialName": material.get(
            "source_material_name",
            material.name,
        ),
        "baseColor": [round(float(value), 6) for value in color],
        "metallic": round(
            float(shader.inputs["Metallic"].default_value),
            6,
        ),
        "roughness": round(
            float(shader.inputs["Roughness"].default_value),
            6,
        ),
        "textures": {},
    }

slot_report = {"parts": {}}
used_materials = set()
for part_name, mesh in part_meshes.items():
    slots = material_slots(mesh)
    used_materials.update(row["material"] for row in slots)
    slot_report["parts"][part_name] = {
        "slotCount": len(mesh.data.materials),
        "usedSlots": slots,
    }
slot_report["usedMaterialNames"] = sorted(used_materials)

HANDOFF_DIR.mkdir(parents=True, exist_ok=True)
MATERIAL_REPORT.write_text(
    json.dumps(properties_report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
SLOT_REPORT.write_text(
    json.dumps(slot_report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT), compress=True)

report = {
    "assetId": "V05",
    "status": "BLENDER_WORKFILE_CREATED",
    "model": "2004 Maserati Quattroporte (M139)",
    "source": str(SOURCE_OBJ),
    "fallbackGlb": str(FALLBACK_GLB),
    "sourceScaleCorrection": 0.01,
    "sourceFrontAxis": "-Y",
    "root": {
        "name": root.name,
        "location": [round(value, 6) for value in root.location],
        "origin": "ground_center_between_front_wheels",
    },
    "bounds": {
        "minimum": [round(value, 6) for value in final_min],
        "maximum": [round(value, 6) for value in final_max],
        "dimensions": [
            round(value, 6) for value in vehicle_dimensions
        ],
    },
    "parts": {
        name: {
            "control": name,
            "pivot": [
                round(value, 6)
                for value in part_controls[name].matrix_world.translation
            ],
            "pivotRole": part_controls[name]["pivot_role"],
            "triangles": triangle_counts[name],
            "materialSlots": len(part_meshes[name].data.materials),
        }
        for name in PART_NAMES
    },
    "lodTriangles": lod_triangle_counts,
    "collisionObjects": [
        obj.name
        for obj in collision_collection.objects
        if obj.type == "MESH"
    ],
    "materials": sorted(used_materials),
    "renders": render_report,
    "blend": str(BLEND_OUT),
}
BUILD_REPORT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print(f"V05_BUILD_OK={BLEND_OUT}")
print(f"V05_TRIANGLES={sum(triangle_counts.values())}")
print(f"V05_REPORT_OK={BUILD_REPORT}")
