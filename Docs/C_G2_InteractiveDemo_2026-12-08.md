# C G2 Interactive Demo

日期：2026-12-08

## 目标

把原先只运行自动碰撞脚本的演示改为可直接操作的游戏模式：

- 进入场景即显示交互 HUD
- 选择车辆并生成到 S03
- 添加第二辆车、移除车辆、切换主控车辆
- W/S/A/D、空格、R 键驾驶与复位
- 四门、引擎盖、后备箱按钮和快捷键
- 保留自动碰撞、PhysicsBridge 和环境验收入口

## 当前可玩资产

可玩车辆：

- V01 Sedan
- V04 Pickup
- V05 Sports Car
- V06 MPV
- V07 Wagon
- V08 Compact Car

V02/V03/V09/V10 在 UI 中显示为锁定，因为当前分支没有正式
Blueprint/PhysicsProfile/碰撞代理。

可玩场景：

- S03 Indoor Showroom

S01/S02 尚无正式 UE 场景；S04 CityStreet/S05 OffroadPark 仍为
source-only 模块化源资产。因此当前为 `6 vehicles / 1 scene`，
尚未满足最终要求的 `10 vehicles / 5 scenes`。

## 交互

### 车辆与场景

- 点击车辆编号选择车辆。
- `Use Selected`：用所选车辆替换当前车辆。
- `Add To Scene`：添加第二辆车，当前安全上限为 2。
- `Remove Last`：移除最后添加的车辆。
- `Next Main Vehicle [Tab]`：切换主控车辆。
- `S03 Indoor Showroom [READY]`：重载当前场景。

当前上限为 2 是因为 S03 只有两个官方验证出生点。之前使用的网格重排
会把车辆放进入口柱体，现已撤销。

### 驾驶

- `W`：前进
- `S`：制动；低速后进入倒车
- `A/D`：转向
- `Space`：制动
- `R`：复位当前主控车辆
- `Tab`：切换主控车辆

### 部件

- `G`：左前门
- `H`：右前门
- `J`：左后门
- `K`：右后门
- `E`：引擎盖
- `F`：后备箱

对应按钮位于 HUD 左侧。

## 修复项

1. V08 Profile 四门改为左侧正向、右侧反向，四门向外开启。
2. Hood 从错误的 X 轴旋转改为 Y 轴，最大角度 `-55°`，向前上方开启。
3. Trunk 从错误的 X 轴旋转改为 Y 轴，最大角度 `80°`，向后上方开启。
4. 删除临时网格出生重排，保留 B 已验证的 S03 A/B 出生点。
5. 追车相机增加跟随补光，随后降低至 `500`、曝光 `-1.0`、Bloom `0.1`。
6. 键盘由轮询改为 InputComponent 按键绑定，避免 GameAndUI 焦点导致无输入。

## 包内验证

- Windows 交互包：`Saved/Package_InteractiveDemo/Windows`
- 包内成功加载 S03 和初始 V08。
- 包内 HUD 可见。
- 包内日志确认可从 1 辆添加为 2 辆，再切回 1 辆。
- V08 PhysicsBridge 回归：PASS，峰值 `16.157 km/h`，制动 `0.001 km/h`，
  四轮接地、姿态和重置 PASS。

## 仍未完成

- 车辆数量：6/10
- 场景数量：1/5
- 多车安全出生点：2
- 各车型部件方向需要逐车实机验收，不能只假设与 V08 相同
- 场景碰撞对象和新场景仍需 B 交付正式 UE 资产

因此本交付状态为：

`INTERACTIVE VERTICAL SLICE = PASS`

`FINAL 10 VEHICLES / 5 SCENES REQUIREMENT = NOT COMPLETE`
