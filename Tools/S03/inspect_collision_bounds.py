import bpy
import json
from mathutils import Vector


BLEND_FILE = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\03_场景资产\S03_车辆展厅\02_场景工程\S03_Showroom.blend"
)


bpy.ops.wm.open_mainfile(filepath=BLEND_FILE)
collection = bpy.data.collections["S03_COLLISION"]
items = []
for obj in sorted(collection.objects, key=lambda item: item.name):
    if obj.type != "MESH":
        continue
    corners = [
        obj.matrix_world @ Vector(corner) for corner in obj.bound_box
    ]
    minimum = [min(corner[i] for corner in corners) for i in range(3)]
    maximum = [max(corner[i] for corner in corners) for i in range(3)]
    items.append(
        {
            "name": obj.name,
            "minM": [round(value, 4) for value in minimum],
            "maxM": [round(value, 4) for value in maximum],
        }
    )
print("S03_COLLISION_BOUNDS=" + json.dumps(items, ensure_ascii=True))
