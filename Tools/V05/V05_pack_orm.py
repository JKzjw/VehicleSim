import json
import os

import bpy
import numpy as np


ROOT = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
V05_DIR = os.path.join(ROOT, r"02_车辆资产\V05_跑车")
SOURCE_DIR = os.path.join(V05_DIR, r"03_贴图\源贴图")
OUTPUT_DIR = os.path.join(V05_DIR, r"03_贴图\ORM")
REPORT_PATH = os.path.join(V05_DIR, r"03_贴图\ORM清单.json")

SPECS = {
    "Badge_gloss.png": ("Badge_ORM.png", False, 0.70),
    "CalliperBadge_gloss.png": ("CalliperBadge_ORM.png", False, 0.55),
    "Carbon_Fiber_001_roughness.jpg": (
        "Carbon_Fiber_001_ORM.png",
        True,
        0.18,
    ),
    "Grille1_gloss.png": ("Grille1_ORM.png", False, 0.72),
    "Grille2_gloss.png": ("Grille2_ORM.png", False, 0.72),
    "Grille3_gloss.png": ("Grille3_ORM.png", False, 0.72),
    "Interior_gloss.png": ("Interior_ORM.png", False, 0.05),
    "Light_gloss.png": ("Light_ORM.png", False, 0.12),
    "Wheel1A_gloss.png": ("Wheel1A_ORM.png", False, 0.65),
}

os.makedirs(OUTPUT_DIR, exist_ok=True)
report = {"status": "PASS", "maps": []}

for source_name, (output_name, value_is_roughness, metallic) in SPECS.items():
    source_path = os.path.join(SOURCE_DIR, source_name)
    if not os.path.isfile(source_path):
        raise RuntimeError(f"Missing source map: {source_path}")

    image = bpy.data.images.load(source_path, check_existing=False)
    image.colorspace_settings.name = "Non-Color"
    width, height = image.size
    pixels = np.array(image.pixels[:], dtype=np.float32).reshape(
        height, width, 4
    )
    luminance = (
        pixels[:, :, 0] * 0.2126
        + pixels[:, :, 1] * 0.7152
        + pixels[:, :, 2] * 0.0722
    )
    roughness = (
        np.clip(luminance, 0.0, 1.0)
        if value_is_roughness
        else 1.0 - np.clip(luminance, 0.0, 1.0)
    )

    packed = np.ones((height, width, 4), dtype=np.float32)
    packed[:, :, 0] = 1.0
    packed[:, :, 1] = roughness
    packed[:, :, 2] = metallic
    packed[:, :, 3] = 1.0

    output = bpy.data.images.new(
        output_name,
        width=width,
        height=height,
        alpha=False,
        float_buffer=False,
    )
    output.colorspace_settings.name = "Non-Color"
    output.pixels = packed.ravel().tolist()
    output.file_format = "PNG"
    output.filepath_raw = os.path.join(OUTPUT_DIR, output_name)
    output.save()
    bpy.data.images.remove(output)
    bpy.data.images.remove(image)

    report["maps"].append(
        {
            "source": source_name,
            "output": output_name,
            "resolution": [width, height],
            "r": "AO=1.0",
            "g": (
                "roughness"
                if value_is_roughness
                else "1 - gloss"
            ),
            "b": metallic,
        }
    )

with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

print("V05_ORM_PACK_OK=" + REPORT_PATH)
