import json
import os

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
MESH_PATH = (
    "/Game/VehicleSim/Art/Scenes/S03_Showroom/Collision/"
    "SM_S03_Collision.SM_S03_Collision"
)
MATERIAL_PATH = (
    "/Game/VehicleSim/Art/Scenes/S03_Showroom/Collision/"
    "MI_S03_CollisionPreview.MI_S03_CollisionPreview"
)
PROJECT_DIR = unreal.Paths.project_dir()
REPORT_PATH = os.path.join(
    PROJECT_DIR, "Saved", "S03", "S03LoadRepairVerification.json"
)


def main():
    editor_asset = unreal.EditorAssetLibrary
    results = {
        "status": "FAIL",
        "engineVersion": unreal.SystemLibrary.get_engine_version(),
        "levelPresent": editor_asset.does_asset_exist(LEVEL_PATH),
        "collisionMeshPresent": editor_asset.does_asset_exist(MESH_PATH),
        "collisionMaterialPresent": editor_asset.does_asset_exist(MATERIAL_PATH),
        "levelLoaded": False,
        "levelActorCount": 0,
        "missingDependencies": [],
    }

    if not all(
        (
            results["levelPresent"],
            results["collisionMeshPresent"],
            results["collisionMaterialPresent"],
        )
    ):
        raise RuntimeError("A required S03 asset is missing")

    level_subsystem = unreal.get_editor_subsystem(
        unreal.LevelEditorSubsystem
    )
    results["levelLoaded"] = bool(level_subsystem.load_level(LEVEL_PATH))
    if not results["levelLoaded"]:
        raise RuntimeError(f"Failed to load {LEVEL_PATH}")

    actor_subsystem = unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem
    )
    results["levelActorCount"] = len(
        actor_subsystem.get_all_level_actors()
    )

    asset_registry = unreal.AssetRegistryHelpers.get_asset_registry()
    dependencies = asset_registry.get_dependencies(
        unreal.Name(
            "/Game/VehicleSim/Art/Scenes/S03_Showroom/"
            "L_S03_Showroom.L_S03_Showroom"
        ),
        unreal.AssetRegistryDependencyOptions(
            include_soft_package_references=True,
            include_hard_package_references=True,
            include_searchable_names=False,
            include_soft_management_references=False,
        ),
    )
    for dependency in dependencies or []:
        dependency_path = str(dependency)
        if (
            dependency_path.startswith("/Game/")
            and not editor_asset.does_asset_exist(dependency_path)
        ):
            results["missingDependencies"].append(dependency_path)

    results["status"] = (
        "PASS"
        if not results["missingDependencies"]
        and results["levelActorCount"] > 0
        else "FAIL"
    )
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(results, handle, ensure_ascii=False, indent=2)
    unreal.log(f"S03_LOAD_REPAIR_VERIFY_OK={REPORT_PATH}")


main()
