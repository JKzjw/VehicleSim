"""Render the remeshed V08 with the right-side doors open."""

from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Vector


PROJECT_DIR = Path(__file__).resolve().parents[2]
V08_DIR = PROJECT_DIR / "Docs" / "V08" / "A_Remesh_2026-12-11"
BLEND = V08_DIR / "V08_CompactCar_A_Remesh.blend"
OUTPUT = V08_DIR / "Renders" / "V08_LeftDoorsOpen.png"


def look_at(obj, target):
    obj.rotation_euler = (
        Vector(target) - obj.location
    ).to_track_quat("-Z", "Y").to_euler()


bpy.ops.wm.open_mainfile(filepath=str(BLEND))
for name, degrees in (
    ("V08_Door_FL", -66.0),
    ("V08_Door_RL", -58.0),
):
    control = bpy.data.objects.get(name)
    if control is None:
        raise RuntimeError(f"Missing control {name}")
    control.rotation_euler[2] = math.radians(degrees)

scene = bpy.context.scene
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(OUTPUT)

camera = bpy.data.objects.get("V08_Preview_Camera")
root = bpy.data.objects.get("V08_Root")
if camera is None or root is None:
    raise RuntimeError("Missing preview camera or V08 root")
camera.location = (-6.1, root.location.y + 5.1, 3.0)
camera.data.lens = 52.0
look_at(camera, (0.0, root.location.y - 1.9, 0.75))

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.render.render(write_still=True)
print(f"V08_SPLIT_RENDER={OUTPUT}")
