"""Build the V01 BaseColor, Normal and packed ORM texture set."""

import json
import math
import os
import shutil

import numpy as np
from PIL import Image, ImageFilter


TASK_ROOT = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan"
)
SOURCE_DIR = os.path.join(TASK_ROOT, "02_解包", "textures")
OUTPUT_DIR = os.path.join(TASK_ROOT, "04_加工模型", "Textures")
REPORT_PATH = os.path.join(OUTPUT_DIR, "V01_texture_report.json")

BASE_SIZE = (1024, 1024)

SPECS = {
    "Body": {
        "base": "Generic_bodymat_dif.jpg",
        "height": None,
        "rough": "Carpaint_Gen_tile20_Spec.png",
        "invert_rough": True,
        "metallic": "Carpaint_Gen_tile20_Met.png",
        "default_roughness": 0.30,
        "default_metallic": 0.35,
    },
    "Interior": {
        "base": "UCB_Interiors_2_Dif.jpg",
        "height": "UCB_Interiors_2_Height.jpg",
        "rough": "UCB_Interiors_2_Rough.jpg",
        "invert_rough": False,
        "metallic": "UCB_Interiors_2_Met.jpg",
        "default_roughness": 0.62,
        "default_metallic": 0.0,
    },
    "Glass": {
        "base": "UCB_Lights_and_Glass_Dif.jpg",
        "height": None,
        "rough": None,
        "invert_rough": False,
        "metallic": None,
        "default_roughness": 0.08,
        "default_metallic": 0.0,
    },
    "Lights": {
        "base": "UCB_Lights_and_Glass_Dif.jpg",
        "height": None,
        "rough": None,
        "invert_rough": False,
        "metallic": None,
        "default_roughness": 0.25,
        "default_metallic": 0.0,
    },
    "Trim": {
        "base": "UCB_BOTTOM_LT_DIF.jpg",
        "height": "UCB_BOTTOM_LT_Height.jpg",
        "rough": "UCB_BOTTOM_LT_Rough.jpg",
        "invert_rough": False,
        "metallic": "UCB_BOTTOM_LT_Met.jpg",
        "default_roughness": 0.42,
        "default_metallic": 0.20,
    },
    "Numberplate": {
        "base": "Numberplates_Misk_U_Dif.png",
        "height": "Numberplates_Misk_U_Height.png",
        "rough": None,
        "invert_rough": False,
        "metallic": None,
        "default_roughness": 0.48,
        "default_metallic": 0.05,
    },
    "Badge": {
        "base": "Carbadges_misc_U_dif.png",
        "height": "Carbadges_misc_U_height.jpg",
        "rough": None,
        "invert_rough": False,
        "metallic": None,
        "default_roughness": 0.34,
        "default_metallic": 0.65,
    },
    "Tire": {
        "base": "RB1c_Tire_1k_Dif.jpg",
        "height": "RB1c_Tire_1k_Height.jpg",
        "rough": "RB1c_Tire_1k_Rough.jpg",
        "invert_rough": False,
        "metallic": "RB1c_Tire_1k_Met.jpg",
        "default_roughness": 0.88,
        "default_metallic": 0.0,
    },
}


def load_rgb(path, size=BASE_SIZE):
    image = Image.open(path).convert("RGB")
    if image.size != size:
        image = image.resize(size, Image.Resampling.LANCZOS)
    return image


def load_gray_array(path, size=BASE_SIZE):
    image = Image.open(path).convert("L")
    if image.size != size:
        image = image.resize(size, Image.Resampling.LANCZOS)
    return np.asarray(image, dtype=np.float32) / 255.0


def save_base_color(spec_name, spec):
    source = os.path.join(SOURCE_DIR, spec["base"])
    if not os.path.isfile(source):
        raise RuntimeError(f"Missing V01 BaseColor source: {source}")
    output = os.path.join(OUTPUT_DIR, f"T_V01_{spec_name}_BaseColor.png")
    load_rgb(source).save(output, format="PNG", optimize=True)
    return {
        "source": source,
        "output": output,
        "size": list(BASE_SIZE),
        "srgb": True,
    }


def save_normal(spec_name, spec):
    output = os.path.join(OUTPUT_DIR, f"T_V01_{spec_name}_Normal.png")
    if spec["height"]:
        source = os.path.join(SOURCE_DIR, spec["height"])
        if not os.path.isfile(source):
            raise RuntimeError(f"Missing V01 height source: {source}")
        height = load_gray_array(source)
        height_image = Image.fromarray(
            np.clip(height * 255.0, 0, 255).astype(np.uint8),
            mode="L",
        ).filter(ImageFilter.GaussianBlur(radius=0.6))
        height = np.asarray(height_image, dtype=np.float32) / 255.0
        dx = np.gradient(height, axis=1) * 5.0
        dy = np.gradient(height, axis=0) * 5.0
        normal_x = np.clip(0.5 - dx * 0.5, 0.0, 1.0)
        normal_y = np.clip(0.5 + dy * 0.5, 0.0, 1.0)
        normal_z = np.sqrt(
            np.clip(
                1.0 - (normal_x * 2.0 - 1.0) ** 2
                - (normal_y * 2.0 - 1.0) ** 2,
                0.0,
                1.0,
            )
        )
        pixels = np.stack(
            (
                normal_x,
                normal_y,
                normal_z * 0.5 + 0.5,
                np.ones_like(normal_z),
            ),
            axis=-1,
        )
        source_report = source
        method = "height_to_tangent_normal"
    else:
        pixels = np.zeros((BASE_SIZE[1], BASE_SIZE[0], 4), dtype=np.float32)
        pixels[:, :, 0] = 0.5
        pixels[:, :, 1] = 0.5
        pixels[:, :, 2] = 1.0
        pixels[:, :, 3] = 1.0
        source_report = None
        method = "neutral_normal"
    Image.fromarray(
        np.clip(pixels * 255.0, 0, 255).astype(np.uint8),
        mode="RGBA",
    ).save(output, format="PNG", optimize=True)
    return {
        "source": source_report,
        "output": output,
        "size": list(BASE_SIZE),
        "srgb": False,
        "method": method,
    }


def save_orm(spec_name, spec):
    output = os.path.join(OUTPUT_DIR, f"T_V01_{spec_name}_ORM.png")
    if spec["rough"]:
        roughness = load_gray_array(os.path.join(SOURCE_DIR, spec["rough"]))
        if spec["invert_rough"]:
            roughness = 1.0 - roughness
        rough_source = os.path.join(SOURCE_DIR, spec["rough"])
    else:
        roughness = np.full(
            (BASE_SIZE[1], BASE_SIZE[0]),
            spec["default_roughness"],
            dtype=np.float32,
        )
        rough_source = None
    if spec["metallic"]:
        metallic = load_gray_array(os.path.join(SOURCE_DIR, spec["metallic"]))
        metal_source = os.path.join(SOURCE_DIR, spec["metallic"])
    else:
        metallic = np.full(
            (BASE_SIZE[1], BASE_SIZE[0]),
            spec["default_metallic"],
            dtype=np.float32,
        )
        metal_source = None
    pixels = np.ones((BASE_SIZE[1], BASE_SIZE[0], 4), dtype=np.float32)
    pixels[:, :, 0] = 1.0
    pixels[:, :, 1] = np.clip(roughness, 0.0, 1.0)
    pixels[:, :, 2] = np.clip(metallic, 0.0, 1.0)
    pixels[:, :, 3] = 1.0
    Image.fromarray(
        np.clip(pixels * 255.0, 0, 255).astype(np.uint8),
        mode="RGBA",
    ).save(output, format="PNG", optimize=True)
    return {
        "roughnessSource": rough_source,
        "metallicSource": metal_source,
        "output": output,
        "size": list(BASE_SIZE),
        "srgb": False,
        "channels": {
            "R": "AO=1.0",
            "G": (
                "1 - specular source"
                if spec["invert_rough"]
                else "roughness"
            ),
            "B": "metallic",
        },
    }


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    report = {
        "status": "PASS",
        "assetId": "V01",
        "generatedAt": "2026-12-06",
        "outputDirectory": OUTPUT_DIR,
        "materials": {},
    }
    for spec_name, spec in SPECS.items():
        entry = {
            "baseColor": save_base_color(spec_name, spec),
            "normal": save_normal(spec_name, spec),
        }
        if spec_name not in {"Glass", "Lights"}:
            entry["orm"] = save_orm(spec_name, spec)
        report["materials"][spec_name] = entry
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print(f"V01_TEXTURE_SET_OK={REPORT_PATH}")


if __name__ == "__main__":
    main()
