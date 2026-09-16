import bpy
import os

def render_and_save(scenes_to_render, save_directory, resolution_x, resolution_y, resolution_percentage):
    # 确保保存目录存在
    if not os.path.exists(save_directory):
        os.makedirs(save_directory)

    # 保存当前活动场景，以便稍后恢复
    original_scene = bpy.context.window.scene

    for scene_name in scenes_to_render:
        if scene_name in bpy.data.scenes:
            scene = bpy.data.scenes[scene_name]
            bpy.context.window.scene = scene
            
            # 设置渲染分辨率和分辨率百分比
            scene.render.resolution_x = resolution_x
            scene.render.resolution_y = resolution_y
            scene.render.resolution_percentage = resolution_percentage
            
            bpy.ops.render.render(write_still=True)
            
            # 保存渲染结果
            save_path = os.path.join(save_directory, scene_name + ".png")
            bpy.data.images['Render Result'].save_render(filepath=save_path)
            print(f"Saved render of scene '{scene_name}' to '{save_path}'")

    # 恢复原始活动场景
    bpy.context.window.scene = original_scene

# 使用函数
scenes_to_render = ["1","5","6","7","8","9","4"]  # 您可以根据需要修改这些场景名字
save_directory = r"C:\Resources\Projects\3D\7Sink_Render\Export\New" # 修改为您想要保存渲染结果的目录
resolution_x = 1920  # 您可以根据需要修改这个值
resolution_y = 1080  # 您可以根据需要修改这个值
resolution_percentage = 100  # 您可以根据需要修改这个值，范围是1-100

render_and_save(scenes_to_render, save_directory, resolution_x, resolution_y, resolution_percentage)
