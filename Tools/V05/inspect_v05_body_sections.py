import json
from pathlib import Path

import unreal


PROJECT_ROOT = Path(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
)
REPORT_PATH = PROJECT_ROOT / "Saved" / "V05" / "body_section_inspection.json"
BODY_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/"
    "Meshes/SM_V05_Body.SM_V05_Body"
)

body = unreal.EditorAssetLibrary.load_asset(BODY_PATH)
if not isinstance(body, unreal.StaticMesh):
    raise RuntimeError(f"Unable to load {BODY_PATH}")
description = body.get_static_mesh_description(0)

section_methods = sorted(
    name for name in dir(body)
    if "section" in name.lower() or "material" in name.lower()
)
description_docs = {
    name: str(getattr(description, name).__doc__)
    for name in (
        "get_polygon_group_count",
        "get_polygon_group_polygons",
        "get_polygon_polygon_group",
        "get_polygon_vertices",
        "get_vertex_position",
        "get_triangle_polygon_group",
        "get_triangle_vertices",
    )
}
sections = []
for section_index in range(body.get_num_sections(0)):
    row = {
        "section": section_index,
    }
    sections.append(row)

group_bounds = []
for group_index in range(description.get_polygon_group_count()):
    entry = {
        "groupIndex": group_index,
        "materialSlotName": str(
            body.static_materials[group_index].material_slot_name
        )
        if group_index < len(body.static_materials)
        and body.static_materials[group_index]
        else None,
    }
    try:
        group_id = unreal.PolygonGroupID(group_index)
        polygons = description.get_polygon_group_polygons(group_id)
        minimum = None
        maximum = None
        for polygon_id in polygons:
            for vertex_id in description.get_polygon_vertices(polygon_id):
                position = description.get_vertex_position(vertex_id)
                if minimum is None:
                    minimum = [position.x, position.y, position.z]
                    maximum = [position.x, position.y, position.z]
                else:
                    minimum[0] = min(minimum[0], position.x)
                    minimum[1] = min(minimum[1], position.y)
                    minimum[2] = min(minimum[2], position.z)
                    maximum[0] = max(maximum[0], position.x)
                    maximum[1] = max(maximum[1], position.y)
                    maximum[2] = max(maximum[2], position.z)
        entry["polygonCount"] = len(polygons)
        entry["minimum"] = minimum
        entry["maximum"] = maximum
    except Exception as error:
        entry["error"] = str(error)
    group_bounds.append(entry)

REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(
    json.dumps(
        {
            "body": BODY_PATH,
            "sectionCount": body.get_num_sections(0),
            "sectionMethods": section_methods,
            "allMethods": sorted(dir(body)),
            "descriptionMethods": sorted(dir(description)),
            "descriptionDocs": description_docs,
            "sections": sections,
            "groupBounds": group_bounds,
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
unreal.log(f"V05_BODY_SECTION_INSPECTION={REPORT_PATH}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
