import json
import pathlib
import re

import bpy


PROJECT = pathlib.Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
S02_DIR = PROJECT / "03_场景资产" / "S02_城市道路"
BLEND = S02_DIR / "02_Blender工程" / "S02_CityRoad.blend"
TEXTURE_DIR = S02_DIR / "03_贴图" / "S02"
SLOT_REPORT = S02_DIR / "07_交接资料" / "S02_MaterialSlots.json"
PROPERTIES_REPORT = S02_DIR / "07_交接资料" / "S02_MaterialProperties.json"

FACADE_ASSET_BY_MATERIAL = {
    "S02_FacadeBrickGrid": "Facade018A",
    "S02_FacadeStoneGrid": "Facade019A",
    "S02_FacadeBrownGrid": "Facade020A",
    "S02_FacadeModernGlass": "Facade023A",
    "S02_FacadeDarkStone": "Facade025A",
    "S02_FacadeCurtainWall": "Facade006",
}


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


def linked_image(principled, socket_name):
    socket = principled.inputs.get(socket_name)
    if socket is None or not socket.is_linked:
        return None
    node = find_image_node(socket.links[0].from_node)
    return node.image if node is not None else None


def input_value(principled, socket_name, fallback):
    socket = principled.inputs.get(socket_name)
    if socket is None:
        return fallback
    value = socket.default_value
    if hasattr(value, "__len__"):
        return [float(item) for item in value]
    return float(value)


bpy.ops.wm.open_mainfile(filepath=str(BLEND))
TEXTURE_DIR.mkdir(parents=True, exist_ok=True)

image_records = {}
image_counts = {}
for image in bpy.data.images:
    if image.source != "FILE":
        continue
    base = safe_name(image.name.rsplit(".", 1)[0])
    count = image_counts.get(base, 0) + 1
    image_counts[base] = count
    filename = f"{base}.png" if count == 1 else f"{base}_{count}.png"
    output_path = TEXTURE_DIR / filename
    if pathlib.Path(bpy.path.abspath(image.filepath)).resolve() != output_path.resolve():
        image.filepath_raw = str(output_path)
        image.file_format = "PNG"
        image.save()
    image_records[image.name] = {
        "file": filename,
        "path": str(output_path),
        "width": image.size[0],
        "height": image.size[1],
    }

visual = bpy.data.objects.get("SM_S02_CityRoad")
if visual is None or visual.type != "MESH":
    raise RuntimeError("SM_S02_CityRoad missing")

properties = {}
used_slots = []
for index, material in enumerate(visual.data.materials):
    if material is None:
        continue
    polygon_count = sum(
        1
        for polygon in visual.data.polygons
        if polygon.material_index == index
    )
    if polygon_count == 0:
        continue
    used_slots.append(
        {
            "index": index,
            "material": material.name,
            "polygons": polygon_count,
        }
    )
    principled = None
    if material.use_nodes and material.node_tree:
        principled = next(
            (
                node
                for node in material.node_tree.nodes
                if node.type == "BSDF_PRINCIPLED"
            ),
            None,
        )
    roles = {}
    if principled is not None:
        for role, socket_name in (
            ("baseColor", "Base Color"),
            ("normal", "Normal"),
            ("roughness", "Roughness"),
            ("metallic", "Metallic"),
            ("emission", "Emission Color"),
        ):
            image = linked_image(principled, socket_name)
            if image is not None and image.name in image_records:
                roles[role] = image_records[image.name]["file"]
        base_color = input_value(
            principled,
            "Base Color",
            [1.0, 1.0, 1.0, 1.0],
        )
        metallic = input_value(principled, "Metallic", 0.0)
        roughness = input_value(principled, "Roughness", 0.6)
    else:
        base_color = [1.0, 1.0, 1.0, 1.0]
        metallic = 0.0
        roughness = 0.6
    properties[material.name] = {
        "baseColor": base_color,
        "metallic": metallic,
        "roughness": roughness,
        "textures": roles,
    }
    facade_asset = FACADE_ASSET_BY_MATERIAL.get(material.name)
    if facade_asset:
        orm_path = TEXTURE_DIR / f"{facade_asset}_ORM.png"
        if not orm_path.exists():
            raise FileNotFoundError(orm_path)
        properties[material.name]["textures"]["orm"] = orm_path.name

SLOT_REPORT.parent.mkdir(parents=True, exist_ok=True)
SLOT_REPORT.write_text(
    json.dumps(
        {
            "parts": {
                "S02_CityRoad": {
                    "meshObject": visual.name,
                    "slotCount": len(visual.data.materials),
                    "usedSlots": used_slots,
                }
            },
            "usedMaterialNames": sorted(properties),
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
print(f"S02_MATERIAL_SLOTS={SLOT_REPORT}")
print(f"S02_MATERIAL_PROPERTIES={PROPERTIES_REPORT}")
