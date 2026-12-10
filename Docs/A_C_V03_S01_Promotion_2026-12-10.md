# C V03/S01 验收晋升记录

日期：2026-12-10  
C 分支：`codex/g2-v03-s01-physics@f18dedc`  
A 晋升分支：`feat/a-v03-s01-c-promotion`

## 合并与正式 Registry

- 以 C 最终物理提交为基底，合并 A 的 `feat/a-v03-s01-integration`。
- A/C 同时修改的 `L_S01_Garage.umap` 与
  `DA_VehicleProfile_V03.uasset` 冲突采用 C 最终版本。
- C 的 S01 关卡和 V03 Profile 与 C 原提交的 LFS OID 完全一致。
- C 测试 Registry 和测试 S01 Profile 保留为隔离证据。
- 正式 S01 Profile 采用 C 验证的 Indoor、`S01_Garage` 灯光和
  `EnvironmentStatic` 碰撞配置，同时保留 A 的双车默认 V01/V03。
- 正式 Registry 车辆为 V01、V03、V04～V10；场景为 S01、S03～S05。
- V03 Profile 指向 `BP_Vehicle_V03_C`，VehicleRoot 和 Physics Profile
  均指向 `SM_V03_Collision`。

## 通过的验证

- A+C 合并分支 Unity Build：PASS。
- 正式 Registry 重启持久化：PASS。
- V03 12 部件和 V03 碰撞绑定：PASS。
- S01 13 Actor、2 个 PlayerStart Tags、5 个 CameraActor：PASS。
- S03→S01→S04→S05→S01 编辑器关卡往返：PASS。

## 不可复现项

C 分支内保存的 PhysicsBridge 证据为 PASS：

- 峰值车速 8.918 km/h。
- 转向 Yaw 3.004°。
- 四轮接地。

A 在合并后的同一构建中多次复测未能复现：

- NullRHI 官方 Registry：0.353 km/h、0.012°、FAIL。
- NullRHI 热缓存重试：0.353 km/h、0.012°、FAIL。
- 窗口化 D3D12：19.644 km/h、0.002°、FAIL。
- 切回 C 测试 Registry：0.353 km/h、0.012°、FAIL。

因此问题不能归因于 A 正式 Registry，也不属于单次冷启动。车辆生成、
物理初始化、参数、制动、复位、四轮接地和稳定性均持续 PASS，但驾驶与
转向输入结果不稳定或未生效。

## 结论

A 的测试 Profile/Registry 晋升已完成，但 V03/S01 的最终运行时物理验收
不能因本次复测而宣布关闭。C 需要复查 PhysicsBridge 的驾驶输入状态、档位
方向、自动化运行时机或最终提交后的可复现性，并给出稳定 PASS 证据。

S01 立柱仍使用 `S01_Visual` 复杂几何兜底；B 后续应提供独立立柱代理以满足
性能要求。V03 源许可仍仅限课程内部使用。
