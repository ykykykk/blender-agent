# 逐文件记录

收录日期：2026-09-11。当前库包含 58 个文件：52 个 .py、1 个无扩展名 Python、5 个配套文件。

本记录来自静态读取与 Python 语法解析；没有运行脚本、注册 Blender 插件、渲染或验证宿主 API。功能选择先看 [分类索引](catalog.md)，需要时按文件名查本页。哈希为收录时内容标识，不代表功能测试。旧路径和名称仅供定位待适配参数。

## ActionToTxt.py

- 文件：[打开源文件](../scripts/library/ActionToTxt.py)
- 大小：532 字节；SHA-256：`a2cf31f3a5a85295cec6536d2a33e3d4bfada2ca3db9f4d0b0c0c5f202d70e22`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层常量/历史参数：

```text
output_file_path = 'D:\\Resources\\Projects\\3D\\矿场人物动画\\ProjectFiles\\animation.txt'
```
- 顶层直接调用 / 主入口：

```python
print(f'所有动画片段名称已导出到 {output_file_path}')
```

## Adjust_Material_Properties.py

- 文件：[打开源文件](../scripts/library/Adjust_Material_Properties.py)
- 大小：1028 字节；SHA-256：`a64ec809843bda7a93abd2b96c722654d55a8d73da106cb58f4b5cac5602d577`
- 类型：Blender Python（需 bpy）；静态语法可解析。

## Animation_Combine.py

- 文件：[打开源文件](../scripts/library/Animation_Combine.py)
- 大小：2154 字节；SHA-256：`7a87247bc51d5854eb0a5eddf86a002785ba8f1b0c2297267a1abc4114422c7b`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`get_3d_view_context`
- 顶层常量/历史参数：

```text
starts = [1]
```
- 顶层直接调用 / 主入口：

```python
print("完成!")
```

## Animation_cut.py

- 文件：[打开源文件](../scripts/library/Animation_cut.py)
- 大小：3088 字节；SHA-256：`b7b193064c569e02caaea0e227067261a49672f86048741bac0f79e1553b8cd6`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`read_animation_data`, `process_animations`, `delete_non_generated_actions`
- 顶层常量/历史参数：

```text
txt_file_path = 'C:\\Resources\\Project\\3D\\kuang_shan_new_capture\\ProjectFiles\\time_cut.txt'
```
- 顶层直接调用 / 主入口：

```python
process_animations(txt_file_path)
```

## Animation_Denoise.py

- 文件：[打开源文件](../scripts/library/Animation_Denoise.py)
- 大小：3490 字节；SHA-256：`d3f95f869908af191426bd03534ded776386c9b50c2291a50c5655f43bb78162`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`detect_exr_bit_depth`
- 顶层常量/历史参数：

```text
input_dir = 'D:\\Resources\\Projects\\3D\\VR_Space\\Export\\Tian_he_Images_2'
output_dir = 'D:\\Resources\\Projects\\3D\\VR_Space\\Export\\Tian_he_Images_3'
```
- 顶层直接调用 / 主入口：

```python
print(f"Detected EXR bit depth: {bit_depth}-bit")
os.makedirs(output_dir, exist_ok=True)
print(f"Processing frames {scene.frame_start} to {scene.frame_end}")
bpy.ops.cycles.denoise_animation()
print(f"Temporal denoise complete: frames {scene.frame_start}–{scene.frame_end}")
```

## Auto_compositing.py

- 文件：[打开源文件](../scripts/library/Auto_compositing.py)
- 大小：12142 字节；SHA-256：`ca100ac287123c5530b9a39450721acbbaf04d3ed04a73e3ff3b477b3a11aac5`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`get_compositor_override`, `try_enable_use_nodes`, `ensure_compositor_tree`, `get_image_node_label`, `safe_set_location`, `find_or_create_node`, `clear_links_to`, `create_recombine_group`, `resolve_socket_for_label`, `build_graph`, `main`
- 顶层直接调用 / 主入口：

```python
main()
```

## auto_create_LOD.py

- 文件：[打开源文件](../scripts/library/auto_create_LOD.py)
- 大小：1841 字节；SHA-256：`4ef4613c9984e50997fc38bf05194d4b52f14210721912c4f0a7c83fa73ddf69`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`decimate_to_face_count`, `process_object`

## bake_all_physics.py

- 文件：[打开源文件](../scripts/library/bake_all_physics.py)
- 大小：1148 字节；SHA-256：`3dc6de88654dc62c6969df099eb5a2e26f0d578cd499b451e77f638d26c6a506`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`rebake_physics`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    rebake_physics()
```

## Bake_Every_Action.py

- 文件：[打开源文件](../scripts/library/Bake_Every_Action.py)
- 大小：1496 字节；SHA-256：`2df29564b7eba94e0e93d291b705570ddad29c15949b8cf959b1c9e8f8458849`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`bake_action`
- 顶层常量/历史参数：

```text
keywords = ['stand', 'sit', 'crouch']
enabled_armature_obj = None
```

## Bone_Full_sync.py

- 文件：[打开源文件](../scripts/library/Bone_Full_sync.py)
- 大小：2126 字节；SHA-256：`20d612c9933fa1f50cab9a0ea6e5bf98b5b06603b06f199ac4e41bc71872a02e`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`fully_align_bones`
- 顶层直接调用 / 主入口：

```python
fully_align_bones()
```

## catia_import.py

- 文件：[打开源文件](../scripts/library/catia_import.py)
- 大小：5907 字节；SHA-256：`fe60055157a921346073b646e75f4622854aef457a463a4d9a82140b9ad9f00c`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`read_csv_stress_data`, `register`, `unregister`
- 操作符/面板 ID：`object.import_csv_stress_attribute`, `OBJECT_PT_csv_panel`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## Change_colorspace.py

- 文件：[打开源文件](../scripts/library/Change_colorspace.py)
- 大小：1038 字节；SHA-256：`4e5a5c986a5bb25e5839ec263002a569ccaa0d82ac6d84c340ba18036ffb0ee4`
- 类型：Blender Python（需 bpy）；静态语法可解析。

## Clean_All_Custom_Normal.py

- 文件：[打开源文件](../scripts/library/Clean_All_Custom_Normal.py)
- 大小：834 字节；SHA-256：`412ab586684ce68c72996066ab9e7f9c572c7230db4eadbb14dc1ca9e442cffd`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层直接调用 / 主入口：

```python
print("Starting script...")
print("Script finished.")
```

## combine_same_material.py

- 文件：[打开源文件](../scripts/library/combine_same_material.py)
- 大小：12065 字节；SHA-256：`7b95b751f45409faf2d49d48da55e9f2308688c279922f195175d43a5e3f4cb9`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`norm_path`, `find_principled`, `linked_image_direct`, `linked_normal_image`, `extract_texture_signature`, `socket_value_or_none`, `to_list`, `flatten`, `ior_to_unit`, `param_vector`, `within_tol`, `vec_min`, `vec_max`, `vec_avg`, `assign_material_everywhere`, `delete_materials`, `main`
- 顶层常量/历史参数：

```text
TOL = 0.2
DELETE_OLD = True
MERGE_STRATEGY = 'average'
AFFECT_SLOTS_ONLY = True
```
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    main()
```

## Compositing_preset.blend

- 文件：[打开源文件](../scripts/library/Compositing_preset.blend)
- 大小：20918180 字节；SHA-256：`c0de114afc60944953534e1cd2c10906c6b89a2c4fdeb85a47e5399f50a7825e`
- 类型：原始二进制 .blend 配套文件；仅保留内容，未打开检查内部场景/合成节点。

## Copy_BlendShape.py

- 文件：[打开源文件](../scripts/library/Copy_BlendShape.py)
- 大小：3464 字节；SHA-256：`f452915d1b293497f0fa29cb6fc8758168a55d1e7e90a664141a2fd3b33c4620`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`remove_suffix`, `copy_blendshapes_for_selected`
- 顶层直接调用 / 主入口：

```python
copy_blendshapes_for_selected()
```

## Copy_render_setting.py

- 文件：[打开源文件](../scripts/library/Copy_render_setting.py)
- 大小：6254 字节；SHA-256：`cc088b185639d93673a51b23c05a08b44451aadc632ff0ec997460822fd375f7`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`copy_simple_props`, `copy_known_ptrs`, `copy_full_render_output_color`, `load_external_scene`, `purge_ids`, `register`, `unregister`
- 操作符/面板 ID：`copyp.copy_render_output_color`, `COPYP_PT_panel`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## Copy_Select_Bone.py

- 文件：[打开源文件](../scripts/library/Copy_Select_Bone.py)
- 大小：1750 字节；SHA-256：`40b7efdc92e2fc2b175831d3bb23b7293323dec6a762931dd8e3c8e88658ea18`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层常量/历史参数：

```text
source_animation_name = 'Walike_Positon'
armature_name = 'DeformationSystem'
bone_collection_name = 'Walkie'
excluded_animation_part = 'Walkie'
```
- 顶层直接调用 / 主入口：

```python
print("关键帧复制完成")
```

## Delet_Selet_Bone_All_Animations.py

- 文件：[打开源文件](../scripts/library/Delet_Selet_Bone_All_Animations.py)
- 大小：1179 字节；SHA-256：`2ad45f62c9fc391f5f322ec4eea4232bbb01acbecf2bb3d92d632aecfe9d1d14`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层直接调用 / 主入口：

```python
print("已移除所选骨骼在所有动作上的动画曲线。")
```

## Delet_unuse_empty.py

- 文件：[打开源文件](../scripts/library/Delet_unuse_empty.py)
- 大小：1769 字节；SHA-256：`b34ac623e54664dc3a9214e7f43ab07e57931b38038e0ba2dfdd91f746522c63`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`get_parent_count`, `validate_empty_hierarchy`, `clean_empty_hierarchy`
- 顶层直接调用 / 主入口：

```python
clean_empty_hierarchy()
```

## Delete_Empty.py

- 文件：[打开源文件](../scripts/library/Delete_Empty.py)
- 大小：2097 字节；SHA-256：`d208804996046134288b2c284d909033243c45ca71dc0b7fc85f802211632895`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`check_children_are_empty`, `menu_func`, `register`, `unregister`
- 操作符/面板 ID：`object.clear_empty`, `OBJECT_PT_clear_empty`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## Delete_Unuse_Materials.py

- 文件：[打开源文件](../scripts/library/Delete_Unuse_Materials.py)
- 大小：1026 字节；SHA-256：`904e19dad20cdf414c505eaa4d6955010483b6651d0652c57f548cd052e99139`
- 类型：Blender Python（需 bpy）；静态语法可解析。

## Enhanced_Normals_Outward.py

- 文件：[打开源文件](../scripts/library/Enhanced_Normals_Outward.py)
- 大小：8991 字节；SHA-256：`67f29f5bf307ec2478f87f6f63ae7d4e8da952d70400ee53f475b7cfe1d456a7`
- 类型：Blender Python（需 bpy、bmesh）。
- 顶层函数：`_fibonacci_directions`, `_bounds`, `_visibility_scores`, `_edge_direction`, `_face_constraints`, `_graph_cut`, `orient_normals_outward`, `main`
- 顶层直接调用 / 主入口：选中活动网格并保持 Object Mode，在文本编辑器中运行脚本。

## Export_Each_Fbx.py

- 文件：[打开源文件](../scripts/library/Export_Each_Fbx.py)
- 大小：1367 字节；SHA-256：`f1694d33d1aeac56c91933de457db4f52deba8f5034a14576c6406250f992cbf`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`export_selected_to_fbx`
- 顶层常量/历史参数：

```text
EXPORT_RELATIVE_PATH = '//Export_People/'
PRESET_NAME = 'Unity_c'
```
- 顶层直接调用 / 主入口：

```python
export_selected_to_fbx()
```

## FK_to_IK.py

- 文件：[打开源文件](../scripts/library/FK_to_IK.py)
- 大小：3642 字节；SHA-256：`c6ef7a39330be14cf82315252900d95e57e9c7b1dfafa50772d4a2f33bf91dbb`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`bake_animation_to_ctrl_bones`

## FK_to_IK_V2.py

- 文件：[打开源文件](../scripts/library/FK_to_IK_V2.py)
- 大小：14030 字节；SHA-256：`64163ed049659e86616141159fa25f6a21941b6457b0eea1098406dc4082a347`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`get_selected_bones`, `disable_ik_and_copy_transforms`, `enable_ik_and_copy_transforms`, `disable_ik_and_copy_transforms_current_frame`, `enable_ik_and_copy_transforms_current_frame`, `bake_selected_ctrl_bones_current_action`, `bake_animation_to_ctrl_bones`, `remove_selected_bones_all_actions_curves`, `register`, `unregister`
- 操作符/面板 ID：`object.disable_ik_and_copy_transforms`, `object.enable_ik_and_copy_transforms`, `object.disable_ik_and_copy_transforms_current_frame`, `object.enable_ik_and_copy_transforms_current_frame`, `object.bake_selected_ctrl_bones_current_action`, `object.bake_animation_to_ctrl_bones`, `object.remove_selected_bones_all_actions_curves`, `VIEW3D_PT_my_tools_panel`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## flexsim_fbx_diffuse_111.py

- 文件：[打开源文件](../scripts/library/flexsim_fbx_diffuse_111.py)
- 大小：2991 字节；SHA-256：`324e71aceb8cae1912a43d275b59caf83cbcd9aef3246e9662b6f2966581cbc9`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`patch_fbx_default_diffuse_to_white`
- 顶层直接调用 / 主入口：

```python
patch_fbx_default_diffuse_to_white()
```

## Follow_Path_Dupli.py

- 文件：[打开源文件](../scripts/library/Follow_Path_Dupli.py)
- 大小：1112 字节；SHA-256：`84c18aa70de2109248853cabe95cb8c8b85a8e89244bb3762ef3e4fe3609a0d9`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层常量/历史参数：

```text
object_name = 'pasted__pasted__mod_lvdai_l_010'
iterations = 37
```

## gaussian/PostShot_PointCloud_Only.py

- 文件：[打开源文件](../scripts/library/gaussian/PostShot_PointCloud_Only.py)
- 大小：26828 字节；SHA-256：`f3cdba3c1eb7defb900bc3dd6e8806a293b07e25bcf86f9e540f516f89be37b7`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`iter_objects_in_collection`, `to_mesh_safe`, `bbox_from_mesh_vertices`, `bbox_volume`, `allocate_counts`, `clamp01`, `linear_to_srgb`, `srgb_pack_255`, `linear_pack_255`, `_dfs_find_image_socket`, `sample_vertices`, `sample_surface`, `point_inside_bvh`, `barycentric_coords`, `sample_volume`, `write_points3D_file`, `export_points_multi`, `collect_meshes_from_collection`, `register`, `unregister`
- 操作符/面板 ID：`postshot3mat4.export`, `POSTSHOT3MAT4_PT_panel`
- 顶层常量/历史参数：

```text
DFS_MAX_DEPTH = 8
IMAGE_INPUT_NAME = 'Base Color'
```
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## gaussian_splat.py

- 文件：[打开源文件](../scripts/library/gaussian_splat.py)
- 大小：41325 字节；SHA-256：`fa9427c9b7e3d5a0ef61a41f478e2880c03a3cf60bf70da5c10a5332199b56f6`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`set_background_to_black`, `restore_background_color`, `iter_objects_in_collection`, `supported_for_bounds`, `store_transforms`, `apply_transforms`, `restore_transforms`, `effective_resolution`, `get_camera_intrinsics_for_settings`, `convert_coordinates`, `convert_rotation`, `ensure_camera_collection`, `clear_postshot_cameras`, `list_postshot_cameras_sorted`, `to_mesh_safe`, `compute_collection_bounds_and_center`, `compute_auto_distance_from_diag`, `create_cameras_on_sphere_for_collection`, `render_png_sequence`, `export_colmap_texts`, `pick_active_color_attribute`, `fetch_color_from_tri`, `barycentric_coords`, `collect_mesh_triangles_from_collection`, `build_global_bvh_from_tri_records`, `point_inside_bvh`, `collect_line_segments_from_collection`, `collect_hair_segments_from_collection`, `collect_particle_positions_from_collection`, `sample_surface_from_tri_records`, `build_global_bvh_from_tri_records`, `sample_volume_with_bvh`, `sample_points_on_segments`, `colorize_particles`, `write_points3D_file`, `export_points_multi`, `register`, `unregister`
- 操作符/面板 ID：`postshot.generate_cameras`, `postshot.preview_apply`, `postshot.preview_prev`, `postshot.preview_next`, `postshot.render_png`, `postshot.export_colmap`, `postshot.export_points`, `POSTSHOT_PT_main`
- 顶层常量/历史参数：

```text
POSTSHOT_CAM_COLLECTION = 'PostShot_Cameras'
POSTSHOT_CAM_TAG = 'PostShotTag'
```
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## GetBoneName.py

- 文件：[打开源文件](../scripts/library/GetBoneName.py)
- 大小：681 字节；SHA-256：`1fce01d238668ffc7b4025b1302cdbd7ceca7f0b4821b0fdc9c615ba2f650357`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 解析警告：路径中的 `\D` 非有效转义；执行前改为原始字符串和实际输出路径。

## Hide_Non-Empty_Objects.py

- 文件：[打开源文件](../scripts/library/Hide_Non-Empty_Objects.py)
- 大小：2071 字节；SHA-256：`fc8723e2837933d218f350922317980634b75a2b5264ebdedc6758a776270524`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`register`, `unregister`
- 操作符/面板 ID：`object.hide_non_empty`, `VIEW3D_PT_hide_non_Empty`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## Hide_Non-Mesh_Objects.py

- 文件：[打开源文件](../scripts/library/Hide_Non-Mesh_Objects.py)
- 大小：2091 字节；SHA-256：`3b0e94eefeadae2f0256fd700cc373f80caf98d355020800b210a39cf358fd6b`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`register`, `unregister`
- 操作符/面板 ID：`object.hide_non_mesh`, `VIEW3D_PT_hide_non_mesh`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## Import_bvh.py

- 文件：[打开源文件](../scripts/library/Import_bvh.py)
- 大小：1999 字节；SHA-256：`9a91969d6edd61911f99776846968c8f26f5f346c4887483f08ed7a01cd4c0e4`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`import_bvh_files`
- 顶层常量/历史参数：

```text
bvh_directory = 'D:\\Resources\\Projects\\3D\\kuang_shan_new_capture\\ProjectFiles\\Action'
apply_scale = True
clear_animation = False
target_fps = 30
```
- 顶层直接调用 / 主入口：

```python
import_bvh_files(bvh_directory, apply_scale, clear_animation, target_fps)
```

## import_terra_b3dms_to_blender.py

- 文件：[打开源文件](../scripts/library/import_terra_b3dms_to_blender.py)
- 大小：33789 字节；SHA-256：`72388283115f74db10cde35ff3f70a262b6e6b8d23013bfae5ed38228d3b528e`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`multiply_column_major`, `normalize_transform`, `column_major_to_matrix`, `matrix_to_column_major`, `read_json`, `resolve_uri`, `tile_content_uris`, `collect_leaf_b3dm`, `extract_glb_bytes`, `count_glb_images`, `geodetic_to_ecef`, `ecef_to_geodetic`, `root_center_ecef`, `make_ecef_to_enu`, `jpeg_sample_precision`, `convert_imported_images_to_jpg`, `rebuild_as_principled`, `remove_previous_collection`, `move_to_collection`, `import_one_glb`, `create_georeference_empty`, `run_tileset_import`, `register`, `unregister`, `open_tileset_picker`
- 操作符/面板 ID：`import_scene.b3dm_highest_lod`
- 顶层常量/历史参数：

```text
IMPORT_COLLECTION_NAME = 'B3DM_最高精度'
GEOREFERENCE_OBJECT_NAME = 'B3DM_Georeference'
JPEG_QUALITY = 95
IDENTITY_COLUMN_MAJOR = (1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0)
WGS84_A = 6378137.0
```
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    open_tileset_picker()
```

## Limit_Select.py

- 文件：[打开源文件](../scripts/library/Limit_Select.py)
- 大小：1848 字节；SHA-256：`ab4e7b8833e515a1280d7f94896b8908b42c7e8990c44e2d76a0914de78cc2d4`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`select_mesh_parts_by_face_count`
- 顶层直接调用 / 主入口：

```python
select_mesh_parts_by_face_count(5)
```

## Maximize UVs.py

- 文件：[打开源文件](../scripts/library/Maximize%20UVs.py)
- 大小：3350 字节；SHA-256：`e611c07b66100bd6f904bd5f55f793ac64faf1be5751ab33bd2970d7a50bb07f`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`register`, `unregister`
- 操作符/面板 ID：`object.maximize_uvs`, `object.pack_islands_individual`, `VIEW3D_PT_maximize_uvs`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## Merge_Point_Different_Object.py

- 文件：[打开源文件](../scripts/library/Merge_Point_Different_Object.py)
- 大小：2125 字节；SHA-256：`8e762c9fb95f3d08e4eb3c20a2355bfd9f3765430cccf6c8cad8245c57abcc81`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`merge_closest_points`
- 顶层常量/历史参数：

```text
merge_threshold = 0.01
```
- 顶层直接调用 / 主入口：

```python
merge_closest_points(selected_objects, merge_threshold)
print("Merging completed.")
```

## metahuman.bmap

- 文件：[打开源文件](../scripts/library/metahuman.bmap)
- 大小：35109 字节；SHA-256：`d03dc1b272f996ea0fe550913a7ac0f0317f8ad7d2b0c97610d8071de4921f3a`
- 类型：文本骨骼映射；342 个含百分号字段的映射头。未确认具体宿主插件版本。

## Motion_To_Curve.py

- 文件：[打开源文件](../scripts/library/Motion_To_Curve.py)
- 大小：1241 字节；SHA-256：`c5079da3e0a43e6cf7818db36555c0ed8f8f9157112d6a19490e8700cf0ec3a5`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`motion_path_to_curve`

## Move_Selected_Origins_To_Bottom.py

- 文件：[打开源文件](../scripts/library/Move_Selected_Origins_To_Bottom.py)
- 大小：2333 字节；SHA-256：`1a7fb7186e4aa078a9c5217baa254cbd42493dca50d0f8f6c900eeba0820c182`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`move_selected_origins_to_world_bottom`

## Object_Drop_Ground.py

- 文件：[打开源文件](../scripts/library/Object_Drop_Ground.py)
- 大小：2155 字节；SHA-256：`a4ba63478693d1038d6ff51561e7e74916a301c29a91e8307ef16425aacf7094`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`register`, `unregister`
- 操作符/面板 ID：`object.ground_object`, `OBJECT_PT_ground_object_panel`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## python batch_render.py

- 文件：[打开源文件](../scripts/library/python%20batch_render.py)
- 大小：1188 字节；SHA-256：`c4f26b593878ca2f3a6eb2d400678527fcc08cfe1987dac5e39cb98c5bfff14e`
- 类型：外部 Python 后台渲染；静态语法可解析。
- 顶层常量/历史参数：

```text
projects = ['C:\\Resources\\Project\\3D\\LScreen_XiaoGuan\\ProjectFiles\\XiaoGuanAnimation0309.blend', 'C:\\Resources\\Project\\3D\\LScreen_XiaoGuan\\ProjectFiles\\XiaoGuanAnimation0310.blend', 'C:\\Resources\\Project\\3D\\LScreen_XiaoGuan\\ProjectFiles\\Compositing_shot1.blend', 'C:\\Resources\\Project\\3D\\LScreen_XiaoGuan\\ProjectFiles\\Compositing_shot2.blend', 'D:\\Resources\\Projects\\3D\\LScreen_XiaoGuan\\ProjectFiles\\Screen1.blend', 'D:\\Resources\\Projects\\3D\\LScreen_XiaoGuan\\ProjectFiles\\screen_final_preview.blend']
```

## Rename UV Channels.py

- 文件：[打开源文件](../scripts/library/Rename%20UV%20Channels.py)
- 大小：5671 字节；SHA-256：`548da681fe718b7db2e859c909c886d51c9170eac396e6fed444bc33b9e6f493`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`register`, `unregister`
- 操作符/面板 ID：`object.rename_uv_channels`, `object.select_uv0`, `object.select_uv1`, `object.remove_uv0`, `object.remove_uv1`, `VIEW3D_PT_rename_uv_channels`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## render_images.py

- 文件：[打开源文件](../scripts/library/render_images.py)
- 大小：838 字节；SHA-256：`aea1d181b19d3e39de839e10a6c411ae50905a419ab0688e4a17d2736deac1d2`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层常量/历史参数：

```text
frame_list = [90, 150, 259, 290, 337, 362, 458, 505, 611, 677, 738, 762]
```
- 顶层直接调用 / 主入口：

```python
bpy.context.scene.frame_set(original_frame)
print("所有帧的渲染完成！")
```

## Rotate_All_Bone_To_Target.py

- 文件：[打开源文件](../scripts/library/Rotate_All_Bone_To_Target.py)
- 大小：3141 字节；SHA-256：`dbe162f1837be73867a516b092ac27bdd801b8169e6ef6dfc06c9c583f261391`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`copy_pose_and_apply_offset_to_all_animations`
- 顶层直接调用 / 主入口：

```python
copy_pose_and_apply_offset_to_all_animations()
```

## Rotate_By_Normal.py

- 文件：[打开源文件](../scripts/library/Rotate_By_Normal.py)
- 大小：4442 字节；SHA-256：`418e3e13748ac662072be1ea7abeb90eaff89616c7cee82770e5b5477c4ce63c`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`calculate_rotation`, `register`, `unregister`
- 操作符/面板 ID：`object.rotate_by_average_normal`, `VIEW3D_PT_rotate_by_average_normal`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    register()
```

## Scene_Redner.py

- 文件：[打开源文件](../scripts/library/Scene_Redner.py)
- 大小：1753 字节；SHA-256：`8bcd5c04ec0895304d42dd1feaf742c411346220e5d32757dc88da94034e035d`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`render_and_save`
- 顶层常量/历史参数：

```text
scenes_to_render = ['1', '5', '6', '7', '8', '9', '4']
save_directory = 'C:\\Resources\\Projects\\3D\\7Sink_Render\\Export\\New'
resolution_x = 1920
resolution_y = 1080
resolution_percentage = 100
```
- 顶层直接调用 / 主入口：

```python
render_and_save(scenes_to_render, save_directory, resolution_x, resolution_y, resolution_percentage)
```

## Send2UE_Fbx.json

- 文件：[打开源文件](../scripts/library/Send2UE_Fbx.json)
- 大小：9341 字节；SHA-256：`fda2840889516b3d48c949976b9b57cde98d33f3aadca6a75be5257e93dbf6ff`
- 类型：Send2UE 配置 JSON；不是可执行脚本。
- 路径与主要变体设置：

```json
{
  "path_mode": "send_to_project",
  "disk_mesh_folder_path": "C:\\Users\\22287",
  "disk_animation_folder_path": "C:\\Users\\22287",
  "unreal_mesh_folder_path": "/Game/Building/Port/",
  "unreal_animation_folder_path": "/Game/untitled_category/untitled_asset/animations/",
  "import_animations": true,
  "extensions": {
    "affixes": {
      "animation_sequence_name_affix": "Anim_",
      "auto_add_asset_name_affixes": true,
      "auto_remove_asset_name_affixes": false,
      "material_name_affix": "M_",
      "show_name_affix_settings": false,
      "skeletal_mesh_name_affix": "SK_",
      "static_mesh_name_affix": "SM_",
      "texture_name_affix": "T_"
    },
    "combine_meshes": {
      "combine_child_meshes": true
    },
    "object_origin": {
      "use_object_origin": true,
      "world_center": [
        0.0,
        0.0,
        0.0
      ]
    },
    "ue2rigify": {},
    "use_collections_as_folders": {
      "use_collections_as_folders": false
    },
    "use_immediate_parent_name": {
      "use_immediate_parent_name": false
    }
  }
}
```

## Send2UE_Fbx_Buildign.json

- 文件：[打开源文件](../scripts/library/Send2UE_Fbx_Buildign.json)
- 大小：9346 字节；SHA-256：`772b776151fb50a9d9de712d0533e484d258124ba8648f1cd52fa0e95fdc7547`
- 类型：Send2UE 配置 JSON；不是可执行脚本。
- 路径与主要变体设置：

```json
{
  "path_mode": "send_to_project",
  "disk_mesh_folder_path": "C:\\Users\\22287",
  "disk_animation_folder_path": "C:\\Users\\22287",
  "unreal_mesh_folder_path": "/Game/Building/Model/Core/",
  "unreal_animation_folder_path": "/Game/untitled_category/untitled_asset/animations/",
  "import_animations": true,
  "extensions": {
    "affixes": {
      "animation_sequence_name_affix": "Anim_",
      "auto_add_asset_name_affixes": true,
      "auto_remove_asset_name_affixes": false,
      "material_name_affix": "M_",
      "show_name_affix_settings": false,
      "skeletal_mesh_name_affix": "SK_",
      "static_mesh_name_affix": "SM_",
      "texture_name_affix": "T_"
    },
    "combine_meshes": {
      "combine_child_meshes": true
    },
    "object_origin": {
      "use_object_origin": true,
      "world_center": [
        0.0,
        0.0,
        0.0
      ]
    },
    "ue2rigify": {},
    "use_collections_as_folders": {
      "use_collections_as_folders": false
    },
    "use_immediate_parent_name": {
      "use_immediate_parent_name": false
    }
  }
}
```

## Send2UE_Fbx_Port.json

- 文件：[打开源文件](../scripts/library/Send2UE_Fbx_Port.json)
- 大小：9151 字节；SHA-256：`4f270c93359628bb917821080f604552ca2075e3b8bfb84a1d472323cb5d426d`
- 类型：Send2UE 配置 JSON；不是可执行脚本。
- 路径与主要变体设置：

```json
{
  "path_mode": "send_to_disk_then_project",
  "disk_mesh_folder_path": "D:\\Resources\\Projects\\3D\\Building\\To_Unreal",
  "disk_animation_folder_path": "D:\\Resources\\Projects\\3D\\Building\\To_Unreal",
  "unreal_mesh_folder_path": "/Game/Port/Model/Core/",
  "unreal_animation_folder_path": "/Game/untitled_category/untitled_asset/animations/",
  "import_animations": true,
  "combine_child_meshes": true,
  "use_collections_as_folders": true,
  "use_object_origin": true,
  "extensions": {
    "affixes": {
      "animation_sequence_name_affix": "Anim_",
      "auto_add_asset_name_affixes": true,
      "auto_remove_asset_name_affixes": false,
      "material_name_affix": "M_",
      "show_name_affix_settings": false,
      "skeletal_mesh_name_affix": "SK_",
      "static_mesh_name_affix": "SM_",
      "texture_name_affix": "T_"
    },
    "ue2rigify": {}
  }
}
```

## Speed_Limit.py

- 文件：[打开源文件](../scripts/library/Speed_Limit.py)
- 大小：1133 字节；SHA-256：`b6196e32c0ff86172c3134dca1c1e2975054ebf83f9994e2393739fbe90f7ddc`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`clamp_velocity`
- 顶层常量/历史参数：

```text
MAX_LINEAR_VELOCITY = 1.0
MAX_ANGULAR_VELOCITY = 2.0
START_FRAME = 10
END_FRAME = 250
```
- 顶层直接调用 / 主入口：

```python
bpy.app.handlers.frame_change_post.append(clamp_velocity)
print("Rigid body velocity clamp script added.")
```

## SurfaceDeform_Bind_Unbind.py

- 文件：[打开源文件](../scripts/library/SurfaceDeform_Bind_Unbind.py)
- 大小：609 字节；SHA-256：`a790583e51938de59b20a6de81b7e51a21f861b06efb4b343d0db6cd53cbc52e`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层常量/历史参数：

```text
modifier_type = 'SurfaceDeform'
```

## sync bone rotate.py

- 文件：[打开源文件](../scripts/library/sync%20bone%20rotate.py)
- 大小：2289 字节；SHA-256：`ed22836c41ed4a66e84d36ad3474dd1146d4d57f747b8d7b339c36d18db93364`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`synchronize_bone_direction_only`
- 顶层直接调用 / 主入口：

```python
synchronize_bone_direction_only()
```

## sync roll length

- 文件：[打开源文件](../scripts/library/sync%20roll%20length)
- 大小：2282 字节；SHA-256：`6615cd883a72395b69a8e5ca0fab57c0578f9223fbe55f35179e7c2b50c05616`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`synchronize_selected_bones_to_others`
- 顶层直接调用 / 主入口：

```python
synchronize_selected_bones_to_others()
```

## transfer_custom_normals_to_baked.py

- 文件：[打开源文件](../scripts/library/transfer_custom_normals_to_baked.py)
- 大小：5256 字节；SHA-256：`2e9a216ad8c8f02a51de85746d44f1a5165aa41d550000bd9331e653c1e4ea2f`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`find_pairs`, `add_transfer_modifier`, `apply_modifier`, `transfer_all_custom_normals`
- 顶层常量/历史参数：

```text
MODIFIER_NAME = 'Transfer Custom Normals'
APPLY_MODIFIERS = True
```
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    TRANSFER_RESULT = transfer_all_custom_normals(bpy.context)
```

## Wheel_totate.py

- 文件：[打开源文件](../scripts/library/Wheel_totate.py)
- 大小：6922 字节；SHA-256：`ffcd84f4adbe6bcab1d08a3d9ed2f88a5a3c062f234c6de07983e259feb85c4b`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`get_active_armature`, `get_armature`, `axis_index`, `pose_bone_world_matrix`, `sample_world_positions`, `cumulative_lengths`, `clear_rotation_fcurves`, `ensure_anim_data`, `main`
- 顶层常量/历史参数：

```text
ARMATURE_OBJ_NAME = 'Armature'
DRIVER_BONE_NAME = 'rotate'
TARGET_BONE_NAME = 'rotate'
RADIUS = 0.574
ROT_AXIS = 'Y'
SIGN = 1.0
FRAME_START = 1
FRAME_END = 120
CLEAR_EXISTING_KEYS = True
ROTATION_MODE = 'XYZ'
USE_BASE_OFFSET = True
```
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    main()
```

## 物体动画转换为骨骼动画.py

- 文件：[打开源文件](../scripts/library/%E7%89%A9%E4%BD%93%E5%8A%A8%E7%94%BB%E8%BD%AC%E6%8D%A2%E4%B8%BA%E9%AA%A8%E9%AA%BC%E5%8A%A8%E7%94%BB.py)
- 大小：2834 字节；SHA-256：`596f76f081029e1f69c762a6be1dd7b021083707a488452ee224a285b073c79d`
- 类型：Blender Python（需 bpy）；静态语法可解析。
- 顶层函数：`get_armature_and_root_bone`, `bind_object_to_bone`, `copy_animation`, `main`
- 顶层直接调用 / 主入口：

```python
if __name__ == "__main__":
    main("Bone")
```

## blender denoise animation.b.txt

- 文件：[打开源文件](<../scripts/library/blender%20denoise%20animation.b.txt>)
- 大小：220 字节；SHA-256：`9f901857c2a98133cdb6ea90afb48eb09d31c189b567b12097492770db044d6e`
- 类型：历史 Blender 命令行调用，不是 Blender Python 源文件。
- 历史参数：factory-startup、background、enable-autoexec、外部 Python 路径，以及硬编码的 blend 文件路径。
- 顶层调用：直接用 Blender CLI 以后台方式打开指定 blend 并执行外部 Animation_Denoise.py；所有路径都必须按当前任务重定向。

## convert_delighter_textures.py

- 文件：[打开源文件](../scripts/library/convert_delighter_textures.py)
- 大小：5993 字节；SHA-256：`96a2e37ee2832852387049b2108159977e5355a4464396d41c37c3c1bd874c32`
- 类型：独立 Python CLI（Pillow），不依赖 bpy；静态语法可解析。
- 顶层函数：texture_paths_from_mtl、convert_in_place、main。
- 顶层历史参数：DEFAULT_MTL 指向旧 Blender OBJ/MTL 工程；命令行可传入 mtl、size 和 quality。
- 主入口：读取 MTL 的 map_Kd 记录，临时 JPEG 经读取校验后以 os.replace 覆盖源贴图。

## 版本选择

- 同类脚本不视作等价版本；按分类索引中的范围和差异选择。
- PostShot 全功能采集与 PointCloud Only 使用不同的面板和操作符，可按需单独使用或配合；仍需在实际 Blender 版本中验证。
