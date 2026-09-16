import bpy
import os

# 配置：设置文件夹路径和导入选项
bvh_directory = r"D:\Resources\Projects\3D\kuang_shan_new_capture\ProjectFiles\Action"  # 替换为你的BVH文件路径
apply_scale = True  # 是否自动应用比例调整
clear_animation = False  # 是否清除动画关键帧数据
target_fps = 30  # 设置目标 FPS

def import_bvh_files(directory, apply_scale=True, clear_animation=False, target_fps=30):
    if not os.path.exists(directory):
        print(f"目录不存在: {directory}")
        return

    # 获取目录中的所有 BVH 文件
    bvh_files = [f for f in os.listdir(directory) if f.endswith('.bvh')]
    if not bvh_files:
        print(f"未在目录中找到 BVH 文件: {directory}")
        return

    for bvh_file in bvh_files:
        bvh_path = os.path.join(directory, bvh_file)
        print(f"导入文件: {bvh_path}")
        
        # 导入 BVH 文件
        bpy.ops.import_anim.bvh(
            filepath=bvh_path,
            filter_glob="*.bvh",
            global_scale=1.0,  # 全局缩放比例
            frame_start=1,  # 起始帧
            use_fps_scale=True  # 启用 Scale FPS
        )

        # 设置目标 FPS
        if bpy.context.scene.render.fps != target_fps:
            bpy.context.scene.render.fps = target_fps
            print(f"设置目标 FPS 为 {target_fps}")

        # 应用比例
        if apply_scale:
            obj = bpy.context.selected_objects[0]
            obj.scale = (1.0, 1.0, 1.0)  # 设置为所需比例
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

        # 清理动画关键帧
        if clear_animation:
            for action in bpy.data.actions:
                bpy.data.actions.remove(action)

    print("BVH 文件导入完成。")

# 调用函数
import_bvh_files(bvh_directory, apply_scale, clear_animation, target_fps)
