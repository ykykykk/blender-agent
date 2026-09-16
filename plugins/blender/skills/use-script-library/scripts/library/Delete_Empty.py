bl_info = {
    "name": "Clear Empty",
    "author": "Your Name",
    "version": (1, 0),
    "blender": (2, 80, 0),
    "location": "View3D > Toolbar > Clear Empty",
    "description": "Delete empty objects without non-empty children or with only empty children",
    "warning": "",
    "wiki_url": "",
    "category": "Object",
}

import bpy

def check_children_are_empty(obj):
    if not obj.children:
        return True
    for child in obj.children:
        if child.type != 'EMPTY':
            return False
        if not check_children_are_empty(child):
            return False
    return True

class OBJECT_OT_clear_empty(bpy.types.Operator):
    bl_idname = "object.clear_empty"
    bl_label = "Clear Empty"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        objs_to_delete = []

        for obj in bpy.context.selected_objects:
            if obj.type == 'EMPTY' and check_children_are_empty(obj):
                objs_to_delete.append(obj)

        bpy.ops.object.select_all(action='DESELECT')
        for obj in objs_to_delete:
            obj.select_set(True)
            bpy.ops.object.select_hierarchy(direction='CHILD', extend=True)
        bpy.ops.object.delete()

        return {'FINISHED'}

class OBJECT_PT_clear_empty(bpy.types.Panel):
    bl_label = "Clear Empty"
    bl_idname = "OBJECT_PT_clear_empty"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Clear Empty"

    def draw(self, context):
        layout = self.layout
        layout.operator("object.clear_empty")

def menu_func(self, context):
    self.layout.operator(OBJECT_OT_clear_empty.bl_idname)

def register():
    bpy.utils.register_class(OBJECT_OT_clear_empty)
    bpy.utils.register_class(OBJECT_PT_clear_empty)
    bpy.types.VIEW3D_MT_object.append(menu_func)

def unregister():
    bpy.utils.unregister_class(OBJECT_OT_clear_empty)
    bpy.utils.unregister_class(OBJECT_PT_clear_empty)
    bpy.types.VIEW3D_MT_object.remove(menu_func)

if __name__ == "__main__":
    register()
