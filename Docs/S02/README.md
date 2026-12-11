# S02 CityRoad 成品场景

日期：2026-12-11

## 当前结论

```text
SOURCE = AccuCities London TQ3280NE
BLENDER STATIC SCENE = PASS
UE 5.8.4 STATIC LEVEL = PASS
VISUAL COLLISION = BUILT AND RAY VERIFIED
CHAOS VEHICLE FIELD TEST = PENDING C
```

本场景使用 AccuCities Textured Sample 的真实伦敦城区东北象限
`TQ3280NE`，不再使用此前程序化楼块方案。

## 场景内容

- 范围：`500 × 500 m`
- 高度：约 `106.66 m`
- 54 栋独立建筑
- 道路、桥梁、地形、绿化、水面、护栏、路灯和施工区域
- 77 个视觉/场景网格
- 77 个视觉材质槽，0 空槽
- 76 张场景贴图
- 视觉三角面：Blender 约 193,047；UE 约 181,057
- 碰撞网格：14,276 三角面
- 54 栋建筑均建立独立包围碰撞体
- 道路、桥梁、地形等场景层加入简化碰撞网格

## UE 入口

```text
/Game/VehicleSim/Art/Scenes/S02_CityRoad/L_S02_CityRoad
```

视觉体使用 `NoCollision`，隐形网格 `SM_S02_Collision` 使用
`QUERY_AND_PHYSICS / BlockAll / Complex As Simple`。

## 出生点

- `S02_Spawn_Vehicle_A`：`(0, 0, 640.98) cm`
- `S02_Spawn_Vehicle_B`：`(-4000, -1000, 666.74) cm`

两点均通过 `EnvironmentStatic` 射线命中道路/地形碰撞面，离地预留
约 `35 cm`。

## 摄像机

- `S02_Camera_Overview`
- `S02_Camera_Front`
- `S02_Camera_Side`
- `S02_Camera_Reverse`
- `S02_Camera_CollisionTest`

## 验证

- Blender 导入：77/77 FBX，0 错误，0 缺失贴图。
- UE 网格尺度：`500.000 × 500.016 × 106.655 m`，PASS。
- UE 视觉材质：77/77 非空。
- UE 碰撞材质：1/1 非空。
- UE 重新加载：2 出生点、5 摄像机、碰撞 Actor 均存在。
- 出生点接地射线：2/2 PASS。

## 尚待 C

- 将 S02 加入正式 Scene Profile 和场景切换注册表（A）。
- 使用 V04/V05/V06 等车辆完成真实 Chaos 驾驶、接地、转向、制动、
  建筑碰撞、护栏碰撞和重置测试（C）。
- 在正常前台桌面补跑 1920×1080 最终性能（B/C 联合）。

## 主要文件

- Blender：
  `03_场景资产/S02_城市道路/02_Blender工程/S02_CityRoad_AccuCities_NE.blend`
- 视觉 FBX：
  `03_场景资产/S02_城市道路/04_导出/S02_AccuCities_NE/SM_S02_Visual.fbx`
- 碰撞 FBX：
  `03_场景资产/S02_城市道路/04_导出/S02_AccuCities_NE/SM_S02_Collision.fbx`
- Blender 渲染：
  `03_场景资产/S02_城市道路/05_渲染/S02_AccuCities_NE_*.png`
- UE 最终检查：
  `03_场景资产/S02_城市道路/07_交接资料/S02_AccuCities_NE_UE最终检查.json`
