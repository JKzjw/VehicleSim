import unreal


asset_library = unreal.EditorAssetLibrary
BASE = "/Game/VehicleSim/Art/Vehicles/V05_SportsCar"
DIRECTORIES = (
    f"{BASE}/Meshes",
    f"{BASE}/Collision",
    f"{BASE}/Materials",
    f"{BASE}/Textures",
    f"{BASE}/LODSources",
)

for directory in DIRECTORIES:
    if asset_library.does_directory_exist(directory):
        deleted = asset_library.delete_directory(directory)
        unreal.log(f"V05_CLEANUP={directory} deleted={deleted}")

unreal.log("V05_CLEANUP_DONE")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
