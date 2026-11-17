# VehicleSim

车辆模拟课程项目共享 Unreal 工程。

## 固定基线

- Unreal Engine：5.8.4
- 目标平台：Windows x64
- Blender：4.2.23 LTS
- 版本控制：Git + Git LFS
- 主分支：`main`

## 当前状态

仓库骨架已初始化，正式 Unreal C++ 工程尚未创建。后续将按接口规范建立 `Content/VehicleSim`、`Source/VehicleSim`、`Config`、`Docs` 和 `Tools`。

## 成员首次接入

1. 安装 Git 和 Git LFS。
2. 执行 `git lfs install`。
3. 克隆仓库后执行 `git lfs pull`。
4. 使用个人分支开发，不直接向 `main` 推送未验证的大型资产。
5. 打开 Unreal 前确认版本为 5.8.4。

## 共享远端

仓库地址：`https://github.com/JKzjw/VehicleSim`

仓库为私有仓库，需要先由 A 邀请 GitHub 账号。

```powershell
git lfs install
git clone https://github.com/JKzjw/VehicleSim.git
cd VehicleSim
git lfs pull
git lfs status
```

## 分支约定

```text
main
feat/a-<topic>
feat/b-<topic>
feat/c-<topic>
fix/<topic>
docs/<topic>
```

## 提交格式

```text
type(scope): summary
```

允许的 `scope`：`vehicle`、`physics`、`ui`、`scene`、`art`、`docs`、`build`。

## 文件所有权

- A：工程壳、`Core`、车辆控制器、车辆/场景注册、系统集成与构建。
- B：车辆/场景原始资产、Blender、PBR、灯光、LOD、视觉验收。
- C：物理参数、碰撞通道、碰撞事件、UI、测试与 README 技术说明。

跨所有权修改前必须通知负责人。同一个 `.uasset`、`.umap`、`.blend` 或 `.fbx` 同一时间只由一人修改。

