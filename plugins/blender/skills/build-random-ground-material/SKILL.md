---
name: build-random-ground-material
description: 在 Blender 5.2 中用仓库脚本按模型 UV 网格随机混合多套同类 PBR 贴图，以噪波软化分块边界，并保留每套贴图连续且独立的 Tiling；适用于土地、泥地、沙地和碎石地，不用于无 UV 模型或世界空间分区。
---

# UV 分块随机地表材质

开始前读取 [Blender 通用运行规则](../manage-blender-scene/SKILL.md)，再执行下面的专项流程。

在当前连接的 Blender 实例中优先运行 [scripts/build_random_ground_material.py](scripts/build_random_ground_material.py)，创建：

- `RGM_UVCellSelector`：随机选择 UV cell 材质并输出归一化软边 mask。
- `RGM_MaskPreview` / `RGM Mask Preview`：每个 Mask A…N 配一个可编辑的 Color A…N，用 mask 加权混合成唯一的多色 `Color` 输出；该输出保持悬空，供用户以后自行连接查看。
- `RGM_SelectPBR`：用同一组 mask 混合 Base Color、Normal、Roughness 和 Height。
- `RGM_Ground_Material`：用活动 UV Map 采样每套 PBR，并将 Height 用作普通预览 Bump。

脚本只重建这些同名目标资源，不保存 `.blend`。分块只选择材质，不得进入 Image Texture 的 Vector；所有贴图始终从原始模型 UV 的独立 Tiling 分支采样。

## 执行

1. 通过 Blender MCP 只检查定位和修改目标所需的活动对象、UV Map、已有材质和已加载图像。默认不检查渲染引擎或视口结果。Blender MCP 不可用时停止，不改用 UI 自动化、后台 Blender 或外部 Python。
2. 确认贴图根目录实际存在。脚本扫描其直接子文件夹；每套必须各有一张 Base Color、Normal、Roughness 和 Height/Displacement。Emission 等额外通道忽略；缺少或重复必要通道时停止。
3. 解析本 Skill 目录下脚本的绝对路径，并通过已连接 Blender 的通用代码执行工具运行：

```python
import runpy
namespace = runpy.run_path(
    r"<skill-dir>\scripts\build_random_ground_material.py",
    init_globals={
        "SOURCE_ROOT": r"<texture-root>",
        # 可选：MATERIAL_NAME、UV_MAP_NAME、CELL_SIZE、EDGE_BLEND、EDGE_NOISE、DEFAULT_TILING
    },
)
result = namespace["RESULT"]
```

不要把脚本复制成项目临时文件，也不要在 Blender 外运行它。只有确认脚本无法满足当前明确需求时才手工搭节点，并报告偏离原因。

## 默认值与不变量

- `Cell Size = 0.25`、`Edge Blend = 0.12`、`Edge Noise = 0.4`、每套 `Tiling = 4.0`。
- Base Color 使用 `sRGB`；Normal、Roughness、Height 使用 `Non-Color`；Image Texture 使用 `Repeat`。
- 每套所有 PBR 通道共享该套 Tiling；不同套互不影响。
- mask 非负且总和为 1；相邻同材质区域的原始 UV 采样保持连续。
- `RGM Mask Preview` 的 Mask A…N 输入全部连接，对应 Color A…N 保留为节点上的可编辑颜色，唯一的 `Color` 输出不得自动接入后续着色链。
- 主材质节点使用脚本内记录的已确认布局；不要在重建时重新自动排版。
- 不 Apply Scale，不使用 Geometry Position、Generated、平面投影或三平面投影替代模型 UV。
- 只有用户明确要求真实位移，且细分、渲染器和材质设置都满足时，才连接 Material Output 的 Displacement。

## 验证

脚本本次执行返回的结构状态可用于发现直接错误，不再追加截图、渲染或视觉验收。下列可见检查只在用户明确要求检查、验证、测试、审核、确认或复查时执行：

1. 截图确认真实贴图已显示，并检查两个节点组、主材质和活动 UV Map。
2. 临时用明显不同的 Base Color 检查随机分块、噪波软边和无黑缝，再恢复真实贴图。
3. 临时设 `Set Count = 1` 并明显改变该套 Tiling，确认纹理跨 cell 连续，再恢复实际套数。
4. 临时改变 `Edge Blend`、`Edge Noise` 和至少两套 Tiling，确认只影响对应分支，再恢复默认或用户值。
5. 从多个方向观察有立体形状的模型；报告 UV Map、Cell Size、套数、各套 Tiling、缺失通道和 `.blend` 未保存状态。

默认模式在节点和参数修改完成后立即停止，说明未执行上述可见检查，并由用户实际查看后反馈。
