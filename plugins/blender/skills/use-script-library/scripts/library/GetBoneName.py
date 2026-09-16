import bpy

# 获取当前场景
scene = bpy.context.scene

# 确保两个骨骼对象被选中
selected_bones = [obj for obj in scene.objects if obj.type == 'ARMATURE' and obj.select_get()]

if len(selected_bones) != 2:
    print("请确保选择了两个骨骼对象。")
else:
    bone_names = []
    for bone in selected_bones:
        bone_names.extend(bone.data.bones.keys())

    # 将骨骼名字输出到文本文件
        with open("D:\\Resources\\Projects\\3D\\UE5_People\\ProjectFiles\DH\BoneName.txt", "w") as file:
            for name in bone_names:
                file.write(name + "\n")


    print("骨骼名字已经输出到文件。")
