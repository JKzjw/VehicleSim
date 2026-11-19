import json
import os

import unreal


def public_names(obj):
    return sorted(name for name in dir(obj) if not name.startswith("_"))


report = {
    "FbxImportUI": public_names(unreal.FbxImportUI),
    "FbxStaticMeshImportData": public_names(unreal.FbxStaticMeshImportData),
    "AssetImportTask": public_names(unreal.AssetImportTask),
    "StaticMeshEditorSubsystem": public_names(unreal.StaticMeshEditorSubsystem),
    "EditorStaticMeshLibrary": public_names(unreal.EditorStaticMeshLibrary),
    "MaterialEditingLibrary": public_names(unreal.MaterialEditingLibrary),
    "MaterialSearchLocation": public_names(unreal.MaterialSearchLocation),
    "methodDocs": {
        "import_lod": unreal.StaticMeshEditorSubsystem.import_lod.__doc__,
        "set_lod_from_static_mesh": unreal.StaticMeshEditorSubsystem.set_lod_from_static_mesh.__doc__,
        "add_simple_collisions": unreal.StaticMeshEditorSubsystem.add_simple_collisions.__doc__,
        "set_convex_decomposition_collisions": unreal.StaticMeshEditorSubsystem.set_convex_decomposition_collisions.__doc__,
    },
}

report_path = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "api-inspection.json",
)
os.makedirs(os.path.dirname(report_path), exist_ok=True)
with open(report_path, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V04_API_INSPECTION_OK")
