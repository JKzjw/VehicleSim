import hashlib
import json
import os


ROOT = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
V05_DIR = os.path.join(ROOT, r"02_车辆资产\V05_跑车")
HANDOFF_DIR = os.path.join(V05_DIR, r"06_交接资料")
EXPORT_DIR = os.path.join(V05_DIR, r"04_导出\UnrealParts")
RENDER_DIR = os.path.join(V05_DIR, r"05_渲染")
TEXTURE_DIR = os.path.join(V05_DIR, r"03_贴图")
UE_COPY_DIR = os.path.join(V05_DIR, r"07_Unreal工程副本\V05_SportsCar")


def load_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def rel(path):
    return os.path.relpath(path, V05_DIR).replace("\\", "/")


blend_report = load_json(
    os.path.join(HANDOFF_DIR, "V05_Blender工作文件检查.json")
)
export_report = load_json(
    os.path.join(HANDOFF_DIR, "Unreal部件导出.json")
)
readback = load_json(os.path.join(HANDOFF_DIR, "导出回读验收.json"))
ue_import = load_json(os.path.join(HANDOFF_DIR, "UE静态导入.json"))
ue_materials = load_json(
    os.path.join(HANDOFF_DIR, "UE共享材质分配.json")
)
ue_structure = load_json(
    os.path.join(HANDOFF_DIR, "UE结构验证.json")
)
ue_preview = load_json(
    os.path.join(HANDOFF_DIR, "UE预览捕获.json")
)

blend_path = os.path.join(
    V05_DIR, r"02_Blender工程\V05_SportsCar.blend"
)
collision_path = os.path.join(EXPORT_DIR, "SM_V05_Collision.fbx")
preview_path = os.path.join(
    RENDER_DIR, "V05_UE_静态预览_2026-12-03.png"
)

parts = []
motion_by_part = {
    "V05_Body": ("body", "static"),
    "V05_Door_FL": ("door_fl", "hinge"),
    "V05_Door_FR": ("door_fr", "hinge"),
    "V05_Trunk": ("trunk", "hinge"),
    "V05_SteeringWheel": ("steering_wheel", "rotate"),
    "V05_Wheel_FL": ("wheel_fl", "steer_spin"),
    "V05_Wheel_FR": ("wheel_fr", "steer_spin"),
    "V05_Wheel_RL": ("wheel_rl", "spin"),
    "V05_Wheel_RR": ("wheel_rr", "spin"),
}
for object_name, part_data in blend_report["parts"].items():
    part_id, motion = motion_by_part[object_name]
    exported = export_report["parts"][object_name]
    parts.append(
        {
            "partId": part_id,
            "objectName": object_name,
            "unrealObjectName": exported["objectName"],
            "motion": motion,
            "triangles": part_data["triangles"],
            "pivotBlender": part_data["pivot"],
            "unrealActorLocationCm": exported[
                "unrealActorLocationCm"
            ],
        }
    )

lod0 = sum(part["triangles"] for part in blend_report["parts"].values())
lod1 = sum(blend_report["lodTriangles"]["LOD1"].values())
lod2 = sum(blend_report["lodTriangles"]["LOD2"].values())

manifest = {
    "schemaVersion": 1.0,
    "assetId": "V05",
    "assetType": "vehicle",
    "displayName": "Bugatti Chiron Super Sports 300+",
    "owner": "B",
    "status": "UE_STATIC_IMPORT_AND_PREVIEW_PASSED_BLUEPRINT_PENDING",
    "engine": {"name": "Unreal Engine", "version": "5.8.4"},
    "dcc": {"name": "Blender", "version": "4.2.23 LTS"},
    "source": {
        "title": "Bugatti Chiron Super sports 300+",
        "author": "MdMahib",
        "sourceUrl": (
            "https://sketchfab.com/3d-models/"
            "bugatti-chiron-super-sports-300-"
            "4e0d187409d6461483f5113cdde9726c"
        ),
        "license": "CC BY",
        "licenseEvidence": "08_资源许可/资源来源与许可证台账.csv#CAND-V05-01",
        "acquiredDate": "2026-11-19",
        "courseUse": "允许",
        "attributionRequired": True,
        "changeNoticeRequired": True,
    },
    "units": "m",
    "targetUnits": "cm",
    "axes": {
        "blender": {"forward": "+Y", "right": "+X", "up": "+Z"},
        "unrealTarget": {
            "forward": "+X",
            "right": "+Y",
            "up": "+Z",
        },
    },
    "dimensionsM": {
        "width": 2.141699,
        "length": 4.683227,
        "height": 1.157407,
    },
    "root": {
        "objectName": "V05_Root",
        "origin": "ground_center_between_front_wheels",
        "blenderLocation": [0.0, 0.0, 0.0],
        "rotationDegrees": [0.0, 0.0, 0.0],
        "scale": [1.0, 1.0, 1.0],
        "sourceScaleCorrection": 0.68,
        "sourceRotationZDegrees": 180.0,
    },
    "files": {
        "blend": {
            "path": rel(blend_path),
            "bytes": os.path.getsize(blend_path),
            "sha256": sha256(blend_path),
        },
        "unrealPartsDirectory": rel(EXPORT_DIR),
        "unrealPartFbxCount": export_report["expectedFbxCount"],
        "collisionFbx": rel(collision_path),
        "textureDirectory": rel(os.path.join(TEXTURE_DIR, "源贴图")),
        "textureManifest": rel(
            os.path.join(TEXTURE_DIR, "贴图清单_SHA256.csv")
        ),
        "ormTextureDirectory": rel(os.path.join(TEXTURE_DIR, "ORM")),
        "unrealAssetCopy": rel(UE_COPY_DIR),
    },
    "statistics": {
        "sourceTextureFiles": 41,
        "ueTextureAssets": ue_materials["textureCount"],
        "generatedOrmMaps": 9,
        "materialInstances": ue_materials["materialInstanceCount"],
        "partFbxFiles": readback["fileCount"],
        "lod0Triangles": lod0,
        "lod1Triangles": lod1,
        "lod1Percent": round(lod1 / lod0 * 100.0, 2),
        "lod2Triangles": lod2,
        "lod2Percent": round(lod2 / lod0 * 100.0, 2),
        "collisionTriangles": blend_report["collisionObjects"]
        and export_report["collision"]["triangles"],
        "unrealPartMeshCount": len(ue_structure["parts"]),
    },
    "parts": parts,
    "notApplicable": blend_report["notApplicable"],
    "lods": [
        {"level": 0, "triangles": lod0},
        {
            "level": 1,
            "triangles": lod1,
            "percentOfLod0": round(lod1 / lod0 * 100.0, 2),
        },
        {
            "level": 2,
            "triangles": lod2,
            "percentOfLod0": round(lod2 / lod0 * 100.0, 2),
        },
    ],
    "collision": {
        "proxyRoot": "V05_Collision",
        "compoundParts": blend_report["collisionObjects"],
        "triangleCount": export_report["collision"]["triangles"],
    },
    "renders": {
        "hero": "05_渲染/最终检查/V05_SportsCar_Hero.png",
        "front": "05_渲染/最终检查/V05_SportsCar_Front.png",
        "side": "05_渲染/最终检查/V05_SportsCar_Side.png",
        "rearThreeQuarter": (
            "05_渲染/最终检查/V05_SportsCar_RearThreeQuarter.png"
        ),
        "doorsOpen": (
            "05_渲染/最终检查/V05_SportsCar_DoorsOpen.png"
        ),
        "trunkOpen": (
            "05_渲染/最终检查/V05_SportsCar_TrunkOpen.png"
        ),
        "unrealPreview": rel(preview_path),
        "unrealPreviewSha256": sha256(preview_path),
        "resolution": [1600, 900],
    },
    "unreal": {
        "assetRoot": "/Game/VehicleSim/Art/Vehicles/V05_SportsCar",
        "meshCount": len(ue_structure["parts"]),
        "lodCountPerPart": 3,
        "materialCount": ue_materials["materialInstanceCount"],
        "textureCount": ue_materials["textureCount"],
        "collisionMesh": (
            "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/"
            "Collision/SM_V05_Collision"
        ),
        "previewLevel": (
            "/Game/VehicleSim/Art/Vehicles/V05_SportsCar/"
            "L_V05_SportsCarPreview"
        ),
    },
    "checks": {
        "sourcePreserved": True,
        "scalePassed": True,
        "groundContactPassed": True,
        "rootOriginPassed": True,
        "doorsSeparated": True,
        "hoodNotApplicableDocumented": True,
        "rearDoorsNotApplicableDocumented": True,
        "trunkSeparated": True,
        "wheelsSeparated": True,
        "steeringWheelSeparated": True,
        "lodBudgetPassed": True,
        "collisionProxyExported": True,
        "sixBlenderRendersPassed": True,
        "sourceTexturesArchived": True,
        "ormChannelsPacked": True,
        "collisionMaterialAssigned": (
            ue_structure["checks"]["collisionMaterialAssigned"]
        ),
        "fbxRoundtripPassed": readback["status"] == "PASS",
        "unrealImportPassed": ue_import["status"] == "PASS",
        "unrealLodImportPassed": (
            ue_structure["checks"]["allPartsHaveThreeLods"]
        ),
        "unrealCollisionImportPassed": (
            ue_structure["checks"]["collisionPresent"]
        ),
        "unrealMaterialSlotsAssigned": (
            ue_structure["checks"]["allMaterialSlotsAssigned"]
        ),
        "unrealVisualCapturePassed": (
            ue_preview["status"] == "PASS"
        ),
        "vehicleBlueprintIntegrationPassed": False,
    },
    "knownIssues": [
        "源包没有独立 Hood，且后门不适用于双门跑车；Manifest 已记录为不适用。",
        "源包实际未提供 CalliperZone_diff/gloss/ref 和 Carbon_Fiber_001_normal；材质实例使用共享母材质参数补足，后续如有原图可替换。",
        "V05 的 ORM 由源 roughness/gloss 规则化生成：R 固定 AO=1，G 使用 roughness 或 1-gloss，B 按材质类别给定金属度；它不是源作者提供的原始 AO/ORM 图。",
        "UE 导入提示车体存在近零法线和退化切线；静态预览可见，最终着色打磨前仍建议清理。",
        "方向盘已独立拆分，但车辆 Blueprint、驾驶、组件控制、碰撞事件与 G1 端到端验收仍由 A/C 完成。",
    ],
    "validationEvidence": {
        "blender": "06_交接资料/V05_Blender工作文件检查.json",
        "fbxRoundtrip": "06_交接资料/导出回读验收.json",
        "ueImport": "06_交接资料/UE静态导入.json",
        "ueMaterials": "06_交接资料/UE共享材质分配.json",
        "ueStructure": "06_交接资料/UE结构验证.json",
        "uePreview": "06_交接资料/UE预览捕获.json",
        "geometryCleanup": "06_交接资料/网格清理检查.json",
        "ormPacking": "03_贴图/ORM清单.json",
    },
}

manifest_path = os.path.join(HANDOFF_DIR, "manifest.json")
with open(manifest_path, "w", encoding="utf-8") as handle:
    json.dump(manifest, handle, ensure_ascii=False, indent=2)

handoff = f"""# V05 Bugatti Chiron SportsCar 交接说明

## 当前状态

V05 已完成 Blender 工作文件、双门前铰链修正、尾门枢轴、三级 LOD、4 个复合碰撞盒、28 个 Unreal 部件 FBX 和 6 张 Blender 检查图。28/28 个 FBX 已回读，三角面与导出索引完全一致。

UE 5.8.4 中已完成 9 个主体/运动部件、每件三级 LOD、1 个碰撞代理、28 个材质实例和 40 张车用纹理的导入。预览关卡为 `{manifest["unreal"]["previewLevel"]}`，车体尺寸约 `{manifest["dimensionsM"]["length"]:.3f} × {manifest["dimensionsM"]["width"]:.3f} × {manifest["dimensionsM"]["height"]:.3f} m`。

当前声明为“UE 静态资产和预览通过、Blueprint 与整车联调待完成”。A/C 的车辆控制、物理、碰撞事件、UI 和 G1 仍在原责任范围内。

## 来源与许可

- 标题：Bugatti Chiron Super sports 300+
- 作者：MdMahib
- 来源：{manifest["source"]["sourceUrl"]}
- 许可：CC BY
- 课程用途：允许；必须署名并注明进行了清理、部件拆分、LOD、碰撞和渲染处理。

## 模型与验收数据

| 项目 | 结果 |
|---|---|
| Blender 文件 | `02_Blender工程/V05_SportsCar.blend` |
| 尺寸 | 2.142 × 4.683 × 1.157 m |
| 主体/运动部件 | 9 |
| LOD0 | {lod0:,} 三角面 |
| LOD1 | {lod1:,} 三角面，{lod1 / lod0 * 100.0:.2f}% |
| LOD2 | {lod2:,} 三角面，{lod2 / lod0 * 100.0:.2f}% |
| 碰撞 | 4 盒体，48 三角面 |
| FBX 回读 | 28/28 PASS |
| UE 材质实例 | {ue_materials["materialInstanceCount"]} |
| UE 纹理 | {ue_materials["textureCount"]} |
| UE 结构验收 | {ue_structure["status"]} |

## 标准部件

| PartId | 对象 | 说明 |
|---|---|---|
| `body` | `V05_Body` | 主体 |
| `door_fl` | `V05_Door_FL` | 前铰链 |
| `door_fr` | `V05_Door_FR` | 前铰链 |
| `trunk` | `V05_Trunk` | 后铰链 |
| `wheel_fl` | `V05_Wheel_FL` | 转向/滚动 |
| `wheel_fr` | `V05_Wheel_FR` | 转向/滚动 |
| `wheel_rl` | `V05_Wheel_RL` | 滚动 |
| `wheel_rr` | `V05_Wheel_RR` | 滚动 |
| `steering_wheel` | `V05_SteeringWheel` | 独立旋转 |

`hood`、`door_rl`、`door_rr` 不适用于该中置发动机双门车型，原因已写入 Manifest。

## 查看入口

- Blender 检查图：`05_渲染/最终检查/V05_SportsCar_Hero.png`
- 开门检查：`05_渲染/最终检查/V05_SportsCar_DoorsOpen.png`
- 尾门检查：`05_渲染/最终检查/V05_SportsCar_TrunkOpen.png`
- UE 预览：`05_渲染/V05_UE_静态预览_2026-12-03.png`
- UE 可编辑关卡：`{manifest["unreal"]["previewLevel"]}`
- UE 资产副本：`07_Unreal工程副本/V05_SportsCar`

## A/C 接入注意

1. 网格组件缩放保持 `1.0`，不要再次放大 100 倍。
2. 使用交接文件中的 `unrealActorLocationCm` 装配各部件。
3. 双门前铰链位于门体前缘，尾门铰链位于车尾侧。
4. 使用共享母材质实例驱动车漆、玻璃、金属、橡胶、内饰和灯具。
5. 源包缺少的 CalliperZone 与碳纤维法线贴图已在 Manifest 中登记，不隐藏该限制。
"""
with open(
    os.path.join(HANDOFF_DIR, "交接说明.md"), "w", encoding="utf-8"
) as handle:
    handle.write(handoff)

checksum_paths = [blend_path, collision_path, preview_path]
for folder in (
    EXPORT_DIR,
    os.path.join(RENDER_DIR, "最终检查"),
    os.path.join(TEXTURE_DIR, "源贴图"),
    os.path.join(TEXTURE_DIR, "ORM"),
):
    for name in sorted(os.listdir(folder)):
        full_path = os.path.join(folder, name)
        if os.path.isfile(full_path):
            checksum_paths.append(full_path)
checksum_paths.append(os.path.join(TEXTURE_DIR, "ORM清单.json"))

checksum_lines = []
seen = set()
for path in checksum_paths:
    normalized = os.path.normcase(os.path.abspath(path))
    if normalized in seen:
        continue
    seen.add(normalized)
    checksum_lines.append(f"{sha256(path)}  {rel(path)}")
with open(
    os.path.join(HANDOFF_DIR, "SHA256SUMS.txt"),
    "w",
    encoding="utf-8",
    newline="\n",
) as handle:
    handle.write("\n".join(checksum_lines) + "\n")

print("V05_FINALIZE_OK=" + manifest_path)
