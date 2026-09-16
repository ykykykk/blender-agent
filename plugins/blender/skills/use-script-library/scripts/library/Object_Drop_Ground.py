bl_info = {
    "name": "Ground Object",
    "description": "Ground selected objects and move them to the contact point with the ground",
    "author": "YK",
    "version": (1, 0),
    "blender": (3, 0, 0),
    "location": "Object > Ground Object",
    "category": "Object",
}

import bpy
import mathutils


class GroundObjectOperator(bpy.types.Operator):
    """Ground object operator"""
    bl_idname = "object.ground_object"
    bl_label = "Ground Object"

    def execute(self, context):
     for obj in context.selected_objects:
        # Duplicate the object and apply all modifiers
        obj_copy = obj.copy()
        obj_copy.data = obj_copy.data.copy()
        bpy.context.scene.collection.objects.link(obj_copy)
        bpy.context.view_layer.objects.active = obj_copy

        # Apply all modifiers
        for mod in obj_copy.modifiers:
            bpy.ops.object.modifier_apply(modifier=mod.name)

        # Get the vertices in world space
        vertices = [obj_copy.matrix_world @ v.co for v in obj_copy.data.vertices]

        # Calculate the minimum Z value
        min_z = min([v.z for v in vertices])

        # Move the original object to the ground level
        obj.location.z -= min_z

        # Delete the copy
        bpy.ops.object.delete({"selected_objects": [obj_copy]})

     return {"FINISHED"}


class OBJECT_PT_ground_object_panel(bpy.types.Panel):
    """Creates a Panel in the Object properties window"""
    bl_label = "Ground Object"
    bl_idname = "OBJECT_PT_ground_object_panel"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "object"

    def draw(self, context):
        layout = self.layout

        # Add the operator button
        layout.operator("object.ground_object", text="Ground Object")


def register():
    bpy.utils.register_class(GroundObjectOperator)
    bpy.utils.register_class(OBJECT_PT_ground_object_panel)


def unregister():
    bpy.utils.unregister_class(GroundObjectOperator)
    bpy.utils.unregister_class(OBJECT_PT_ground_object_panel)


if __name__ == "__main__":
    register()
