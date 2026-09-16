bl_info = {
    "name": "Hide Non-Mesh Objects",
    "description": "Hide all non-mesh objects in the scene",
    "author": "Your Name",
    "version": (1, 0),
    "blender": (2, 80, 0),
    "location": "Object > Hide Non-Mesh Objects",
    "category": "Object",
}

import bpy

class OBJECT_OT_hide_non_mesh(bpy.types.Operator):
    bl_idname = "object.hide_non_mesh"
    bl_label = "Hide Non-Mesh Objects"
    bl_description = "Hide all non-mesh objects in the scene"

    def execute(self, context):
        # 获取场景中的所有物体
        all_objects = bpy.context.view_layer.objects

        # 遍历所有物体，如果不是网格物体则隐藏
        for obj in all_objects:
             if obj.type not in ['MESH', 'CURVE', 'FONT','ARMATURE']:
                obj.hide_set(True)

        return {'FINISHED'}

class VIEW3D_PT_hide_non_mesh(bpy.types.Panel):
    bl_label = "Hide Non-Mesh Objects"
    bl_idname = "VIEW3D_PT_hide_non_mesh"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Object'
    
    def draw(self, context):
        layout = self.layout
        
        # 添加执行按钮
        layout.operator(OBJECT_OT_hide_non_mesh.bl_idname)
        
        # 添加对象属性（Object Properties）面板中的自定义快捷键
        #obj = context.active_object
       # col = layout.column()
       # col.label(text="Custom Shortcuts:")
       # col.operator("wm.context_set_value", text="Assign Key").value = "space_data.show_only_render"
       # col.operator("wm.context_modal_mouse", text="Click").variable = "space_data.show_only_render"
       # col.operator("wm.context_modal_mouse", text="Click Alt").variable = "space_data.show_only_render_invert"
        
def register():
    bpy.utils.register_class(OBJECT_OT_hide_non_mesh)
    bpy.utils.register_class(VIEW3D_PT_hide_non_mesh)

def unregister():
    bpy.utils.unregister_class(OBJECT_OT_hide_non_mesh)
    bpy.utils.unregister_class(VIEW3D_PT_hide_non_mesh)

if __name__ == "__main__":
    register()
