---
name: build-random-ground-material
description: 在 Blender 5.2 中按模型 UV 网格随机选择多套同类 PBR 材质，用噪波软化不同材质的分块边界，并让每套贴图沿原 UV 连续采样和独立 Tiling；适用于土地、泥地、沙地、碎石地，不用于无 UV 模型或世界空间分区。
---

# UV 分块随机地表材质

在当前连接的 Blender 5.2 实例中构建并验证一个主材质和两个节点组：

- `RGM_UVCellSelector`：按模型 UV 网格随机选择材质，并输出带噪波软边的归一化 mask。
- `RGM_SelectPBR`：用同一组 mask 混合成套 PBR 通道。

分块只决定使用哪套材质，不得改变贴图 UV。相邻块选中同一材质时纹理必须连续；选中不同材质时，用可调噪波过渡消除笔直硬边。

## 执行边界

- 默认通过已连接的 Blender MCP 检查、修改和验证当前实例；优先使用专用 MCP 工具，只有没有更窄的工具时才使用通用 Blender 代码执行。
- Blender MCP 不可用时，先恢复连接或报告实时操作受阻；除非用户明确指定，不得静默改用文件脚本、UI 自动化、后台 Blender 或猜测的场景状态。
- 先检查活动对象、已有材质、已加载图像、渲染引擎和可见结果；保留无关节点和设置。
- 普通检查和编辑只在当前 Blender 实例内完成。除非用户明确要求持久交付物，否则不要保存 `.blend`，也不要创建外部或临时脚本。
- 没有可用 UV、贴图资源不完整或无法观察结果时，不得声称材质已完成。
- 不使用世界坐标、Generated、平面投影或三平面投影代替模型 UV，除非用户另行要求。

## 输入检查

接受实际存在的多套同类型贴图。每套优先包含：

- `<Set>_BaseColor`
- `<Set>_Normal`
- `<Set>_Roughness`
- `<Set>_Height`

确认各套分辨率和物理尺度接近、亮度差异不过大、可平铺，并且法线使用相同约定。Base Color 使用 `sRGB` 或当前 OCIO 配置中的颜色数据空间；Normal、Roughness、Height 使用 `Non-Color`。

节点组只建立当前实际套数需要的接口，不要预建空槽或伪造材质套装。

## 1. 使用模型 UV

使用活动 UV Map 或用户指定的 UV Map。选择逻辑和贴图采样都从同一份原始 UV 开始，但走两条独立支路：

```text
model_uv -> cell selection
model_uv -> per-set texture tiling -> PBR sampling
```

不要 Apply Scale，也不要读取 `Geometry > Position` 来做分块。

## 2. 构建 `RGM_UVCellSelector`

输入：

- `UV`
- `Cell Size`：UV 空间块尺寸，默认 0.25
- `Set Count`：实际材质套数
- `Edge Blend`：边界过渡宽度，默认 0.12
- `Edge Noise`：边界噪波扰动，默认 0.15

先取得 UV 网格左下、右下、左上、右上四个格点，并让每个格点随机选择材质编号：

```text
q = UV / Cell Size
cell_id = floor(q)
local = fract(q)
index_corner = min(floor(WhiteNoise(corner_id) * Set Count), Set Count - 1)
```

用连续 Noise 扰动 X/Y 过渡位置，再计算 Smoothstep 权重：

```text
wx = smoothstep(0.5 - Edge Blend, 0.5 + Edge Blend, local.x + noise_x * Edge Noise)
wy = smoothstep(0.5 - Edge Blend, 0.5 + Edge Blend, local.y + noise_y * Edge Noise)
mask_i = bilerp(compare(index_00, i), compare(index_10, i),
                compare(index_01, i), compare(index_11, i), wx, wy)
```

所有 `mask_i` 必须非负且总和为 1。同材质相邻时，其四角 one-hot 值相同，跨 cell 边界仍保持连续。`floor`、随机编号和 mask 只能用于材质选择，绝不能进入任何 Image Texture 的 Vector 输入。

## 3. 每套贴图独立 Tiling

每套材质暴露自己的 Tiling，并让该套所有 PBR 通道共享：

```text
sample_uv_A = model_uv * Tiling A
sample_uv_B = model_uv * Tiling B
sample_uv_C = model_uv * Tiling C
...
```

Image Texture 使用 `Repeat`。不要按块旋转、偏移、缩放或替换 UV；不要让 `cell_id`、`cell_rand` 或 `set_index` 连接到贴图坐标。

实际增加一套材质时，只增加该套的 Tiling、PBR Image Texture 和选择 mask；不要复制 UV 分块逻辑。

## 4. 构建 `RGM_SelectPBR`

输入 `RGM_UVCellSelector` 输出的 A…N mask 和实际存在的 A…N 套 PBR 通道。用相同 mask 加权混合 Base Color、Normal、Roughness 和 Height。Normal 最小方案先混合切线空间法线颜色，再接一个 `Normal Map`。

以后真的增加材质时再扩展输入束和 mask，不预建空槽。

## 5. 组装主材质

连接到 `Principled BSDF`：

- Base Color → Base Color
- Roughness → Roughness
- Normal Map → Normal
- Height → `Bump` 的 Height，用于普通预览

只有用户明确要求真实几何位移且细分、渲染引擎与材质设置均满足条件时，才把 Height 接到 Material Output 的 Displacement 路径。

## 验证

在交付前完成最小可观察检查：

1. `RGM_UVCellSelector` 和 `RGM_SelectPBR` 存在；主材质使用活动 UV Map，不使用世界位置分块。
2. 临时给各套 Base Color 设置明显不同的颜色，确认 UV 网格块随机选择材质、不同材质边界有噪波软过渡且 mask 总和为 1。
3. 临时把 `Set Count` 设为 1，并明显调节该套 Tiling；整件模型的纹理必须连续，不得出现 cell 边缘。
4. 恢复真实套数，分别改变 `Edge Blend`、`Edge Noise` 和至少两套 Tiling，确认它们只影响预期分支。
5. 从模型多个方向观察，确认立体表面遵循模型 UV；报告 UV Map、Cell Size、材质套数、各套 Tiling、缺失通道和未保存状态。
