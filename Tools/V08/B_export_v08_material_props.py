import json
from pathlib import Path

import bpy


TASK_ROOT = Path(
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
)
V08_DIR = TASK_ROOT / "02_车辆资产" / "V08_紧凑车"
BLEND = V08_DIR / "02_Blender工程" / "V08_CompactCar.blend"
OUTPUT = V08_DIR / "06_交接资料" / "V08_MaterialProperties.json"

bpy.ops.wm.open_mainfile(filepath=str(BLEND))

materials = {}
for material in bpy.data.materials:
    if not material.name.startswith("V08_"):
        continue
    row = {
        "name": material.name,
        "diffuseColor": [round(value, 6) for value in material.diffuse_color],
        "baseColor": None,
        "metallic": None,
        "roughness": None,
        "images": [],
    }
    if material.use_nodes and material.node_tree:
        principled = next(
            (
                node
                for node in material.node_tree.nodes
                if node.type == "BSDF_PRINCIPLED"
            ),
            None,
        )
        if principled:
            row["baseColor"] = [
                round(value, 6)
                for value in principled.inputs["Base Color"].default_value
            ]
            row["metallic"] = round(
                principled.inputs["Metallic"].default_value,
                6,
            )
            row["roughness"] = round(
                principled.inputs["Roughness"].default_value,
                6,
            )
        for node in material.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image:
                row["images"].append(node.image.name)
    materials[material.name] = row

OUTPUT.write_text(
    json.dumps({"materials": materials}, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print(f"V08_MATERIAL_PROPS={OUTPUT}")
