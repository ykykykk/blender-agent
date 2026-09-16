import bpy
import os

# 自定义相对路径（相对于当前 .blend 文件）
EXPORT_RELATIVE_PATH = "//Export_People/"  # 相对路径，表示在当前 .blend 文件所在目录的 exports 文件夹下

# FBX 预设名称
PRESET_NAME = "Unity_c"  # 修改为实际存在的 FBX 预设名称

def export_selected_to_fbx():
    # 获取绝对路径
    export_path = bpy.path.abspath(EXPORT_RELATIVE_PATH)

    # 确保路径存在
    if not os.path.exists(export_path):
        os.makedirs(export_path)
        print(f"Created export directory: {export_path}")

    # 获取选中的对象
    selected_objects = bpy.context.selected_objects
    if not selected_objects:
        print("No objects selected!")
        return

    # 遍历选中的对象，逐个导出
    for obj in selected_objects:
        # 设置导出的文件名和完整路径
        filename = f"{obj.name}.fbx"
        filepath = os.path.join(export_path, filename)

        # 选择当前对象
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)

        # 按预设导出 FBX
        bpy.ops.export_scene.fbx(
            filepath=filepath,
            use_selection=True,
            preset=PRESET_NAME
        )
        print(f"Exported: {obj.name} -> {filepath}")

# 调用函数
export_selected_to_fbx()
