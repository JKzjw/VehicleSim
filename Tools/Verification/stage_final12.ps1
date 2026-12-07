$ErrorActionPreference = 'Stop'

$projectRoot = 'C:\Users\lhjnc\Documents\Codex\2026-12-05\g1-c-b-s03-verify\work\VehicleSim_g1_final_v05fix'
$engineRoot = 'E:\UE_5.8'
$cookedRoot = Join-Path $projectRoot 'Saved\Cooked\Windows'
$stageRoot = Join-Path $projectRoot 'Saved\StagedBuilds\Windows'
$archiveRoot = Join-Path $projectRoot 'Saved\Package_Final12\Windows'
$projectBinaries = Join-Path $projectRoot 'Binaries\Win64'
$engineThirdParty = Join-Path $engineRoot 'Engine\Binaries\ThirdParty'
$engineContent = Join-Path $engineRoot 'Engine\Content'
$engineExtras = Join-Path $engineRoot 'Engine\Extras'
$enginePlugins = Join-Path $engineRoot 'Engine\Plugins'

New-Item -ItemType Directory -Path $stageRoot -Force | Out-Null
New-Item -ItemType Directory -Path $archiveRoot -Force | Out-Null

Copy-Item -LiteralPath (Join-Path $cookedRoot 'Engine') -Destination $stageRoot -Recurse -Force
Copy-Item -LiteralPath (Join-Path $cookedRoot 'VehicleSim') -Destination $stageRoot -Recurse -Force

$vehicleSimRoot = Join-Path $stageRoot 'VehicleSim'
$vehicleSimBinaryRoot = Join-Path $vehicleSimRoot 'Binaries\Win64'
$vehicleSimConfigRoot = Join-Path $vehicleSimRoot 'Config'
$engineStageRoot = Join-Path $stageRoot 'Engine'
New-Item -ItemType Directory -Path $vehicleSimBinaryRoot -Force | Out-Null
New-Item -ItemType Directory -Path $vehicleSimConfigRoot -Force | Out-Null

foreach ($fileName in @(
    'VehicleSim.exe',
    'tbb12.dll',
    'tbbmalloc.dll'
)) {
    Copy-Item -LiteralPath (Join-Path $projectBinaries $fileName) -Destination $vehicleSimBinaryRoot -Force
}

foreach ($relativePath in @(
    'D3D12\x64\D3D12Core.dll',
    'D3D12\x64\d3d12SDKLayers.dll'
)) {
    $destination = Join-Path $vehicleSimBinaryRoot $relativePath
    New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $projectBinaries $relativePath) -Destination $destination -Force
}

$directMlDestination = Join-Path $vehicleSimBinaryRoot 'DML\x64\DirectML.dll'
New-Item -ItemType Directory -Path (Split-Path -Parent $directMlDestination) -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $projectBinaries 'DML\x64\DirectML.dll') -Destination $directMlDestination -Force

foreach ($fileName in @('DefaultEngine.ini', 'DefaultGame.ini', 'DefaultInput.ini')) {
    Copy-Item -LiteralPath (Join-Path $projectRoot "Config\$fileName") -Destination $vehicleSimConfigRoot -Force
}
Copy-Item -LiteralPath (Join-Path $projectRoot 'VehicleSim.uproject') -Destination $vehicleSimRoot -Force

$engineRuntimeFiles = @(
    'DbgHelp\dbghelp.dll',
    'MsQuic\v220\win64\msquic.dll',
    'NVIDIA\NVaftermath\Win64\GFSDK_Aftermath_Lib.x64.dll',
    'Ogg\Win64\VS2015\libogg_64.dll',
    'Vorbis\Win64\VS2015\libvorbis_64.dll',
    'Vorbis\Win64\VS2015\libvorbisfile_64.dll',
    'Windows\WinPixEventRuntime\x64\WinPixEventRuntime.dll',
    'Windows\XAudio2_9\x64\xaudio2_9redist.dll',
    'Vulkan\Win64\VkLayer_api_dump.dll',
    'Vulkan\Win64\VkLayer_api_dump.json',
    'Vulkan\Win64\VkLayer_crash_diagnostic.dll',
    'Vulkan\Win64\VkLayer_crash_diagnostic.json',
    'Vulkan\Win64\VkLayer_gfxreconstruct.dll',
    'Vulkan\Win64\VkLayer_gfxreconstruct.json',
    'Vulkan\Win64\VkLayer_khronos_profiles.dll',
    'Vulkan\Win64\VkLayer_khronos_profiles.json',
    'Vulkan\Win64\VkLayer_khronos_shader_object.dll',
    'Vulkan\Win64\VkLayer_khronos_shader_object.json',
    'Vulkan\Win64\VkLayer_khronos_synchronization2.dll',
    'Vulkan\Win64\VkLayer_khronos_synchronization2.json',
    'Vulkan\Win64\VkLayer_khronos_validation.dll',
    'Vulkan\Win64\VkLayer_khronos_validation.json'
)

foreach ($relativePath in $engineRuntimeFiles) {
    $source = Join-Path $engineThirdParty $relativePath
    $destination = Join-Path $engineStageRoot "Binaries\ThirdParty\$relativePath"
    New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
    Copy-Item -LiteralPath $source -Destination $destination -Force
}

$engineContentFiles = @(
    'Renderer\TessellationTable.bin',
    'Slate\Cursor\invisible.cur',
    'SlateDebug\Fonts\LastResort.tps',
    'SlateDebug\Fonts\LastResort.ttf'
)

foreach ($relativePath in $engineContentFiles) {
    $source = Join-Path $engineContent $relativePath
    $destination = Join-Path $engineStageRoot "Content\$relativePath"
    New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
    Copy-Item -LiteralPath $source -Destination $destination -Force
}

Copy-Item -LiteralPath (Join-Path $engineContent 'Internationalization') -Destination (Join-Path $engineStageRoot 'Content') -Recurse -Force

foreach ($fileName in @(
    'GPUDumpViewer.html',
    'OpenGPUDumpViewer.bat',
    'OpenGPUDumpViewer.sh'
)) {
    $destination = Join-Path $engineStageRoot "Extras\GPUDumpViewer\$fileName"
    New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $engineExtras "GPUDumpViewer\$fileName") -Destination $destination -Force
}

$onnxDestination = Join-Path $engineStageRoot 'Plugins\NNE\NNERuntimeORT\Binaries\ThirdParty\Onnxruntime\Win64\onnxruntime.dll'
New-Item -ItemType Directory -Path (Split-Path -Parent $onnxDestination) -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $enginePlugins 'NNE\NNERuntimeORT\Binaries\ThirdParty\Onnxruntime\Win64\onnxruntime.dll') -Destination $onnxDestination -Force

New-Item -ItemType Directory -Path (Join-Path $engineStageRoot 'Config') -Force | Out-Null
Copy-Item -Path (Join-Path $engineRoot 'Engine\Config\*') -Destination (Join-Path $engineStageRoot 'Config') -Recurse -Force
New-Item -ItemType File -Path (Join-Path $engineStageRoot 'Config\StagedBuild_VehicleSim.ini') -Force | Out-Null

$pluginIniFiles = Get-ChildItem -LiteralPath $enginePlugins -Recurse -File -Filter '*.ini'
$pluginDescriptorFiles = Get-ChildItem -LiteralPath $enginePlugins -Recurse -File -Filter '*.uplugin'
foreach ($file in $pluginIniFiles + $pluginDescriptorFiles) {
    $relativePath = $file.FullName.Substring($enginePlugins.Length).TrimStart('\')
    $destination = Join-Path $engineStageRoot "Plugins\$relativePath"
    New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
    Copy-Item -LiteralPath $file.FullName -Destination $destination -Force
}

Copy-Item -LiteralPath (Join-Path $engineRoot 'Engine\Source\ThirdParty\Licenses\NOTICES.txt') -Destination (Join-Path $stageRoot 'NOTICES.txt') -Force

$launcherPath = Join-Path $stageRoot 'Launch_VehicleSim.bat'
@'
@echo off
cd /d "%~dp0VehicleSim\Binaries\Win64"
start "" VehicleSim.exe "..\..\VehicleSim.uproject" -game /Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom -windowed -ResX=1920 -ResY=1080 -ForceRes
'@ | Set-Content -LiteralPath $launcherPath -Encoding ascii

Copy-Item -Path (Join-Path $stageRoot '*') -Destination $archiveRoot -Recurse -Force

$files = Get-ChildItem -LiteralPath $archiveRoot -Recurse -File |
    Sort-Object FullName
$totalBytes = ($files | Measure-Object -Property Length -Sum).Sum
[pscustomobject]@{
    StageRoot = $stageRoot
    ArchiveRoot = $archiveRoot
    FileCount = $files.Count
    TotalBytes = $totalBytes
} | Format-List
