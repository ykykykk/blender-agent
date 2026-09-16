import bpy
import bmesh

def select_mesh_parts_by_face_count(limit):
    # 确保在编辑模式
    if bpy.context.object.mode != 'EDIT':
        bpy.ops.object.mode_set(mode='EDIT')

    # 获取当前的mesh对象和BMesh数据
    obj = bpy.context.edit_object
    me = obj.data
    bm = bmesh.from_edit_mesh(me)

    # 如果"limit" vertex group不存在，则创建它
    if "limit" not in obj.vertex_groups:
        obj.vertex_groups.new(name="limit")
    limit_group_index = obj.vertex_groups["limit"].index

    # 清除所有选择
    bpy.ops.mesh.select_all(action='DESELECT')
    bm.select_flush(False)

    # 初始化所有面的标记为False
    for face in bm.faces:
        face.tag = False

    # 遍历所有的面
    for face in bm.faces:
        if face.tag:
            continue
        
        # 选择当前面并获取所有与其连接的面
        face.select = True
        bmesh.update_edit_mesh(me)
        bpy.ops.mesh.select_linked(delimit=set())
        
        # 获取所有已选择的面
        selected_faces = [f for f in bm.faces if f.select]
        
        # 如果面数小于或等于限制，则将这些面的顶点添加到"limit" vertex group
        if len(selected_faces) <= limit:
            for f in selected_faces:
                for v in f.verts:
                    v[bm.verts.layers.deform.active][limit_group_index] = 1.0
                f.tag = True
        else:
            for f in selected_faces:
                f.tag = True

        # 清除所有选择
        bpy.ops.mesh.select_all(action='DESELECT')
        bm.select_flush(False)

    # 更新mesh
    bmesh.update_edit_mesh(me)

# 使用函数，例如将面数小于或等于10的块的顶点添加到"limit" vertex group
select_mesh_parts_by_face_count(5)
