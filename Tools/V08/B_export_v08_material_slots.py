import json
from pathlib import Path

import bpy


TASK_ROOT = Path(
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
)
V08_DIR = TASK_ROOT / "02_车辆资产" / "V08_紧凑车"
BLEND = V08_DIR / "02_Blender工程" / "V08_CompactCar.blend"
OUTPUT = V08_DIR / "06_交接资料" / "V08_MaterialSlots.json"

PART_MESHES = (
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

bpy.ops.wm.open_mainfile(filepath=str(BLEND))
parts = {}
for part_name in PART_MESHES:
    obj = bpy.data.objects.get(f"{part_name}_Mesh")
    if obj is None or obj.type != "MESH":
        raise RuntimeError(f"Missing mesh {part_name}_Mesh")
    parts[part_name] = {
        "meshObject": obj.name,
        "slots": [
            material.name if material else None
            for material in obj.data.materials
        ],
        "usedSlots": [
            {
                "index": index,
                "material": (
                    obj.data.materials[index].name
                    if index < len(obj.data.materials)
                    and obj.data.materials[index]
                    else None
                ),
                "polygons": sum(
                    1
                    for polygon in obj.data.polygons
                    if polygon.material_index == index
                ),
            }
            for index in range(len(obj.data.materials))
            if any(
                polygon.material_index == index
                for polygon in obj.data.polygons
            )
        ],
    }

OUTPUT.write_text(
    json.dumps({"parts": parts}, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print(f"V08_MATERIAL_SLOTS={OUTPUT}")
