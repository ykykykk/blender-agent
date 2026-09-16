import bpy

def remove_suffix(name):
    """去除对象名称中的 .数字 后缀"""
    if '.' in name and name.split('.')[-1].isdigit():
        return name.rsplit('.', 1)[0]
    return name

def copy_blendshapes_for_selected():
    # 获取用户选中的对象
    selected_objects = [obj for obj in bpy.context.selected_objects if obj.type == 'ARMATURE']
    
    if not selected_objects:
        print("请先选中骨骼对象！")
        return

    for armature in selected_objects:
        # 判断是否是以 .001 命名的骨骼
        if '.001' not in armature.name:
            print(f"{armature.name} 不符合命名规则，跳过")
            continue

        # 获取对应的目标骨骼
        target_armature_name = armature.name.replace('.001', '')
        target_armature = bpy.data.objects.get(target_armature_name)
        if not target_armature:
            print(f"目标骨骼 {target_armature_name} 不存在，跳过")
            continue

        print(f"处理骨骼：{armature.name} -> {target_armature_name}")

        # 遍历源骨骼的子对象（网格）
        for child in armature.children:
            if child.type == 'MESH':  # 确保处理的是网格对象
                source_name = child.name
                source_base_name = remove_suffix(source_name)  # 去掉 .数字 后缀

                # 在目标骨骼的子对象中寻找匹配的网格
                target_obj = None
                for target_child in target_armature.children:
                    if target_child.type == 'MESH' and remove_suffix(target_child.name) == source_base_name:
                        target_obj = target_child
                        break

                if not target_obj:
                    print(f"未找到与 {source_name} 匹配的目标网格，跳过")
                    continue

                # 确保源对象有形态键
                if not child.data.shape_keys:
                    print(f"源网格 {source_name} 没有形态键，跳过")
                    continue

                # 如果目标对象没有形态键或没有 Basis，则创建一个 Basis 键
                if not target_obj.data.shape_keys or "Basis" not in target_obj.data.shape_keys.key_blocks:
                    target_obj.shape_key_add(name="Basis", from_mix=False)
                    print(f"已为目标网格 {target_obj.name} 创建 Basis 形态键")

                # 删除目标对象的其他形态键（保留 Basis）
                for key_block in list(target_obj.data.shape_keys.key_blocks):
                    if key_block.name != "Basis":
                        target_obj.shape_key_remove(key_block)
                print(f"已删除目标网格 {target_obj.name} 的其他形态键（保留 Basis）")

                # 复制形态键
                for key_block in child.data.shape_keys.key_blocks:
                    if key_block.name != "Basis":  # 跳过基础形态键
                        # 新建目标形态键
                        new_key = target_obj.shape_key_add(name=key_block.name, from_mix=False)
                        for i, v in enumerate(key_block.data):
                            new_key.data[i].co = v.co
                        print(f"已将形态键 {key_block.name} 从 {source_name} 复制到 {target_obj.name}")

# 执行操作
copy_blendshapes_for_selected()
