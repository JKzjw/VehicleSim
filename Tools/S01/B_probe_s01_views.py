import pathlib

import bpy
from mathutils import Vector


PROJECT = pathlib.Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
BLEND = (
    PROJECT
    / "03_场景资产"
    / "S01_地下车库"
    / "02_Blender工程"
    / "S01_Garage.blend"
)
OUT_DIR = (
    PROJECT
    / "03_场景资产"
    / "S01_地下车库"
    / "05_渲染"
    / "布局探测"
)


def look_at(obj, target):
    obj.rotation_euler = (
        Vector(target) - obj.location
    ).to_track_quat("-Z", "Y").to_euler()


bpy.ops.wm.open_mainfile(filepath=str(BLEND))
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 8
scene.render.resolution_x = 800
scene.render.resolution_y = 450
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

bpy.ops.object.camera_add(location=(0.0, 0.0, 1.55))
camera = bpy.context.object
camera.data.lens = 24.0
scene.camera = camera
OUT_DIR.mkdir(parents=True, exist_ok=True)

views = {
    "East": (6.0, 0.0, 1.05),
    "West": (-6.0, 0.0, 1.05),
    "North": (0.0, 6.0, 1.05),
    "South": (0.0, -6.0, 1.05),
}
scene.view_settings.look = "Medium High Contrast"
for label, target in views.items():
    look_at(camera, target)
    scene.render.filepath = str(OUT_DIR / f"S01_Probe_{label}.png")
    bpy.ops.render.render(write_still=True)

print(f"S01_PROBE_DIR={OUT_DIR}")
