"""Render non-destructive diagnostic views of the Honda Odyssey source."""

import json
import os

import bpy
from mathutils import Vector


TASK_ROOT = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
V06_ROOT = os.path.join(TASK_ROOT, r"02_车辆资产\V06_MPV")
SOURCE = os.path.join(
    V06_ROOT,
    r"01_源模型\V06_Honda_Odyssey_Original\source"
    r"\Honda_Odyssey_2018_FM7_Sketchfab.glb",
)
RENDER_DIR = os.path.join(V06_ROOT, r"05_渲染\源模型探测")
REPORT = os.path.join(
    V06_ROOT,
    r"06_交接资料\V06源模型视觉探测_2026-12-03.json",
)


def look_at(obj, target):
    obj.rotation_euler = (
        Vector(target) - obj.location
    ).to_track_quat("-Z", "Y").to_euler()


os.makedirs(RENDER_DIR, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SOURCE)
bpy.context.view_layer.update()

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.look = "AgX - Medium High Contrast"

bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, -0.03))
floor = bpy.context.object
floor.name = "V06_ProbeFloor"
floor_material = bpy.data.materials.new("V06_ProbeFloor")
floor_material.diffuse_color = (0.02, 0.025, 0.035, 1.0)
floor_material.roughness = 0.45
floor.data.materials.append(floor_material)

for name, location, energy, size in (
    ("V06_ProbeKey", (-4.5, -6.0, 5.5), 2200.0, 5.0),
    ("V06_ProbeFill", (5.0, -2.5, 4.0), 1400.0, 4.5),
    ("V06_ProbeRim", (2.0, 6.0, 4.5), 1800.0, 4.0),
):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    look_at(light, (0.0, 0.0, 0.9))

bpy.ops.object.camera_add(location=(5.8, -8.0, 3.2))
camera = bpy.context.object
camera.name = "V06_ProbeCamera"
camera.data.lens = 55.0
scene.camera = camera

views = {
    "FrontThreeQuarter": ((6.2, -8.5, 3.3), (0.0, 0.0, 1.05), 52.0),
    "Front": ((0.0, -10.0, 2.6), (0.0, 0.0, 1.05), 55.0),
    "RearThreeQuarter": ((-6.2, 8.5, 3.3), (0.0, 0.0, 1.05), 52.0),
    "LeftSide": ((10.0, 0.0, 2.4), (0.0, 0.0, 1.05), 55.0),
    "RightSide": ((-10.0, 0.0, 2.4), (0.0, 0.0, 1.05), 55.0),
    "Top": ((0.0, 0.0, 12.0), (0.0, 0.0, 0.8), 55.0),
}
renders = {}
for label, (location, target, lens) in views.items():
    camera.location = location
    camera.data.lens = lens
    look_at(camera, target)
    path = os.path.join(RENDER_DIR, f"V06_source_{label}.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    renders[label] = path

report = {
    "status": "PASS",
    "source": SOURCE,
    "renders": renders,
    "objects": len(bpy.data.objects),
    "meshes": len([obj for obj in bpy.data.objects if obj.type == "MESH"]),
}
with open(REPORT, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
print("V06_PROBE_RENDER_OK=" + REPORT, flush=True)
