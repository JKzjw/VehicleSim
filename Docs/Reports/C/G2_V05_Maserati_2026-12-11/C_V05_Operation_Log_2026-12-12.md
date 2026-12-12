# C V05 Maserati 操作日志

日期：2026-12-12

工作区：`C:\Users\mali\.codex\worktrees\v05-final-audit\VehicleSim`

分支：`codex/g2-v05-final-audit`

车型：`V05`，2004 Maserati Quattroporte (M139)

## 当前状态

```text
V05 STATIC ASSET = PASS
V05 RUNTIME VISUAL ASSEMBLY = PARTIAL PASS
V05 DRIVING / REVERSE / RESET = C WORKAROUNDS APPLIED
V05 REAR PLATE + REAR LETTERING ATTACHED TO TRUNK = PASS (RUNTIME WORKAROUND)
V05 ENGINE BAY CONTENT = FAIL / RETURN TO B
V05 INNER WHEEL HOUSES = FAIL / RETURN TO B
V05 FINAL PASS = NOT YET
```

本分支尚未提交、尚未推送。以下改动仅用于当前 C 验收工作区。

## 操作与修改

### 1. V05 预览入口与相机

- 增加 V05 预览关卡自动接管逻辑，避免默认生成 V08 失败后停在原点车底。
- 增加外部追车相机和 V05 预览灯光。
- 相机曝光补偿调整为 `+3.0`，追车灯强度调整为 `8000`。
- 关闭追车相机运动模糊，消除高速车轮白色拖影。

当前相机操作：

- `Q`：向左环视，每次 10 度
- `C`：向右环视，每次 10 度
- `Z`：拉近
- `X`：拉远
- `PageUp`：升高机位
- `PageDown`：降低机位
- `V`：复位视角

相关文件：

- `Source/VehicleSim/Player/VehicleDemoPlayerController.cpp`
- `Source/VehicleSim/Player/VehicleDemoPlayerController.h`
- `Source/VehicleSim/UI/VehicleInteractiveHUD.cpp`
- `Open_V05.cmd`

### 2. 四轮装配与运动

- 修正 V05 后轴视觉位置，轴距调整到约 `306.6 cm`。
- 后轴 X 位置从 `-169.805 cm` 调整为 `-303.291 cm`。
- 将 V05 PhysicsProfile 质心从旧轴距中点 `X=-83.248 cm`
  更新到新轴距中点 `X=-149.991 cm`。
- 四轮改为只绕各自轮心转向、滚动。
- 每帧将父枢轴恢复到静止位置，避免车轮围绕错误坐标公转。
- 限制视觉滚动角速度，最高 `720 deg/s`，避免高速频闪。
- 后轮异常长网格在先期诊断中临时使用正常前轮网格替代。

运行时坐标验证：

- 速度从约 `2 km/h` 到 `56 km/h` 时，四个轮心的车体局部坐标保持不变。
- 左前轮：`(3.31, 75.71, 34.90)`
- 右前轮：`(3.31, -75.67, 34.90)`
- 左后轮：`(-303.29, 75.71, 34.90)`
- 右后轮：`(-303.29, -75.67, 34.90)`

日志关键字：

```text
CWHEEL_VISUAL_LOCATION
```

相关文件：

- `Source/VehicleSim/Vehicles/VehicleActor.cpp`
- `Source/VehicleSim/Vehicles/VehicleActor.h`
- `Tools/V05/fix_v05_runtime_assembly.py`
- `Tools/C/tune_v05_physics_profile.py`
- `Docs/Reports/C/G2_V05_Maserati_2026-12-11/v05_physics_tune.json`

### 3. 驾驶、倒车与 Reset

- 修正 `S` 倒车：倒车油门改为负值 `-0.72`，避免 Chaos 重新进入前进档。
- `R` Reset 清除 Pitch 和 Roll，只保留车辆 Yaw。
- Reset 使用原始出生高度，不再使用碰撞后物理下陷的 Z。
- Reset 后从四个轮心向下做地面射线检测，并将轮胎底部贴合地面。
- Reset 同时关闭四门、Hood 和 Trunk。
- 增加窗口失焦/按键状态清理，避免油门卡住。

相关文件：

- `Source/VehicleSim/Player/VehicleDemoPlayerController.cpp`
- `Source/VehicleSim/Vehicles/VehicleActor.cpp`
- `Source/VehicleSim/Vehicles/VehiclePartController.cpp`

### 4. Hood 表面

- V05 Hood 正面存在背面剔除方向错误，打开 Hood 后可从正面透视。
- 已在 Blueprint 中临时设置 `Hood.reverse_culling = true`。
- Hood 表面透视问题已缓解。

相关工具与报告：

- `Tools/V05/fix_v05_hood_face_culling.py`
- `Saved/V05/hood_face_culling_fix.json`

### 5. 后车牌与尾部标识

原始 V05 将前后车牌和尾部标识合并在 `SM_V05_Body` 中。

Body 相关材质槽：

```text
15 V05_LicPlate_white
16 V05_LicPlate_black
17 V05_LicPlate_blue
18 V05_LicPlate_yellow
```

Trunk 原始材质槽只有：

```text
V05_chrome
V05_carpaint
V05_black
```

C 已实现运行时拆分：

- Body 的前后车牌四个材质槽使用 `M_V05_HiddenSection` 隐藏。
- 从 Body LOD0 的 Section 15-18 复制三角面。
- 前车牌生成 `V05_FrontPlateVisual`，固定在 `VisualRoot`。
- 后车牌及同区域同材质字母几何生成 `V05_RearPlateVisual`。
- `V05_RearPlateVisual` 挂接到 `Hinge_Trunk`。
- 后部部件按 Body 局部坐标 `X < -380 cm` 选择。
- `SM_V05_Body` 已开启 CPU Access，以支持运行时复制三角面。

启用项：

```text
ProceduralMeshComponent plugin
VehicleSim module dependency: ProceduralMeshComponent
```

相关文件：

- `VehicleSim.uproject`
- `Source/VehicleSim/VehicleSim.Build.cs`
- `Source/VehicleSim/Vehicles/VehicleActor.cpp`
- `Source/VehicleSim/Vehicles/VehicleActor.h`
- `Tools/V05/create_v05_hidden_plate_material.py`
- `Tools/V05/enable_v05_body_cpu_access.py`
- `Tools/V05/inspect_v05_body_sections.py`
- `Tools/V05/inspect_v05_rear_trim_components.py`

## 当前仍需 B 修复

### 引擎舱为空

- `SM_V05_Hood` 仅有 `6,480` 个三角面。
- Hood 只有一个 `V05_carpaint` 材质槽。
- 当前没有发动机、进气、水箱、管线、舱内覆盖件或封闭底面。

### 缺少内轮罩

- V05 的 12 部件交付中没有内轮罩或翼子板内衬。
- 从侧面或打开 Hood 时，可以看到车轮和舱内穿透。
- 运行时轮位无法补齐缺失的车身遮挡几何。

### 正式源资产拆件

- 后车牌和尾部标识目前是 C 运行时复制，不是正式 Trunk 子资产。
- 正式交付应由 B 将后车牌、字母和标识作为 Trunk 子对象导出。
- 后轮源网格应重新居中、清除杂散几何并重新导出。

## 已生成缺陷记录

- `Docs/Reports/C/G2_V05_Maserati_2026-12-11/C_V05_RuntimeAssembly_ReturnToB.md`
- `Docs/Reports/C/G2_V05_Maserati_2026-12-11/C_V05_RuntimeAssembly_ReturnToB.json`
- `Docs/Reports/C/G2_V05_Maserati_2026-12-11/C_V05_TrunkHood_ReturnToB_2026-12-11.md`
- `Docs/Reports/C/G2_V05_Maserati_2026-12-11/C_V05_TrunkHood_ReturnToB_2026-12-11.json`

## 复现入口

启动：

```powershell
C:\Users\mali\.codex\worktrees\v05-final-audit\VehicleSim\Open_V05.cmd
```

编译：

```powershell
& 'C:\Program Files\UE_5.8\Engine\Binaries\DotNET\UnrealBuildTool\UnrealBuildTool.exe' `
  VehicleSimEditor Win64 Development `
  -Project='C:\Users\mali\.codex\worktrees\v05-final-audit\VehicleSim\VehicleSim.uproject' `
  -WaitMutex -NoHotReload
```

启动后建议检查：

1. `W/S/A/D` 驾驶与倒车。
2. `R` 后车辆水平、前轮不内陷、四门与 Hood/Trunk 关闭。
3. `F` 打开 Trunk，确认后车牌和尾部标识随尾门运动。
4. `E` 打开 Hood，确认表面不透视；当前引擎舱仍为空。
5. 从侧面检查车轮是否从缺失的内轮罩区域露出。
