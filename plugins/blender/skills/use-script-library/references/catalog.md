# 脚本分类索引

以下说明来自静态代码阅读，未在 Blender 中运行。链接指向原样收录的文件；历史参数不是当前配置。逐文件入口、参数、哈希见 [inventory.md](inventory.md)。

## 动画与骨骼

| 需求 | 脚本 | 输入、范围与注意点 |
|---|---|---|
| 导出 Action 名称列表 | [ActionToTxt.py](../scripts/library/ActionToTxt.py) | 全部 Action；修改输出 TXT 路径，会覆盖文件。 |
| 多骨架动作顺序拼接 | [Animation_Combine.py](../scripts/library/Animation_Combine.py) | 按骨架名称排序，拼进第一个骨架的当前 Action；需每个骨架有动画；写 animations_info.txt。不是合并 NLA。 |
| 按 TXT 帧段切动作 | [Animation_cut.py](../scripts/library/Animation_cut.py) | 行格式为 `动作名 1-20 30-50`，源名称追加 `_remap`；生成片段从第 1 帧开始。**随后删除全部非本次生成 Action，源动作也会被删；没有匹配项时仍会清空动作。** |
| 按名称关键词烘焙动作 | [Bake_Every_Action.py](../scripts/library/Bake_Every_Action.py) | 默认 stand/sit/crouch，取首个未 hide_viewport 骨架；直接写当前 Action，需明确活动对象。 |
| FK 动作烘焙到 CTRL 骨骼 | [FK_to_IK.py](../scripts/library/FK_to_IK.py) | CTRL_ 名称映射；遍历所有 Action，切换全骨架约束；`enabled` 关键帧字段需适配。 |
| IK 开关、当前/全部动作烘焙与清曲线面板 | [FK_to_IK_V2.py](../scripts/library/FK_to_IK_V2.py) | N 面板 Animation；操作选中骨骼约束 influence；“当前帧关闭”会删整条 influence 曲线；烘焙 only_selected=False，不能假定仅影响所选骨骼。 |
| 清除所选骨骼在全部动作中的曲线 | [Delet_Selet_Bone_All_Animations.py](../scripts/library/Delet_Selet_Bone_All_Animations.py) | 按骨骼名扫描所有 Action，影响共享同名骨骼的动作。 |
| 将骨骼集合的动画复制到其他 Action | [Copy_Select_Bone.py](../scripts/library/Copy_Select_Bone.py) | 配置源 Action、骨架、骨骼集合与排除关键词；插入关键帧，不先清目标曲线。 |
| 多动作首帧姿势与旋转偏移 | [Rotate_All_Bone_To_Target.py](../scripts/library/Rotate_All_Bone_To_Target.py) | Pose 模式选骨骼；全 Action；以四元数分量处理旋转，缺当前帧关键帧可能写入 None，先修正再用。 |
| 物体动画转骨骼动画 | [物体动画转换为骨骼动画.py](../scripts/library/物体动画转换为骨骼动画.py) | 默认骨架 Bone、根骨 Root；为选中网格建骨并转位置/欧拉旋转；随后清物体动画并改父级；需处理骨架活动上下文及局部/世界变换。 |
| 完整对齐同名骨骼结构 | [Bone_Full_sync.py](../scripts/library/Bone_Full_sync.py) | 活动骨架作参考，其余选中骨架改 head/tail/长度/父级/连接；代码没有显式复制 roll。 |
| 仅同步骨骼方向 | [sync bone rotate.py](<../scripts/library/sync bone rotate.py>) | 活动骨架中所选骨骼→其余选中骨架同名骨；保留目标 head 和长度。 |
| 同步骨骼方向与长度 | [sync roll length](<../scripts/library/sync roll length>) | 无扩展名的 Python；保留 head，改方向和长度，**没有修改 roll**。 |
| 按骨架/网格名复制形态键 | [Copy_BlendShape.py](../scripts/library/Copy_BlendShape.py) | `.001` 骨架子网格→无后缀骨架同名子网格；先删除目标非 Basis 形态键，要求顶点数量和顺序匹配。 |
| 导出两个骨架的骨名 | [GetBoneName.py](../scripts/library/GetBoneName.py) | 恰好选择两个骨架，写硬编码 TXT 路径。 |
| 位移驱动车轮旋转 | [Wheel_totate.py](../scripts/library/Wheel_totate.py) | 采样评估态骨骼世界位置，累计路长/半径；配置骨架、驱动骨、目标骨、轴、帧段；默认删除目标轴整条曲线；路长无倒车符号。 |
| 缓存运动路径转曲线 | [Motion_To_Curve.py](../scripts/library/Motion_To_Curve.py) | 活动物体需已有 motion_path；创建 POLY 曲线，有缺路径检查。 |
| 沿路径复制物体/履带 | [Follow_Path_Dupli.py](../scripts/library/Follow_Path_Dupli.py) | 配置对象名；默认复制 37 次，每份 Follow Path offset 累增 2.63，独立复制数据。 |

## 网格、UV、法线与场景整理

| 需求 | 脚本 | 输入、范围与注意点 |
|---|---|---|
| 自动生成 LOD | [auto_create_LOD.py](../scripts/library/auto_create_LOD.py) | 选中网格复制并减面至约 5000/1000/100；名称替换 LOD0；没有网格类型防护。 |
| 标记小连通块 | [Limit_Select.py](../scripts/library/Limit_Select.py) | 活动网格编辑模式；默认 ≤5 面写入 limit 顶点组，最后取消选择；需可用 deform layer。 |
| 跨物体近邻顶点靠拢 | [Merge_Point_Different_Object.py](../scripts/library/Merge_Point_Different_Object.py) | 选中网格，阈值 0.01；两两穷举顶点并移动，**不焊接拓扑**，还跳过跨物体相同索引。 |
| 原点移至世界包围盒底部 | [Move_Selected_Origins_To_Bottom.py](../scripts/library/Move_Selected_Origins_To_Bottom.py) | 保持原点世界 X/Y，Z 取评估包围盒最低点；共享几何先单用户化；恢复光标和选择。 |
| 物体落到 Z=0 | [Object_Drop_Ground.py](../scripts/library/Object_Drop_Ground.py) | 临时副本应用修改器求最低顶点；移动原物体而不是原点；旧式删除上下文、父级变换需适配；不是贴合任意地形。 |
| 按选面平均法线转向 Y/Z | [Rotate_By_Normal.py](../scripts/library/Rotate_By_Normal.py) | N 面板；选面及编辑网格同步、非均匀缩放与轴限制实现需按场景核对。 |
| 清自定义拆分法线 | [Clean_All_Custom_Normal.py](../scripts/library/Clean_All_Custom_Normal.py) | 选中可编辑网格；调用旧式法线清理操作符。 |
| 增强法线向外 | [Enhanced_Normals_Outward.py](../scripts/library/Enhanced_Normals_Outward.py) | 工程化 Visibility Graph：使用 128 个 Fibonacci 外部方向的屏幕空间 first-hit 射线为每个命中面建立强外侧证据，再从每个面的双侧发射逃逸射线，并以共享边绕序作为一致性约束，最后用二值 min-cut 决定每个面是否翻转。选中活动网格并保持 Object Mode，在文本编辑器中直接运行脚本。 |
| 原模型法线传给烘焙模型 | [transfer_custom_normals_to_baked.py](../scripts/library/transfer_custom_normals_to_baked.py) | 全场景自动配对 Part→Part_Baked/.001；默认应用 Data Transfer；同计数不保证拓扑顺序相同。 |
| 逐物体展开/打包 UV | [Maximize UVs.py](<../scripts/library/Maximize UVs.py>) | N 面板两个操作：CONFORMAL 重新展开、独立 Pack Islands；会改现有 UV。 |
| UV 通道重命名/新建/删除 | [Rename UV Channels.py](<../scripts/library/Rename UV Channels.py>) | 前两通道 UVMap、SimpleBake；删除按钮真的删层；选择按钮使用 uv_layer.active 且上下文处理有疑点，先适配。 |
| 清纯 Empty 子树 | [Delet_unuse_empty.py](../scripts/library/Delet_unuse_empty.py) | 选中 Empty 且所有后代都是 Empty 才处理；递归收集、从深到浅删除。 |
| 面板清理 Empty | [Delete_Empty.py](../scripts/library/Delete_Empty.py) | 验证纯 Empty 后代，依赖 select_hierarchy 选子级删除；深层删除范围不能等同于上一个脚本。 |
| 只显示 Empty | [Hide_Non-Empty_Objects.py](../scripts/library/Hide_Non-Empty_Objects.py) | 当前视图层中非 Empty 隐藏；不自动恢复原隐藏状态。 |
| 隐藏辅助类型 | [Hide_Non-Mesh_Objects.py](../scripts/library/Hide_Non-Mesh_Objects.py) | 实际保留 MESH、CURVE、FONT、ARMATURE，**并非只保留网格**。 |
| 表面变形绑定/解绑 | [SurfaceDeform_Bind_Unbind.py](../scripts/library/SurfaceDeform_Bind_Unbind.py) | 选中对象中查找名称恰为 SurfaceDeform 的修改器，调用绑定切换。 |

## 材质与贴图

| 需求 | 脚本 | 输入、范围与注意点 |
|---|---|---|
| 调整特定默认材质值 | [Adjust_Material_Properties.py](../scripts/library/Adjust_Material_Properties.py) | 选中对象材质；金属 0.5→0、粗糙 0→1、IOR Level 1→0.5；插口名需核对，共享材质会连带改变。 |
| Base Color 图片改 sRGB | [Change_colorspace.py](../scripts/library/Change_colorspace.py) | 选中网格、直接连到首个 Principled Base Color 的图片；缺空材质/图片防护，共享图片全局生效。 |
| 合并近似材质 | [combine_same_material.py](../scripts/library/combine_same_material.py) | 全部本地节点材质，按四路图片签名和参数容差 0.2 分组、默认均值；全对象槽位替换，默认删除零用户旧材质；不比较完整节点图，AFFECT_SLOTS_ONLY 参数未被使用。 |
| 清未使用材质槽 | [Delete_Unuse_Materials.py](../scripts/library/Delete_Unuse_Materials.py) | 选中网格，删除空槽/无面使用的槽；不删除材质数据块。 |
| FlexSim FBX diffuse 乘色改白 | [flexsim_fbx_diffuse_111.py](../scripts/library/flexsim_fbx_diffuse_111.py) | 补丁作用于会话内 FBX exporter，**同时修改所有材质的 diffuse 与着色器默认颜色**；后者是场景变更，不随补丁自动回退。 |
| De-Lighter OBJ/MTL 贴图转统一 JPEG | [convert_delighter_textures.py](../scripts/library/convert_delighter_textures.py) | 读取 MTL 的 map_Kd 贴图，临时文件校验后替换原图为指定尺寸/质量 JPEG；历史默认 MTL 路径不可复用，覆盖原图须明确授权。 |

## 渲染、合成与物理

| 需求 | 脚本 | 输入、范围与注意点 |
|---|---|---|
| PBR 分层合成自动接线 | [Auto_compositing.py](../scripts/library/Auto_compositing.py) | 合成器中选中 Image 节点，按标签/图片名匹配 pass；创建 Recombine_PBR_Passes；替换 Composite/Viewer 输入链接，不执行渲染。 |
| 从外部 blend 复制渲染配置 | [Copy_render_setting.py](../scripts/library/Copy_render_setting.py) | Render/Output/Color Management，不含合成；**清理阶段递归 purge 全局孤立数据**，不能只视为删除临时 Scene；还复制输出路径。 |
| EXR 动画序列降噪 | [Animation_Denoise.py](../scripts/library/Animation_Denoise.py) | 纯数字文件名；复制 EXR 后调用 Cycles 降噪，修改全局 OptiX 设备偏好、场景与输出；已有输出可能覆盖；功能取决于实际 API/设备。 |
| 后台启动动画降噪脚本 | [blender denoise animation.b.txt](<../scripts/library/blender%20denoise%20animation.b.txt>) | 保存了一条历史 Blender CLI 调用，包含 factory-startup、background、autoexec 与外部 Python 路径；必须替换实际 blend 和脚本路径，不能默认执行。 |
| 渲染指定帧 | [render_images.py](../scripts/library/render_images.py) | 配置 frame_list；写 `//render_帧.png`；沿用实际图像格式，只恢复当前帧。 |
| 逐 Scene 渲染静帧 | [Scene_Redner.py](../scripts/library/Scene_Redner.py) | 场景名、目录、1920×1080 参数；改分辨率；write_still 先使用 Scene 现有路径，再 save_render 另存。 |
| 多 blend 后台动画渲染 | [python batch_render.py](<../scripts/library/python batch_render.py>) | 外部 Python/subprocess 调 `blender -b … -a`；工程列表硬编码；必须明确要求后台路线才使用。 |
| 清物理缓存并重烘焙 | [bake_all_physics.py](../scripts/library/bake_all_physics.py) | 全部点缓存、流体域、刚体；会清已有缓存，多个操作符需核对当前 API/上下文。 |
| 刚体速度上限实验 | [Speed_Limit.py](../scripts/library/Speed_Limit.py) | 注册 frame_change_post handler，帧 10–250，线速1/角速2；依赖 rigid_body.linear_velocity/angular_velocity 字段，未确认可用；重复执行会叠加 handler。 |

## 导入导出与 PostShot

| 需求 | 脚本 | 输入、范围与注意点 |
|---|---|---|
| 逐选中对象导出 FBX | [Export_Each_Fbx.py](../scripts/library/Export_Each_Fbx.py) | 默认 //Export_People/、Unity_c；`preset=` 不能假定是有效 FBX 参数，先转换为实际选项；单物体导出不自动带骨架/子级。 |
| 批量 BVH 导入 | [Import_bvh.py](../scripts/library/Import_bvh.py) | 修改目录/FPS；目标FPS在导入后设置；clear_animation=True 会删除**全部** Action。 |
| CATIA/FEA CSV 应力点数据 | [catia_import.py](../scripts/library/catia_import.py) | CSV 第2–4列坐标毫米→米，第9列或第5列应力→StressValue 顶点颜色 R；创建点网格，未自动传到 STL；坏应力行可能造成坐标/值错位。 |
| Terra B3DM/3D Tiles 最高精度导入 | [import_terra_b3dms_to_blender.py](../scripts/library/import_terra_b3dms_to_blender.py) | 选择 tileset.json，叶瓦片提取 GLB、本地 ENU 坐标、贴图转 JPG、重建 Principled；写源目录下 glb/及清单，**删除旧 B3DM_最高精度 集合及其物体**；不保存 blend。 |
| PostShot 全功能旧版采集 | [gaussian_splat.py](../scripts/library/gaussian_splat.py) | 集合球面相机、PNG、COLMAP、表面/体积/线/毛发/粒子点云；不是训练 Gaussian Splat；部分点色随机。 |
| 材质贴图取色点云 | [PostShot_PointCloud_Only.py](../scripts/library/gaussian/PostShot_PointCloud_Only.py) | N 面板 PostShot3Mat4；集合、点/面/体采样数、UV来源、颜色空间；实际写 ASCII PLY（points3D*.ply），不是 UI 所写的 TXT；可与全功能采集配合；简化材质采样，不等于最终着色结果。指定 UV 不存在时会以 (0,0) 采样，不是注释声称的活动 UV 回退。 |

PostShot 全功能版的 images.txt 使用固定 CAMERA_ID=0，而 cameras.txt 逐相机编号；不同相机内参时不能直接当成正确配对。分步采集需保持同一套相机、分辨率和姿态。渲染后未完全恢复相机/输出路径。

全功能版的 apply_transforms_step4 默认关闭，应保持关闭：应用变换会改写网格，最后只恢复对象变换不能还原原始几何。两份脚本均为采集/导出工具，不包含 Gaussian Splat 训练程序。

## 配套文件

| 文件 | 用途与边界 |
|---|---|
| [Compositing_preset.blend](../scripts/library/Compositing_preset.blend) | 原始二进制预设一并保留；未打开或验证内部节点/场景，不能据名称宣称可直接使用。 |
| [metahuman.bmap](../scripts/library/metahuman.bmap) | 文本骨名映射数据，含百分号分隔设置；需匹配实际重定向插件的导入格式，未确认宿主版本。 |
| [Send2UE_Fbx.json](../scripts/library/Send2UE_Fbx.json) | Send2UE FBX 配置预设；需对应扩展，含项目输出路径/UE目标路径，不自动应用。 |
| [Send2UE_Fbx_Buildign.json](../scripts/library/Send2UE_Fbx_Buildign.json) | 建筑命名预设，具体差异见逐文件记录；保留原拼写。 |
| [Send2UE_Fbx_Port.json](../scripts/library/Send2UE_Fbx_Port.json) | Port 命名预设，具体差异见逐文件记录。 |
