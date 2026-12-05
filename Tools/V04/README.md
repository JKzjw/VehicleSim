# V04 Unreal 导入工具

正式复现顺序：

1. `import_v04.py`
   - 导入 12 个 LOD0 静态网格、LOD1/LOD2、碰撞。
2. `rebuild_materials_v04.py`
   - 从带内嵌材质的 GLB 复制正式材质与贴图，并重新绑定 12 个网格的材质槽。
3. `verify_v04.py`
   - 输出部件、LOD、边界和资产数量检查。
4. `verify_materials_v04.py`
   - 输出材质、纹理参数和网格材质引用检查。
5. `assemble_v04.py`
   - 在编辑器会话内按 `unrealActorLocationCm` 验证装配边界。
6. `render_v04_check.py`
   - 生成 UE 检查渲染。
7. `inspect_v04_physics.py`
   - 回读 Blueprint CDO、固定层级、轮心、轮径、碰撞设置和物理数据资产。
   - 输出 `Saved/V04/A_V04PhysicsAudit.json`，供 Chaos 轮位和质心核对。

`organize_v04_assets.py` 和 `remap_materials_v04.py` 是中间调试脚本，只保留用于追溯，最终流程以 `rebuild_materials_v04.py` 为准。

命令行必须使用 `-DDC-ForceMemoryCache -NoEOS`。实际渲染还需要 `-ShaderWorkingDir=<project>/Saved/ShaderWorkingDir`。
