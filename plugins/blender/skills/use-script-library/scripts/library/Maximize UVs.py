bl_info = {
    "name": "Maximize UVs",
    "author": "Your Name",
    "version": (1, 0),
    "blender": (3, 0, 0),
    "location": "View3D > Tool Shelf > Maximize UVs",
    "description": "Maximize UVs for selected objects individually",
    "warning": "",
    "doc_url": "",
    "category": "UV",
}

import bpy

class OBJECT_OT_maximize_uvs(bpy.types.Operator):
    bl_idname = "object.maximize_uvs"
    bl_label = "Maximize UVs"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        selected_objects = context.selected_objects

        # Deselect all objects
        bpy.ops.object.select_all(action='DESELECT')

        for obj in selected_objects:
            if obj.type == 'MESH':
                # Select only the current object
                obj.select_set(True)
                context.view_layer.objects.active = obj

                bpy.ops.object.mode_set(mode='EDIT')
                bpy.ops.mesh.select_all(action='SELECT')
                bpy.ops.uv.unwrap(method='CONFORMAL', margin=0, fill_holes=False, correct_aspect=True)
                bpy.ops.object.mode_set(mode='OBJECT')

                # Deselect the current object after processing
                obj.select_set(False)

        # Reselect originally selected objects
        for obj in selected_objects:
            obj.select_set(True)

        return {'FINISHED'}

class OBJECT_OT_pack_islands_individual(bpy.types.Operator):
    bl_idname = "object.pack_islands_individual"
    bl_label = "Pack Islands Individually"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        selected_objects = context.selected_objects

        # Deselect all objects
        bpy.ops.object.select_all(action='DESELECT')

        for obj in selected_objects:
            if obj.type == 'MESH':
                # Select only the current object
                obj.select_set(True)
                context.view_layer.objects.active = obj

                bpy.ops.object.mode_set(mode='EDIT')
                bpy.ops.uv.select_all(action='SELECT')
                bpy.ops.uv.pack_islands(rotate=False, margin=0.001)
                bpy.ops.object.mode_set(mode='OBJECT')

                # Deselect the current object after processing
                obj.select_set(False)

        # Reselect originally selected objects
        for obj in selected_objects:
            obj.select_set(True)

        return {'FINISHED'}



class VIEW3D_PT_maximize_uvs(bpy.types.Panel):
    bl_label = "Maximize UVs"
    bl_idname = "VIEW3D_PT_maximize_uvs"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Maximize UVs"

    def draw(self, context):
        layout = self.layout
        layout.operator("object.maximize_uvs")
        layout.operator("object.pack_islands_individual")
      

def register():
    bpy.utils.register_class(OBJECT_OT_maximize_uvs)
    bpy.utils.register_class(OBJECT_OT_pack_islands_individual)
   
    bpy.utils.register_class(VIEW3D_PT_maximize_uvs)

def unregister():
    bpy.utils.unregister_class(OBJECT_OT_maximize_uvs)
    bpy.utils.unregister_class(OBJECT_OT_pack_islands_individual)
   
    bpy.utils.unregister_class(VIEW3D_PT_maximize_uvs)

if __name__ == "__main__":
    register()
