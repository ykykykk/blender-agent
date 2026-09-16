import bpy
from mathutils import Vector

def get_armature_and_root_bone(armature_obj_name):
    armature_obj = bpy.data.objects.get(armature_obj_name)
    if not armature_obj or "Root" not in armature_obj.data.bones:
        raise ValueError(f"'Root' bone not found in armature '{armature_obj_name}'. Please check the bone's name.")
    return armature_obj

def bind_object_to_bone(obj, bone_name, armature_obj):
    # 删除所有动画
    obj.animation_data_clear()

    bpy.context.scene.frame_set(1)  # 设置为第一帧
    
    modifier = obj.modifiers.new(name="ArmatureDeform", type='ARMATURE')
    modifier.object = armature_obj
    obj.parent = armature_obj
    obj.parent_type = 'BONE'
    obj.parent_bone = bone_name

def copy_animation(obj, armature_obj, bone_name):
    if not obj.animation_data:
        return

    for axis in ['location', 'rotation_euler']:
        for j in range(3):  # x, y, z
            fcurve = obj.animation_data.action.fcurves.find(axis, index=j)
            if not fcurve:
                continue
            for keyframe_point in fcurve.keyframe_points:
                bpy.context.scene.frame_set(int(keyframe_point.co[0]))
                if axis == 'location':  # 位置
                    armature_obj.pose.bones[bone_name].location[j] = obj.matrix_world.translation[j]
                else:  # 旋转
                    armature_obj.pose.bones[bone_name].rotation_euler[j] = obj.matrix_world.to_euler('XYZ')[j]
                
                armature_obj.keyframe_insert(data_path=f"pose.bones[\"{bone_name}\"].{axis}", index=j)

def main(armature_obj_name):
    armature_obj = get_armature_and_root_bone(armature_obj_name)
    selected_meshes = [obj for obj in bpy.context.selected_objects if obj.type == 'MESH']

    if not selected_meshes:
        print("No meshes selected.")
        return

    bpy.ops.object.mode_set(mode='EDIT')  # 切换到编辑模式
    root_bone = armature_obj.data.edit_bones["Root"]
    
    for obj in selected_meshes:
        bone_name = obj.name + "_Bone"
        bone = armature_obj.data.edit_bones.new(bone_name)
        bone.head = root_bone.head
        bone.tail = root_bone.head + Vector((0, 0, 1))
        bone.parent = root_bone
        bone.roll = root_bone.roll

    bpy.ops.object.mode_set(mode='POSE')  # 切换到姿态模式来复制动画

    for obj in selected_meshes:
        bone_name = obj.name + "_Bone"
        copy_animation(obj, armature_obj, bone_name)  # 1. 骨骼先复制模型的动画
        bind_object_to_bone(obj, bone_name, armature_obj)  # 2. 模型删除动画，然后骨骼绑定模型
        armature_obj.pose.bones[bone_name].rotation_mode = 'XYZ'

if __name__ == "__main__":
    main("Bone")  # 替换为您的骨骼物体的名称
