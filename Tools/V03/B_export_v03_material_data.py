import json
import pathlib
import re

import bpy


PROJECT = pathlib.Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
V03_DIR = PROJECT / "02_车辆资产" / "V03_掀背车"
BLEND = V03_DIR / "02_Blender工程" / "V03_Hatchback.blend"
TEXTURE_DIR = V03_DIR / "03_贴图" / "源贴图"
SLOT_REPORT = V03_DIR / "06_交接资料" / "V03_MaterialSlots.json"
PROPERTIES_REPORT = V03_DIR / "06_交接资料" / "V03_MaterialProperties.json"

PARTS = (
    "Body",
    "Door_FL",
    "Door_FR",
    "Door_RL",
    "Door_RR",
    "Hood",
    "Trunk",
    "SteeringWheel",
    "Wheel_FL",
    "Wheel_FR",
    "Wheel_RL",
    "Wheel_RR",
)


def safe_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return cleaned or "Texture"


def find_image_node(node, seen=None):
    if seen is None:
        seen = set()
    if node is None or node.name in seen:
        return None
    seen.add(node.name)
    if node.type == "TEX_IMAGE" and node.image:
        return node
    for input_socket in getattr(node, "inputs", []):
        for link in input_socket.links:
            result = find_image_node(link.from_node, seen)
            if result is not None:
                return result
    return None


def input_default(principled, name, fallback):
    socket = principled.inputs.get(name)
    if socket is None:
        return fallback
    value = socket.default_value
    if hasattr(value, "__len__"):
        return [float(item) for item in value]
    return float(value)


def linked_image(principled, name):
    socket = principled.inputs.get(name)
    if socket is None or not socket.is_linked:
        return None
    node = find_image_node(socket.links[0].from_node)
    return node.image if node is not None else None


bpy.ops.wm.open_mainfile(filepath=str(BLEND))
TEXTURE_DIR.mkdir(parents=True, exist_ok=True)

image_records = {}
image_name_counts = {}
for image in bpy.data.images:
    if image.source != "FILE":
        continue
    base = safe_name(image.name.rsplit(".", 1)[0])
    count = image_name_counts.get(base, 0) + 1
    image_name_counts[base] = count
    output_name = f"{base}.png" if count == 1 else f"{base}_{count}.png"
    output_path = TEXTURE_DIR / output_name
    image.filepath_raw = str(output_path)
    image.file_format = "PNG"
    image.save()
    image_records[image.name] = {
        "file": output_name,
        "path": str(output_path),
        "width": image.size[0],
        "height": image.size[1],
    }

properties = {}
for material in bpy.data.materials:
    if material is None or not material.name.startswith("V03_"):
        continue
    if not material.use_nodes or material.node_tree is None:
        continue
    principled = next(
        (
            node
            for node in material.node_tree.nodes
            if node.type == "BSDF_PRINCIPLED"
        ),
        None,
    )
    if principled is None:
        continue
    roles = {}
    for role, socket_name in (
        ("baseColor", "Base Color"),
        ("metallic", "Metallic"),
        ("roughness", "Roughness"),
        ("normal", "Normal"),
    ):
        image = linked_image(principled, socket_name)
        if image is not None and image.name in image_records:
            roles[role] = image_records[image.name]["file"]
    properties[material.name] = {
        "baseColor": input_default(
            principled,
            "Base Color",
            [0.72, 0.76, 0.82, 1.0],
        ),
        "metallic": input_default(principled, "Metallic", 0.0),
        "roughness": input_default(principled, "Roughness", 0.5),
        "alpha": input_default(principled, "Alpha", 1.0),
        "textures": roles,
    }

parts = {}
used_material_names = set()
for part_name in PARTS:
    obj = bpy.data.objects.get(f"V03_{part_name}_Mesh")
    if obj is None or obj.type != "MESH":
        raise RuntimeError(f"Missing mesh V03_{part_name}_Mesh")
    slots = []
    for index, material in enumerate(obj.data.materials):
        polygon_count = sum(
            1
            for polygon in obj.data.polygons
            if polygon.material_index == index
        )
        if polygon_count == 0:
            continue
        if material is None:
            raise RuntimeError(
                f"Used empty slot {index} in V03_{part_name}"
            )
        slots.append(
            {
                "index": index,
                "material": material.name,
                "polygons": polygon_count,
            }
        )
        used_material_names.add(material.name)
    parts[f"V03_{part_name}"] = {
        "meshObject": obj.name,
        "slotCount": len(obj.data.materials),
        "usedSlots": slots,
    }

missing_properties = sorted(used_material_names - set(properties))
if missing_properties:
    raise RuntimeError(
        "Materials without captured properties: "
        + ", ".join(missing_properties)
    )

SLOT_REPORT.parent.mkdir(parents=True, exist_ok=True)
SLOT_REPORT.write_text(
    json.dumps(
        {
            "parts": parts,
            "usedMaterialNames": sorted(used_material_names),
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
PROPERTIES_REPORT.write_text(
    json.dumps(
        {
            "materials": properties,
            "images": image_records,
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
print(f"V03_MATERIAL_SLOTS={SLOT_REPORT}")
print(f"V03_MATERIAL_PROPERTIES={PROPERTIES_REPORT}")
print(f"V03_TEXTURE_COUNT={len(image_records)}")
