import bpy

def get_parent_count(obj):
    """计算物体的父级层级深度"""
    count = 0
    while obj.parent:
        count += 1
        obj = obj.parent
    return count

def validate_empty_hierarchy(obj):
    """验证空物体层级是否可删除"""
    if obj.type != 'EMPTY':
        return False, []

    delete_list = [obj.name]
    can_delete = True

    for child in obj.children:
        child_deletable, child_names = validate_empty_hierarchy(child)
        if not child_deletable:
            can_delete = False
        else:
            delete_list.extend(child_names)

    return can_delete, delete_list if can_delete else []

def clean_empty_hierarchy():
    deleted_count = 0
    processed = set()

    # 收集所有待处理空物体
    candidates = []
    for obj in bpy.context.selected_objects:
        if obj.type == 'EMPTY' and obj.name not in processed:
            deletable, delete_list = validate_empty_hierarchy(obj)
            if deletable:
                candidates.extend(delete_list)

    # 按层级深度排序（从深到浅）
    candidates = sorted(
        {name for name in candidates},  # 去重
        key=lambda x: get_parent_count(bpy.data.objects[x]),
        reverse=True
    )

    # 执行删除
    for obj_name in candidates:
        if obj_name in bpy.data.objects and obj_name not in processed:
            obj = bpy.data.objects[obj_name]
            if obj.type == 'EMPTY':
                bpy.data.objects.remove(obj, do_unlink=True)
                processed.add(obj_name)
                deleted_count += 1

    print(f"成功删除 {deleted_count} 个空物体")
    bpy.context.view_layer.update()

# 执行清理
clean_empty_hierarchy()