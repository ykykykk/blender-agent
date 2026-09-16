bl_info = {
    "name": "Rename and Remove UV Channels",
    "author": "Your Name",
    "version": (1, 0),
    "blender": (2, 80, 0),
    "location": "View3D > Tool Shelf > UV Channels",
    "description": "Rename and remove UV channels for selected objects",
    "warning": "",
    "doc_url": "",
    "category": "UV",
}

import bpy

class OBJECT_OT_rename_uv_channels(bpy.types.Operator):
    bl_idname = "object.rename_uv_channels"
    bl_label = "Rename UV Channels"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        selected_objects = context.selected_objects

        for obj in selected_objects:
            if obj.type == 'MESH':
                uv_textures = obj.data.uv_layers

                # Rename or create UV0
                if len(uv_textures) >= 1:
                    uv_textures[0].name = "UVMap"
                else:
                    uv_textures.new(name="UVMap")

                # Rename or create UV1
                if len(uv_textures) >= 2:
                    uv_textures[1].name = "SimpleBake"
                else:
                    uv_textures.new(name="SimpleBake")

        return {'FINISHED'}

class OBJECT_OT_select_uv0(bpy.types.Operator):
    bl_idname = "object.select_uv0"
    bl_label = "Select UV0"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        selected_objects = context.selected_objects

        # Deselect all objects
        bpy.ops.object.select_all(action='DESELECT')

        for obj in selected_objects:
            if obj.type == 'MESH':
                uv_textures = obj.data.uv_layers
                for uv_layer in uv_textures:
                    if uv_layer.name == "UVMap":
                        uv_layer.active = True
                        bpy.ops.object.mode_set(mode='EDIT')
                        bpy.ops.mesh.select_all(action='SELECT')
                        bpy.ops.uv.select_all(action='SELECT')
                        bpy.ops.object.mode_set(mode='OBJECT')

                        # Select the object after processing
                        obj.select_set(True)

        return {'FINISHED'}

class OBJECT_OT_select_uv1(bpy.types.Operator):
    bl_idname = "object.select_uv1"
    bl_label = "Select UV1"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        selected_objects = context.selected_objects

        # Deselect all objects
        bpy.ops.object.select_all(action='DESELECT')

        for obj in selected_objects:
            if obj.type == 'MESH':
                uv_textures = obj.data.uv_layers
                for uv_layer in uv_textures:
                    if uv_layer.name == "SimpleBake":
                        uv_layer.active = True
                        bpy.ops.object.mode_set(mode='EDIT')
                        bpy.ops.mesh.select_all(action='SELECT')
                        bpy.ops.uv.select_all(action='SELECT')
                        bpy.ops.object.mode_set(mode='OBJECT')

                        # Select the object after processing
                        obj.select_set(True)

        return {'FINISHED'}

class OBJECT_OT_remove_uv0(bpy.types.Operator):
    bl_idname = "object.remove_uv0"
    bl_label = "Remove UV0"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        selected_objects = context.selected_objects

        for obj in selected_objects:
            if obj.type == 'MESH':
                uv_textures = obj.data.uv_layers
                for uv_layer in uv_textures:
                    if uv_layer.name == "UVMap":
                        uv_textures.remove(uv_layer)
                        break

        return {'FINISHED'}

class OBJECT_OT_remove_uv1(bpy.types.Operator):
    bl_idname = "object.remove_uv1"
    bl_label = "Remove UV1"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        selected_objects = context.selected_objects

        for obj in selected_objects:
            if obj.type == 'MESH':
                uv_textures = obj.data.uv_layers
                for uv_layer in uv_textures:
                    if uv_layer.name == "SimpleBake":
                        uv_textures.remove(uv_layer)
                        break

        return {'FINISHED'}

class VIEW3D_PT_rename_uv_channels(bpy.types.Panel):
    bl_label = "Rename and Remove UV Channels"
    bl_idname = "VIEW3D_PT_rename_uv_channels"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "UV Channels"

    def draw(self, context):
        layout = self.layout
        layout.operator("object.rename_uv_channels")
        layout.operator("object.select_uv0")
        layout.operator("object.select_uv1")
        layout.operator("object.remove_uv0")
        layout.operator("object.remove_uv1")

def register():
    bpy.utils.register_class(OBJECT_OT_rename_uv_channels)
    bpy.utils.register_class(OBJECT_OT_select_uv0)
    bpy.utils.register_class(OBJECT_OT_select_uv1)
    bpy.utils.register_class(OBJECT_OT_remove_uv0)
    bpy.utils.register_class(OBJECT_OT_remove_uv1)
    bpy.utils.register_class(VIEW3D_PT_rename_uv_channels)

def unregister():
    bpy.utils.unregister_class(OBJECT_OT_rename_uv_channels)
    bpy.utils.unregister_class(OBJECT_OT_select_uv0)
    bpy.utils.unregister_class(OBJECT_OT_select_uv1)
    bpy.utils.unregister_class(OBJECT_OT_remove_uv0)
    bpy.utils.unregister_class(OBJECT_OT_remove_uv1)
    bpy.utils.unregister_class(VIEW3D_PT_rename_uv_channels)

if __name__ == "__main__":
    register()
