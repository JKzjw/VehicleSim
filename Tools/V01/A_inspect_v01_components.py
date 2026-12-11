import json
from pathlib import Path

import unreal


BLUEPRINT = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01"
REPORT = Path(
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Baird_Taxicab\04_加工模型"
    r"\V01_Component_Inspection.json"
)


def transform_json(transform):
    location = transform.translation
    rotation = transform.rotation.rotator()
    scale = transform.scale3d
    return {
        "location": [location.x, location.y, location.z],
        "rotation": [rotation.pitch, rotation.yaw, rotation.roll],
        "scale": [scale.x, scale.y, scale.z],
    }


def main():
    blueprint = unreal.EditorAssetLibrary.load_asset(BLUEPRINT)
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = unreal.get_default_object(generated_class)
    rows = {}
    for component in cdo.get_components_by_class(unreal.SceneComponent):
        owner = component.get_attach_parent()
        mesh = None
        if isinstance(component, unreal.StaticMeshComponent):
            mesh = component.get_editor_property("static_mesh")
        mesh_bounds = None
        if isinstance(mesh, unreal.StaticMesh):
            bounds = mesh.get_bounding_box()
            mesh_bounds = {
                "min": [bounds.min.x, bounds.min.y, bounds.min.z],
                "max": [bounds.max.x, bounds.max.y, bounds.max.z],
            }
        rows[component.get_name()] = {
            "class": component.__class__.__name__,
            "parent": owner.get_name() if owner else None,
            "relativeTransform": transform_json(
                component.get_relative_transform()
            ),
            "staticMesh": mesh.get_path_name() if mesh else None,
            "meshBounds": mesh_bounds,
        }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(f"V01_COMPONENT_INSPECTION={REPORT}")


main()
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
