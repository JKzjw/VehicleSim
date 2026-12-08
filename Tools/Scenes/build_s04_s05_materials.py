import json
import os
import re
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
PROJECT_DOCS = Path(unreal.Paths.project_dir()) / "Docs" / "S04_S05"
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ASSET_LIBRARY = unreal.EditorAssetLibrary
MATERIAL_LIBRARY = unreal.MaterialEditingLibrary
STATIC_MESH_SUBSYSTEM = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)

WHITE_TEXTURE = "/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture"
DEFAULT_NORMAL = "/Engine/EngineMaterials/DefaultNormal.DefaultNormal"

SCENES = {
    "S04": {
        "task_dir": TASK_ROOT / "03_场景资产" / "S04_桥梁",
        "base_path": "/Game/VehicleSim/Art/Scenes/S04_Bridge",
        "visual_meshes": {
            "visual": "SM_S04_Visual",
            "visual_2": "SM_S04_Visual_2",
        },
        "collision_meshes": [
            "SM_S04_COL_Ground",
            "SM_S04_COL_Bridge",
            "SM_S04_COL_Buildings",
            "SM_S04_COL_Props",
        ],
    },
    "S05": {
        "task_dir": TASK_ROOT / "03_场景资产" / "S05_测试场",
        "base_path": "/Game/VehicleSim/Art/Scenes/S05_TestTrack",
        "visual_meshes": {
            "visual": "SM_S05_Visual",
        },
        "collision_meshes": [
            "SM_S05_COL_Ground",
            "SM_S05_COL_TrackAndStructures",
        ],
    },
}


def ensure_directory(path):
    if not ASSET_LIBRARY.does_directory_exist(path):
        ASSET_LIBRARY.make_directory(path)


def safe_name(value, limit=90):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return (cleaned or "Asset")[:limit]


def split_asset_path(path):
    package_path, asset_name = path.rsplit("/", 1)
    return package_path, asset_name


def create_master(name, base_path, kind):
    asset_path = f"{base_path}/{name}"
    if ASSET_LIBRARY.does_asset_exist(asset_path):
        if not ASSET_LIBRARY.delete_asset(asset_path):
            raise RuntimeError(f"Unable to rebuild {asset_path}")
    material = ASSET_TOOLS.create_asset(
        name,
        base_path,
        unreal.Material,
        unreal.MaterialFactoryNew(),
    )
    if material is None:
        raise RuntimeError(f"Unable to create {asset_path}")
    material.set_editor_property(
        "material_domain", unreal.MaterialDomain.MD_SURFACE
    )
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    material.set_editor_property(
        "shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT
    )
    material.set_editor_property("two_sided", True)

    if kind == "simple":
        color = MATERIAL_LIBRARY.create_material_expression(
            material, unreal.MaterialExpressionVectorParameter, -400, 0
        )
        color.set_editor_property("parameter_name", "BaseColor")
        color.set_editor_property(
            "default_value", unreal.LinearColor(0.20, 0.26, 0.20, 1.0)
        )
        MATERIAL_LIBRARY.connect_material_property(
            color, "RGB", unreal.MaterialProperty.MP_BASE_COLOR
        )
        roughness = MATERIAL_LIBRARY.create_material_expression(
            material, unreal.MaterialExpressionScalarParameter, -400, 180
        )
        roughness.set_editor_property("parameter_name", "Roughness")
        roughness.set_editor_property("default_value", 0.62)
        MATERIAL_LIBRARY.connect_material_property(
            roughness, "", unreal.MaterialProperty.MP_ROUGHNESS
        )
        metallic = MATERIAL_LIBRARY.create_material_expression(
            material, unreal.MaterialExpressionScalarParameter, -400, 300
        )
        metallic.set_editor_property("parameter_name", "Metallic")
        metallic.set_editor_property("default_value", 0.0)
        MATERIAL_LIBRARY.connect_material_property(
            metallic, "", unreal.MaterialProperty.MP_METALLIC
        )
    else:
        base_texture = MATERIAL_LIBRARY.create_material_expression(
            material,
            unreal.MaterialExpressionTextureSampleParameter2D,
            -700,
            -100,
        )
        base_texture.set_editor_property("parameter_name", "BaseColorTexture")
        base_texture.set_editor_property(
            "texture", ASSET_LIBRARY.load_asset(WHITE_TEXTURE)
        )
        if hasattr(unreal, "MaterialSamplerType"):
            base_texture.set_editor_property(
                "sampler_type",
                unreal.MaterialSamplerType.SAMPLERTYPE_COLOR,
            )
        tint = MATERIAL_LIBRARY.create_material_expression(
            material, unreal.MaterialExpressionVectorParameter, -700, 100
        )
        tint.set_editor_property("parameter_name", "BaseColorTint")
        tint.set_editor_property(
            "default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0)
        )
        multiply = MATERIAL_LIBRARY.create_material_expression(
            material, unreal.MaterialExpressionMultiply, -350, 0
        )
        MATERIAL_LIBRARY.connect_material_expressions(
            base_texture, "RGB", multiply, "A"
        )
        MATERIAL_LIBRARY.connect_material_expressions(
            tint, "RGB", multiply, "B"
        )
        MATERIAL_LIBRARY.connect_material_property(
            multiply, "", unreal.MaterialProperty.MP_BASE_COLOR
        )

        if kind in ("pbr_arm", "pbr_rough"):
            normal = MATERIAL_LIBRARY.create_material_expression(
                material,
                unreal.MaterialExpressionTextureSampleParameter2D,
                -700,
                320,
            )
            normal.set_editor_property("parameter_name", "NormalTexture")
            normal.set_editor_property(
                "texture", ASSET_LIBRARY.load_asset(DEFAULT_NORMAL)
            )
            if hasattr(unreal, "MaterialSamplerType"):
                normal.set_editor_property(
                    "sampler_type",
                    unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL,
                )
            MATERIAL_LIBRARY.connect_material_property(
                normal, "RGB", unreal.MaterialProperty.MP_NORMAL
            )

        if kind == "pbr_arm":
            orm = MATERIAL_LIBRARY.create_material_expression(
                material,
                unreal.MaterialExpressionTextureSampleParameter2D,
                -700,
                580,
            )
            orm.set_editor_property("parameter_name", "ORMTexture")
            orm.set_editor_property(
                "texture", ASSET_LIBRARY.load_asset(WHITE_TEXTURE)
            )
            if hasattr(unreal, "MaterialSamplerType"):
                orm.set_editor_property(
                    "sampler_type",
                    unreal.MaterialSamplerType.SAMPLERTYPE_COLOR,
                )
            g_mask = MATERIAL_LIBRARY.create_material_expression(
                material, unreal.MaterialExpressionComponentMask, -420, 540
            )
            g_mask.set_editor_property("r", False)
            g_mask.set_editor_property("g", True)
            g_mask.set_editor_property("b", False)
            g_mask.set_editor_property("a", False)
            MATERIAL_LIBRARY.connect_material_expressions(
                orm, "RGB", g_mask, ""
            )
            MATERIAL_LIBRARY.connect_material_property(
                g_mask, "", unreal.MaterialProperty.MP_ROUGHNESS
            )
            b_mask = MATERIAL_LIBRARY.create_material_expression(
                material, unreal.MaterialExpressionComponentMask, -420, 720
            )
            b_mask.set_editor_property("r", False)
            b_mask.set_editor_property("g", False)
            b_mask.set_editor_property("b", True)
            b_mask.set_editor_property("a", False)
            MATERIAL_LIBRARY.connect_material_expressions(
                orm, "RGB", b_mask, ""
            )
            MATERIAL_LIBRARY.connect_material_property(
                b_mask, "", unreal.MaterialProperty.MP_METALLIC
            )
        elif kind == "pbr_rough":
            roughness_tex = MATERIAL_LIBRARY.create_material_expression(
                material,
                unreal.MaterialExpressionTextureSampleParameter2D,
                -700,
                580,
            )
            roughness_tex.set_editor_property(
                "parameter_name", "RoughnessTexture"
            )
            roughness_tex.set_editor_property(
                "texture", ASSET_LIBRARY.load_asset(WHITE_TEXTURE)
            )
            if hasattr(unreal, "MaterialSamplerType"):
                roughness_tex.set_editor_property(
                    "sampler_type",
                    unreal.MaterialSamplerType.SAMPLERTYPE_COLOR,
                )
            r_mask = MATERIAL_LIBRARY.create_material_expression(
                material, unreal.MaterialExpressionComponentMask, -420, 560
            )
            r_mask.set_editor_property("r", True)
            r_mask.set_editor_property("g", False)
            r_mask.set_editor_property("b", False)
            r_mask.set_editor_property("a", False)
            MATERIAL_LIBRARY.connect_material_expressions(
                roughness_tex, "RGB", r_mask, ""
            )
            MATERIAL_LIBRARY.connect_material_property(
                r_mask, "", unreal.MaterialProperty.MP_ROUGHNESS
            )
            metallic = MATERIAL_LIBRARY.create_material_expression(
                material,
                unreal.MaterialExpressionScalarParameter,
                -420,
                750,
            )
            metallic.set_editor_property("parameter_name", "Metallic")
            metallic.set_editor_property("default_value", 0.0)
            MATERIAL_LIBRARY.connect_material_property(
                metallic, "", unreal.MaterialProperty.MP_METALLIC
            )
        else:
            roughness = MATERIAL_LIBRARY.create_material_expression(
                material,
                unreal.MaterialExpressionScalarParameter,
                -350,
                460,
            )
            roughness.set_editor_property("parameter_name", "Roughness")
            roughness.set_editor_property("default_value", 0.62)
            MATERIAL_LIBRARY.connect_material_property(
                roughness, "", unreal.MaterialProperty.MP_ROUGHNESS
            )
            metallic = MATERIAL_LIBRARY.create_material_expression(
                material,
                unreal.MaterialExpressionScalarParameter,
                -350,
                620,
            )
            metallic.set_editor_property("parameter_name", "Metallic")
            metallic.set_editor_property("default_value", 0.0)
            MATERIAL_LIBRARY.connect_material_property(
                metallic, "", unreal.MaterialProperty.MP_METALLIC
            )

    MATERIAL_LIBRARY.layout_material_expressions(material)
    MATERIAL_LIBRARY.recompile_material(material)
    ASSET_LIBRARY.save_loaded_asset(material, only_if_is_dirty=True)
    return material


def texture_asset_name(scene_id, source_path):
    stem = Path(source_path).name
    if stem.lower().endswith(".png"):
        stem = stem[:-4]
    return f"T_{scene_id}_{safe_name(stem, 80)}"


def import_textures(scene_id, texture_path, source_files):
    ensure_directory(texture_path)
    tasks = []
    expected = {}
    for source in sorted(set(source_files)):
        asset_name = texture_asset_name(scene_id, source)
        task = unreal.AssetImportTask()
        task.filename = str(source)
        task.destination_path = texture_path
        task.destination_name = asset_name
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)
        expected[source] = asset_name
    if tasks:
        ASSET_TOOLS.import_asset_tasks(tasks)
    textures = {}
    for source, asset_name in expected.items():
        path = f"{texture_path}/{asset_name}.{asset_name}"
        texture = ASSET_LIBRARY.load_asset(path)
        if not isinstance(texture, unreal.Texture2D):
            raise RuntimeError(f"Texture import failed: {source}")
        lowered = Path(source).name.lower()
        is_color = not any(
            token in lowered
            for token in ("_nor", "nor_gl", "_arm", "_rough", "roughness")
        )
        texture.set_editor_property("srgb", is_color)
        if any(token in lowered for token in ("_nor", "nor_gl", "normal")):
            texture.set_editor_property(
                "compression_settings",
                unreal.TextureCompressionSettings.TC_NORMALMAP,
            )
        elif not is_color:
            texture.set_editor_property(
                "compression_settings",
                unreal.TextureCompressionSettings.TC_MASKS,
            )
        else:
            texture.set_editor_property(
                "compression_settings",
                unreal.TextureCompressionSettings.TC_DEFAULT,
            )
        ASSET_LIBRARY.save_loaded_asset(texture, only_if_is_dirty=True)
        textures[source] = texture
    return textures


def create_instance(
    scene_id,
    material_path,
    asset_name,
    parent,
    texture_roles,
    tint_parameter="BaseColorTint",
    tint=(1.0, 1.0, 1.0, 1.0),
):
    full_path = f"{material_path}/{asset_name}"
    if ASSET_LIBRARY.does_asset_exist(full_path):
        if not ASSET_LIBRARY.delete_asset(full_path):
            raise RuntimeError(f"Unable to rebuild {full_path}")
    instance = ASSET_TOOLS.create_asset(
        asset_name,
        material_path,
        unreal.MaterialInstanceConstant,
        unreal.MaterialInstanceConstantFactoryNew(),
    )
    if instance is None:
        raise RuntimeError(f"Unable to create {full_path}")
    MATERIAL_LIBRARY.set_material_instance_parent(instance, parent)
    MATERIAL_LIBRARY.set_material_instance_vector_parameter_value(
        instance,
        tint_parameter,
        unreal.LinearColor(*tint),
    )
    for parameter, texture in texture_roles.items():
        MATERIAL_LIBRARY.set_material_instance_texture_parameter_value(
            instance, parameter, texture
        )
    ASSET_LIBRARY.save_loaded_asset(instance, only_if_is_dirty=True)
    return instance


def process_scene(scene_id, spec):
    export_report_path = (
        spec["task_dir"] / "07_交接资料" / f"{scene_id}_Unreal写实导出.json"
    )
    export_report = json.loads(export_report_path.read_text(encoding="utf-8"))
    base_path = spec["base_path"]
    mesh_path = f"{base_path}/Meshes"
    collision_path = f"{base_path}/Collision"
    material_path = f"{base_path}/Materials"
    texture_path = f"{base_path}/Textures"
    for path in (
        mesh_path,
        collision_path,
        material_path,
        texture_path,
    ):
        ensure_directory(path)

    source_files = []
    for group in export_report["exports"].values():
        source_files.extend(group.get("stagedTextures", {}).values())
    textures = import_textures(scene_id, texture_path, source_files)

    masters = {
        "base": create_master(
            "M_SceneBaseColor",
            material_path,
            "base",
        ),
        "arm": create_master(
            "M_ScenePBR_ARM",
            material_path,
            "pbr_arm",
        ),
        "rough": create_master(
            "M_ScenePBR_Rough",
            material_path,
            "pbr_rough",
        ),
        "simple": create_master(
            "M_SceneSimple",
            material_path,
            "simple",
        ),
    }

    material_rows = []
    instances_by_group = {}
    for group_name, mesh_name in spec["visual_meshes"].items():
        group = export_report["exports"][group_name]
        entries = group.get("materialTextures", {})
        group_instances = []
        for material_name in group["materials"]:
            entry = entries.get(material_name, {"files": []})
            files = entry.get("files", [])
            base_file = next(
                (
                    filename
                    for filename in files
                    if not any(
                        token in Path(filename).name.lower()
                        for token in (
                            "_nor",
                            "nor_gl",
                            "_arm",
                            "_rough",
                            "roughness",
                        )
                    )
                ),
                files[0] if files else None,
            )
            normal_file = next(
                (
                    filename
                    for filename in files
                    if any(
                        token in Path(filename).name.lower()
                        for token in ("_nor", "nor_gl", "normal")
                    )
                ),
                None,
            )
            arm_file = next(
                (
                    filename
                    for filename in files
                    if "_arm" in Path(filename).name.lower()
                ),
                None,
            )
            rough_file = next(
                (
                    filename
                    for filename in files
                    if any(
                        token in Path(filename).name.lower()
                        for token in ("_rough", "roughness")
                    )
                ),
                None,
            )
            if normal_file and arm_file:
                parent = masters["arm"]
                parent_kind = "pbr_arm"
            elif normal_file and rough_file:
                parent = masters["rough"]
                parent_kind = "pbr_rough"
            elif base_file:
                parent = masters["base"]
                parent_kind = "base"
            else:
                parent = masters["simple"]
                parent_kind = "simple"

            texture_roles = {}
            if base_file:
                texture_roles["BaseColorTexture"] = textures[base_file]
            if normal_file:
                texture_roles["NormalTexture"] = textures[normal_file]
            if arm_file:
                texture_roles["ORMTexture"] = textures[arm_file]
            if rough_file:
                texture_roles["RoughnessTexture"] = textures[rough_file]

            asset_name = f"MI_{scene_id}_{safe_name(material_name, 74)}"
            instance = create_instance(
                scene_id,
                material_path,
                asset_name,
                parent,
                texture_roles,
                tint_parameter=(
                    "BaseColor" if parent_kind == "simple" else "BaseColorTint"
                ),
            )
            group_instances.append(instance)
            material_rows.append(
                {
                    "sourceMaterial": material_name,
                    "instance": instance.get_path_name(),
                    "parentKind": parent_kind,
                    "textures": {
                        parameter: texture.get_path_name()
                        for parameter, texture in texture_roles.items()
                    },
                }
            )
        instances_by_group[group_name] = group_instances

        mesh = ASSET_LIBRARY.load_asset(
            f"{mesh_path}/{mesh_name}.{mesh_name}"
        )
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Missing mesh {mesh_name}")
        try:
            build_settings = mesh.get_editor_property("build_settings")
            build_settings.set_editor_property("build_distance_field", False)
            build_settings.set_editor_property("build_nanite", False)
            mesh.set_editor_property("build_settings", build_settings)
        except Exception as error:
            unreal.log_warning(
                f"Unable to disable distance-field rebuild for "
                f"{mesh_name}: {error}"
            )
        slot_count = STATIC_MESH_SUBSYSTEM.get_number_materials(mesh)
        if slot_count != len(group_instances):
            raise RuntimeError(
                f"{mesh_name} material count mismatch: "
                f"UE={slot_count}, export={len(group_instances)}"
            )
        static_materials = list(
            mesh.get_editor_property("static_materials")
        )
        for slot, instance in zip(static_materials, group_instances):
            slot.set_editor_property("material_interface", instance)
        mesh.set_editor_property("static_materials", static_materials)
        ASSET_LIBRARY.save_loaded_asset(mesh, only_if_is_dirty=True)

    collision_instance = create_instance(
        scene_id,
        collision_path,
        f"MI_{scene_id}_CollisionPreview",
        masters["simple"],
        {},
        tint_parameter="BaseColor",
        tint=(0.12, 0.72, 0.22, 1.0),
    )
    for mesh_name in spec["collision_meshes"]:
        mesh = ASSET_LIBRARY.load_asset(
            f"{collision_path}/{mesh_name}.{mesh_name}"
        )
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Missing collision mesh {mesh_name}")
        static_materials = list(
            mesh.get_editor_property("static_materials")
        )
        for slot in static_materials:
            slot.set_editor_property(
                "material_interface", collision_instance
            )
        mesh.set_editor_property("static_materials", static_materials)
        ASSET_LIBRARY.save_loaded_asset(mesh, only_if_is_dirty=True)

    checks = {}
    for group_name, mesh_name in spec["visual_meshes"].items():
        mesh = ASSET_LIBRARY.load_asset(
            f"{mesh_path}/{mesh_name}.{mesh_name}"
        )
        slot_count = STATIC_MESH_SUBSYSTEM.get_number_materials(mesh)
        missing = [
            index
            for index in range(slot_count)
            if mesh.get_material(index) is None
        ]
        checks[mesh_name] = {
            "slotCount": slot_count,
            "missingSlots": missing,
            "materialSlots": [
                {
                    "slot": index,
                    "material": (
                        mesh.get_material(index).get_path_name()
                        if mesh.get_material(index)
                        else None
                    ),
                }
                for index in range(slot_count)
            ],
        }
    for mesh_name in spec["collision_meshes"]:
        mesh = ASSET_LIBRARY.load_asset(
            f"{collision_path}/{mesh_name}.{mesh_name}"
        )
        slot_count = STATIC_MESH_SUBSYSTEM.get_number_materials(mesh)
        missing = [
            index
            for index in range(slot_count)
            if mesh.get_material(index) is None
        ]
        checks[mesh_name] = {
            "slotCount": slot_count,
            "missingSlots": missing,
        }

    report = {
        "status": (
            "PASS"
            if all(not item["missingSlots"] for item in checks.values())
            else "FAIL"
        ),
        "assetId": scene_id,
        "textureCount": len(textures),
        "materialInstanceCount": len(material_rows) + 1,
        "materialRows": material_rows,
        "collisionMaterial": collision_instance.get_path_name(),
        "meshChecks": checks,
        "engineVersion": unreal.SystemLibrary.get_engine_version(),
        "boundary": (
            "B visual material import only; C owns collision channels, "
            "physics validation, UI and scene Data Asset."
        ),
    }
    task_report = (
        spec["task_dir"] / "07_交接资料" / f"{scene_id}_UE材质与槽位检查.json"
    )
    repo_report = PROJECT_DOCS / f"{scene_id}_UE材质与槽位检查.json"
    task_report.parent.mkdir(parents=True, exist_ok=True)
    repo_report.parent.mkdir(parents=True, exist_ok=True)
    for output in (task_report, repo_report):
        output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    unreal.log(f"{scene_id}_UE_MATERIALS_OK={task_report}")
    return report


results = {
    scene_id: process_scene(scene_id, spec)
    for scene_id, spec in SCENES.items()
}

if any(report["status"] != "PASS" for report in results.values()):
    raise RuntimeError("One or more scene material checks failed")
unreal.log("B_S04_S05_UE_MATERIALS_ALL_OK")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
