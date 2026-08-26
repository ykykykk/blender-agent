---
name: build-random-ground-material
description: 在 Blender 5.2 中用三到四套同类 PBR 贴图构建或检查随机地表混合材质，适用于土地、泥地、沙地、碎石地的大面积去重复与柔和分区；不用于精确手绘道路、硬边图案或高度定制的 hero asset。
---

# 随机土地混合材质

在当前连接的 Blender 5.2 实例中构建并验证一个主材质和三个节点组：

- `RGM_CellSelector`：输出连续的区域选择值，以及格子随机数据。
- `RGM_RandomUV`：输出成套 PBR 通道共用的采样坐标。
- `RGM_BlendPBR`：用归一化权重混合四套 Base Color、Normal、Roughness 和 Height。

目标是远看有自然大斑块、近看有贴图变化，同时没有明显棋盘格、硬切、固定平铺周期或 PBR 通道错位。

## 执行边界

- 先检查活动对象、已有材质、已加载图像、渲染引擎和可见结果；保留无关节点和设置。
- 普通检查和编辑只在当前 Blender 实例内完成。除非用户明确要求持久交付物，否则不要保存 `.blend`，也不要创建外部或临时脚本。
- 没有可用的 Blender 实例、贴图资源不完整，或无法观察材质结果时，不得声称材质已构建或质量达标。
- 先做最小方案；只有实际观察到格边接缝时，才增加邻格采样混合或更复杂的 stochastic tiling。

## 输入检查

接受三或四套同类型贴图。每套优先包含：

- `<Set>_BaseColor`
- `<Set>_Normal`
- `<Set>_Roughness`
- `<Set>_Height`

确认各套分辨率和物理尺度接近、亮度差异不过大、可平铺，并且法线使用相同约定。Base Color 使用 `sRGB` 或当前 OCIO 配置中的颜色数据空间；Normal、Roughness、Height 使用 `Non-Color`。

三套输入时不要伪造第四套。让 D 权重为零，或仅在节点接口必须保持四槽时显式复用最相近的一套并告知用户。

## 1. 选择地面采样平面

使用 `Geometry > Position` 取得世界空间位置。Blender 默认 Z 轴朝上，因此普通水平地面取 X/Y，并组合为 `(X, Y, 0)`。

不要固定照搬 X/Z：只有地面确实位于 XZ 平面、Y 为高度轴时才取 X/Z。先根据对象朝向和表面法线选择实际地面平面。

世界空间映射以场景单位工作，不要仅为了该映射擅自 Apply Scale。若改用 Object、Generated 或 UV 坐标，才单独检查缩放和映射尺度。

## 2. 构建 `RGM_CellSelector`

暴露这些输入：

- `Position`
- `Cell Size`，默认 6 m，建议 4–8 m
- `Macro Noise Scale`，默认 0.06，建议 0.03–0.12

输出：

- `selector`，0–1 连续值
- `cell_rand`，0–1 格子随机值
- `cell_id`，格子编号向量
- `macro_noise`，0–1 大尺度连续噪声

核心节点逻辑：

```text
p = ground-plane(Position)
cell_id = floor(p / Cell Size)
cell_rand = WhiteNoise(cell_id)
macro_noise = Noise2D(p, scale=Macro Noise Scale)
selector = clamp(continuous_macro_field, 0, 1)
```

`selector` 必须连续。不要把基于 `floor(cell)` 的 `cell_rand` 直接按 `0.7/0.3` 混入 selector；它会在每个格边跳变，低频 Noise 也不能消除这些方形硬边。需要更丰富的斑块时，混合第二个低频连续 Noise，或用连续距离场扭曲 macro noise。`cell_rand` 保留给随机 UV、种子或调试。

使用 Noise 节点的 `Scale` 输入或先缩放向量，二选一，不要重复缩放。

## 3. 构建 `RGM_RandomUV`

暴露：

- `Position`
- `cell_id`
- `Texture Tiling`，默认 1.0，建议 0.5–2.0
- `Offset Strength`，默认 0.4，建议 0.2–0.6

用不同种子的 White Noise 从 `cell_id` 生成旋转与二维偏移：

```text
quarter_turn = floor(rot_rand * 4)
angle = quarter_turn * pi / 2
offset = (rand_x - 0.5, rand_y - 0.5) * Offset Strength
sample_vector = rotate(p * Texture Tiling, Z, angle) + offset
```

使用 `Vector Rotate`，每格只允许 0°、90°、180°、270°。同一套贴图的 Base Color、Normal、Roughness、Height 必须使用同一份 `sample_vector`。

最小方案允许先用一份按格变换的 sample vector，但必须观察格边。若出现坐标跳变接缝，优先在 `RGM_RandomUV` 内混合相邻格子的变换后采样；若当前成本不允许，则关闭按格旋转或偏移并明确报告限制，不能把接缝留在“完成”结果中。

## 4. 采样 PBR 贴图

把 Image Texture 节点放在主材质中，节点组只负责坐标与混合。这样替换图像时不需要重建节点组接口。

每套贴图的四个通道共享该套的采样坐标。四套贴图应使用一致的投影、插值和扩展方式。不要只随机 Base Color，而让 Normal 或 Roughness 固定使用 A。

## 5. 构建 `RGM_BlendPBR`

输入 `selector`、`Blend Width` 和 A/B/C/D 四套已采样的 PBR 通道。默认 `Blend Width = 0.10`；0.08–0.18 可调，超过约 0.12 时要特别检查是否出现大面积发糊。

在 0.25、0.50、0.75 三个阈值建立相同宽度的 Smoothstep：

```text
g1 = smoothstep(0.25 - b, 0.25 + b, selector)
g2 = smoothstep(0.50 - b, 0.50 + b, selector)
g3 = smoothstep(0.75 - b, 0.75 + b, selector)

maskA = 1 - g1
maskB = g1 - g2
maskC = g2 - g3
maskD = g3
```

这四个 mask 非负且总和为 1，大部分位置只属于一套，阈值附近才柔和过渡。用它们分别混合：

- Base Color：颜色加权混合。
- Roughness：标量加权混合。
- Height：标量加权混合。
- Normal：最小方案先混合四张切线空间法线颜色，再接一个 `Normal Map`；四张图必须使用相同法线约定。

输出 `Base Color`、`Normal`、`Roughness`、`Height`。

## 6. 组装主材质

连接到 `Principled BSDF`：

- Base Color → Base Color
- Roughness → Roughness
- Normal Map → Normal
- Height → `Bump` 的 Height，用于普通预览

只有用户明确要求真实几何位移且细分、渲染引擎与材质设置均满足条件时，才把 Height 接到 Material Output 的 Displacement 路径。

## 验证

在交付前完成最小可观察检查：

1. 三个节点组存在，五个主参数可调：Cell Size、Macro Noise Scale、Texture Tiling、Blend Width、Offset Strength。
2. 单独预览 selector 和四个 mask；没有网格硬边，mask 总和保持 1。
3. 分别临时增强 A/B/C/D 的颜色或粗糙度，确认四个 PBR 通道成套切换。
4. 从远景和近景观察：没有明显棋盘格、固定周期、随机 UV 格边接缝或大面积发糊。
5. 改动至少两个主参数，确认节点结果真实响应，而不是仅存在未连接的接口。

报告实际检查过的对象、材质、输入贴图套数、使用的地面平面、可见结果与任何尚未验证的位移或保存状态。
