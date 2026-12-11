"""Import V02 Impala StaticMeshes, LODs, collision and PBR materials."""

from __future__ import annotations

import json
import re
from pathlib import Path

import unreal


SOURCE_DIR = Path(
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V02_Impala\04_加工模型"
)
FBX_DIR = SOURCE_DIR / "UnrealParts"
TEXTURE_DIR = SOURCE_DIR / "Textures"
MAPPING_FILE = Path(unreal.Paths.project_dir()) / "Tools" / "V02" / (
    "V02_UE_Material_Mapping.json"
)
REPORT_FILE = (
    Path(unreal.Paths.project_dir())
    / "Docs"
    / "Reports"
    / "A"
    / "V02_Impala_2026-12-11"
    / "V02_UE_Import_2026-12-11.json"
)

BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V02_Impala"
MESH_PATH = f"{BASE_PATH}/Meshes"
COLLISION_PATH = f"{BASE_PATH}/Collision"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
MASTER_PATH = "/Game/VehicleSim/Art/Materials"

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

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_library = unreal.EditorAssetLibrary
material_library = unreal.MaterialEditingLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)


def ensure_directory(path):
    if not asset_library.does_directory_exist(path):
        asset_library.make_directory(path)


def safe_name(value):
    return re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_") or "Asset"


def import_fbx(filename, destination_path, asset_name):
    task = unreal.AssetImportTask()
    task.filename = str(filename)
    task.destination_path = destination_path
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True

    options = unreal.FbxImportUI()
    options.import_mesh = True
    options.import_as_skeletal = False
    options.import_rigid_mesh = True
    options.import_animations = False
    options.import_materials = False
    options.import_textures = False
    options.static_mesh_import_data.combine_meshes = True
    options.static_mesh_import_data.generate_lightmap_u_vs = True
    options.static_mesh_import_data.transform_vertex_to_absolute = False
    options.static_mesh_import_data.bake_pivot_in_vertex = False
    options.static_mesh_import_data.convert_scene = True
    options.static_mesh_import_data.convert_scene_unit = False
    options.static_mesh_import_data.import_uniform_scale = 1.0
    options.static_mesh_import_data.force_front_x_axis = False
    options.static_mesh_import_data.auto_generate_collision = False
    options.static_mesh_import_data.build_nanite = False
    options.static_mesh_import_data.remove_degenerates = False
    options.static_mesh_import_data.normal_import_method = (
        unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS
    )
    task.options = options
    asset_tools.import_asset_tasks([task])
    imported = list(task.get_objects())
    meshes = [
        item for item in imported if isinstance(item, unreal.StaticMesh)
    ]
    if len(meshes) != 1:
        raise RuntimeError(
            f"Expected one StaticMesh from {filename}, found {len(meshes)}"
        )
    return meshes[0]


def import_texture(filename):
    role = "color"
    lowered = filename.name.lower()
    if "normal" in lowered:
        role = "normal"
    elif "metallicroughness" in lowered:
        role = "mask"
    elif "ground_ao" in lowered:
        role = "mask"

    asset_name = f"T_V02_{safe_name(filename.stem)}"
    task = unreal.AssetImportTask()
    task.filename = str(filename)
    task.destination_path = TEXTURE_PATH
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    asset_tools.import_asset_tasks([task])
    textures = [
        item for item in task.get_objects()
        if isinstance(item, unreal.Texture2D)
    ]
    if len(textures) != 1:
        raise RuntimeError(
            f"Expected one texture from {filename}, found {len(textures)}"
        )
    texture = textures[0]
    texture.set_editor_property("srgb", role == "color")
    if role == "normal":
        compression = unreal.TextureCompressionSettings.TC_NORMALMAP
    elif role == "mask":
        compression = unreal.TextureCompressionSettings.TC_MASKS
    else:
        compression = unreal.TextureCompressionSettings.TC_DEFAULT
    texture.set_editor_property("compression_settings", compression)
    asset_library.save_loaded_asset(texture, only_if_is_dirty=True)
    return asset_name, texture


def material_parent_for(source_material, requested):
    if source_material == "wheel_M":
        return "MM_VehicleMetal"
    return requested


def create_material_instances(mapping):
    textures = {}
    texture_rows = []
    for filename in sorted(TEXTURE_DIR.iterdir()):
        if filename.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            continue
        asset_name, texture = import_texture(filename)
        textures[filename.name] = texture
        texture_rows.append(
            {
                "source": str(filename),
                "asset": texture.get_path_name(),
            }
        )

    instances = {}
    material_rows = []
    for source_material, spec in mapping["textureSets"].items():
        instance_name = spec["materialInstance"]
        asset_path = f"{MATERIAL_PATH}/{instance_name}"
        if asset_library.does_asset_exist(asset_path):
            asset_library.delete_asset(asset_path)
        instance = asset_tools.create_asset(
            instance_name,
            MATERIAL_PATH,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )
        if not isinstance(instance, unreal.MaterialInstanceConstant):
            raise RuntimeError(f"Unable to create {instance_name}")

        parent_name = material_parent_for(
            source_material,
            spec["parentMaterial"],
        )
        parent_path = f"{MASTER_PATH}/{parent_name}.{parent_name}"
        parent = asset_library.load_asset(parent_path)
        if not isinstance(parent, unreal.Material):
            raise RuntimeError(f"Missing material parent {parent_path}")
        material_library.set_material_instance_parent(instance, parent)

        overrides = instance.get_editor_property("base_property_overrides")
        overrides.set_editor_property("two_sided", True)
        instance.set_editor_property("base_property_overrides", overrides)
        material_library.set_material_instance_vector_parameter_value(
            instance,
            "BaseColorTint",
            unreal.LinearColor(1.0, 1.0, 1.0, 1.0),
        )

        base_name = spec["baseColor"]
        normal_name = spec["normal"]
        mask_name = spec["metallicRoughness"]
        if base_name not in textures or normal_name not in textures:
            raise RuntimeError(f"Missing PBR maps for {source_material}")
        material_library.set_material_instance_texture_parameter_value(
            instance,
            "BaseColorTexture",
            textures[base_name],
        )
        material_library.set_material_instance_texture_parameter_value(
            instance,
            "NormalTexture",
            textures[normal_name],
        )
        assignments = {
            "BaseColorTexture": textures[base_name].get_path_name(),
            "NormalTexture": textures[normal_name].get_path_name(),
        }
        if parent_name == "MM_VehicleGlass":
            material_library.set_material_instance_scalar_parameter_value(
                instance,
                "Opacity",
                0.28,
            )
        else:
            if mask_name not in textures:
                raise RuntimeError(f"Missing mask map for {source_material}")
            material_library.set_material_instance_texture_parameter_value(
                instance,
                "ORMTexture",
                textures[mask_name],
            )
            assignments["ORMTexture"] = textures[mask_name].get_path_name()
        asset_library.save_loaded_asset(instance, only_if_is_dirty=True)
        instances[source_material] = instance
        material_rows.append(
            {
                "sourceMaterial": source_material,
                "instance": instance.get_path_name(),
                "parent": parent.get_path_name(),
                "textures": assignments,
            }
        )
    return instances, texture_rows, material_rows


def set_mesh_materials(mesh, part_name, mapping, instances):
    slots = mapping["parts"][part_name]["usedSlots"]
    slot_count = static_mesh_subsystem.get_number_materials(mesh)
    expected_count = mapping["parts"][part_name]["slotCount"]
    if slot_count != expected_count:
        raise RuntimeError(
            f"{part_name} slot mismatch: UE={slot_count}, "
            f"source={expected_count}"
        )
    assignments = []
    for slot in slots:
        index = int(slot["index"])
        source_material = slot["sourceMaterial"]
        instance = instances[source_material]
        mesh.set_material(index, instance)
        assignments.append(
            {
                "slot": index,
                "sourceMaterial": source_material,
                "instance": instance.get_path_name(),
            }
        )
    asset_library.save_loaded_asset(mesh, only_if_is_dirty=True)
    return assignments


def mesh_record(mesh):
    bounds = mesh.get_bounding_box()
    return {
        "path": mesh.get_path_name(),
        "vertices": mesh.get_num_vertices(0),
        "triangles": mesh.get_num_triangles(0),
        "materials": static_mesh_subsystem.get_number_materials(mesh),
        "lodCount": static_mesh_subsystem.get_lod_count(mesh),
        "boundsCm": {
            "min": [
                round(float(bounds.min.x), 3),
                round(float(bounds.min.y), 3),
                round(float(bounds.min.z), 3),
            ],
            "max": [
                round(float(bounds.max.x), 3),
                round(float(bounds.max.y), 3),
                round(float(bounds.max.z), 3),
            ],
        },
    }


def build_collision(mesh):
    static_mesh_subsystem.remove_collisions(mesh)
    body_setup = mesh.get_editor_property("body_setup")
    body_setup.modify()
    aggregate = body_setup.get_editor_property("agg_geom")
    box_specs = (
        (
            "V02_COL_Chassis",
            (0.338, 0.0, 48.0),
            (540.065, 210.055, 68.0),
        ),
        (
            "V02_COL_Cabin",
            (-9.662, 0.0, 102.0),
            (258.543, 183.240, 62.0),
        ),
        (
            "V02_COL_Front",
            (257.607, 0.0, 46.0),
            (58.0, 201.117, 58.0),
        ),
        (
            "V02_COL_Rear",
            (-256.930, 0.0, 51.0),
            (58.0, 205.536, 66.0),
        ),
    )
    boxes = []
    box_rows = []
    for name, center, dimensions in box_specs:
        box = unreal.KBoxElem()
        box.set_editor_property("name", name)
        box.set_editor_property("center", unreal.Vector(*center))
        box.set_editor_property("x", dimensions[0])
        box.set_editor_property("y", dimensions[1])
        box.set_editor_property("z", dimensions[2])
        box.set_editor_property(
            "collision_enabled",
            unreal.CollisionEnabled.QUERY_AND_PHYSICS,
        )
        box.set_editor_property("contribute_to_mass", True)
        boxes.append(box)
        box_rows.append(
            {
                "name": name,
                "center": list(center),
                "dimensions": list(dimensions),
            }
        )
    aggregate.set_editor_property("box_elems", boxes)
    aggregate.set_editor_property("convex_elems", [])
    body_setup.set_editor_property("agg_geom", aggregate)
    body_setup.set_editor_property(
        "collision_trace_flag",
        unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX,
    )
    asset_library.save_loaded_asset(mesh, False)
    saved_setup = mesh.get_editor_property("body_setup")
    saved_aggregate = saved_setup.get_editor_property("agg_geom")
    saved_boxes = list(
        saved_aggregate.get_editor_property("box_elems")
    )
    saved_convex = list(
        saved_aggregate.get_editor_property("convex_elems")
    )
    if len(saved_boxes) != 4 or saved_convex:
        raise RuntimeError("Collision proxy did not persist four boxes")
    return box_rows


def main():
    for directory in (
        BASE_PATH,
        MESH_PATH,
        COLLISION_PATH,
        MATERIAL_PATH,
        TEXTURE_PATH,
    ):
        ensure_directory(directory)

    if not MAPPING_FILE.is_file():
        raise RuntimeError(f"Missing material mapping: {MAPPING_FILE}")
    mapping = json.loads(MAPPING_FILE.read_text(encoding="utf-8"))
    if mapping.get("status") != "PASS":
        raise RuntimeError("Material mapping is not PASS")

    report = {
        "assetId": "V02",
        "engineVersion": unreal.SystemLibrary.get_engine_version(),
        "sourceDirectory": str(SOURCE_DIR),
        "basePath": BASE_PATH,
        "meshes": {},
        "lods": {},
        "materialAssignments": {},
        "materials": [],
        "textures": [],
        "collision": {},
        "status": "IN_PROGRESS",
    }

    for part_name in PARTS:
        asset_name = f"SM_V02_{part_name}"
        mesh = import_fbx(
            FBX_DIR / f"{asset_name}.fbx",
            MESH_PATH,
            asset_name,
        )
        report["meshes"][part_name] = mesh_record(mesh)

    for part_name in PARTS:
        asset_name = f"SM_V02_{part_name}"
        mesh = asset_library.load_asset(f"{MESH_PATH}/{asset_name}")
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Unable to load {asset_name}")
        rows = {}
        for lod_index, suffix in ((1, "LOD1"), (2, "LOD2")):
            filename = FBX_DIR / f"{asset_name}_{suffix}.fbx"
            assigned = static_mesh_subsystem.import_lod(
                mesh,
                lod_index,
                str(filename),
            )
            rows[suffix] = {
                "file": str(filename),
                "assignedIndex": assigned,
                "triangles": mesh.get_num_triangles(lod_index),
            }
        rows["lodCount"] = static_mesh_subsystem.get_lod_count(mesh)
        if rows["lodCount"] != 3:
            raise RuntimeError(f"{part_name} LOD count {rows['lodCount']}")
        asset_library.save_loaded_asset(mesh, only_if_is_dirty=True)
        report["lods"][part_name] = rows

    instances, texture_rows, material_rows = create_material_instances(
        mapping
    )
    report["textures"] = texture_rows
    report["materials"] = material_rows

    for part_name in PARTS:
        asset_name = f"SM_V02_{part_name}"
        mesh = asset_library.load_asset(f"{MESH_PATH}/{asset_name}")
        report["materialAssignments"][part_name] = set_mesh_materials(
            mesh,
            part_name,
            mapping,
            instances,
        )
        report["meshes"][part_name] = mesh_record(mesh)

    collision_mesh = import_fbx(
        FBX_DIR / "SM_V02_Collision.fbx",
        COLLISION_PATH,
        "SM_V02_Collision",
    )
    basic_material = asset_library.load_asset(
        "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
    )
    if not isinstance(basic_material, unreal.Material):
        raise RuntimeError("BasicShapeMaterial is unavailable")
    slot_count = static_mesh_subsystem.get_number_materials(collision_mesh)
    for index in range(slot_count):
        collision_mesh.set_material(index, basic_material)
    collision_rows = build_collision(collision_mesh)
    asset_library.save_loaded_asset(collision_mesh, only_if_is_dirty=True)
    report["collision"] = {
        **mesh_record(collision_mesh),
        "simpleBoxes": collision_rows,
        "simpleBoxCount": len(collision_rows),
        "collisionPolicy": "TECHNICAL_PROXY_PENDING_C_VALIDATION",
    }

    failures = []
    if len(report["meshes"]) != 12:
        failures.append("mesh count")
    if len(report["lods"]) != 12:
        failures.append("LOD part count")
    if len(report["materialAssignments"]) != 12:
        failures.append("material binding count")
    if len(report["materials"]) != 6:
        failures.append("material instance count")
    if len(report["textures"]) != 19:
        failures.append("texture count")
    if report["collision"]["triangles"] != 48:
        failures.append("collision triangles")
    if report["collision"]["simpleBoxCount"] != 4:
        failures.append("collision box count")
    if any(
        item["lodCount"] != 3 for item in report["lods"].values()
    ):
        failures.append("LOD count")

    report["failures"] = failures
    report["status"] = "PASS" if not failures else "FAIL"
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"V02_UE_IMPORT={report['status']} report={REPORT_FILE}"
    )
    if failures:
        raise RuntimeError(f"V02 import failed: {failures}")


unreal.SystemLibrary.execute_console_command(
    None,
    "Interchange.FeatureFlags.Import.FBX 0",
)
main()
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
