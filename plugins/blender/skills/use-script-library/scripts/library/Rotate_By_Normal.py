bl_info = {
    "name": "Rotate Objects by Average Normal",
    "author": "Your Name",
    "version": (1, 0),
    "blender": (2, 80, 0),
    "location": "View3D > Sidebar > Rotate by Normal",
    "description": "Rotates the objects based on the average normal of selected faces",
    "warning": "",
    "wiki_url": "",
    "category": "Object",
}
import bpy
import bmesh
from mathutils import Vector, Matrix
from bpy.types import Operator, Panel

def calculate_rotation(obj, target_vector, restrict_axis=None):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()

    selected_faces = [face for face in bm.faces if face.select]
    if not selected_faces:
        return None

    avg_normal = Vector((0, 0, 0))
    for face in selected_faces:
        avg_normal += face.normal

    avg_normal /= len(selected_faces)
    avg_normal.normalize()

    world_normal = obj.matrix_world.to_3x3() @ avg_normal
    world_normal.normalize()

    if restrict_axis:
        world_normal[restrict_axis] = 0
        world_normal.normalize()

    rotation_quaternion = world_normal.rotation_difference(target_vector)

    return rotation_quaternion

class OBJECT_OT_rotate_by_average_normal(Operator):
    bl_idname = "object.rotate_by_average_normal"
    bl_label = "Rotate Objects by Average Normal"
    bl_options = {'REGISTER', 'UNDO'}

    axis: bpy.props.EnumProperty(
        items=[
            ('Y', "Y", ""),
            ('Z', "Z", "")
        ],
        name="Target Axis",
        description="Choose target axis",
        default='Y'
    )

    restrict_axis: bpy.props.EnumProperty(
        items=[
            ('NONE', "None", ""),
            ('X', "X", ""),
            ('Y', "Y", ""),
            ('Z', "Z", "")
        ],
        name="Restrict Axis",
        description="Choose axis to restrict",
        default='NONE'
    )

    def execute(self, context):
        selected_objects = context.selected_objects

        for obj in selected_objects:
            if obj.type != 'MESH':
                continue

            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.mode_set(mode='EDIT')

            target_vector = Vector((0, 1, 0)) if self.axis == 'Y' else Vector((0, 0, 1))
            restrict_axis = None if self.restrict_axis == 'NONE' else ['X', 'Y', 'Z'].index(self.restrict_axis)

            rotation_quaternion = calculate_rotation(obj, target_vector, restrict_axis)
            if not rotation_quaternion:
                bpy.ops.object.mode_set(mode='OBJECT')
                continue

            original_location = obj.location.copy()
            obj.matrix_world = obj.matrix_world @ Matrix.Translation(-obj.matrix_world.to_translation()) @ obj.matrix_world.to_3x3().to_4x4().inverted() @ rotation_quaternion.to_matrix().to_4x4() @ obj.matrix_world.to_3x3().to_4x4() @ Matrix.Translation(obj.matrix_world.to_translation())
            obj.location = original_location

            bpy.ops.object.mode_set(mode='OBJECT')

        return {'FINISHED'}

class VIEW3D_PT_rotate_by_average_normal(Panel):
    bl_label = "Rotate by Normal"
    bl_idname = "VIEW3D_PT_rotate_by_average_normal"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Rotate by Normal"

    def draw(self, context):
        layout = self.layout
        op = layout.operator("object.rotate_by_average_normal", text="Align to Y Axis")
        op.axis = 'Y'
        op.restrict_axis = 'NONE'
        
        op = layout.operator("object.rotate_by_average_normal", text="Align to Y Axis (Restrict to Z)")
        op.axis = 'Y'
        op.restrict_axis = 'Z'
        
        op = layout.operator("object.rotate_by_average_normal", text="Align to Z Axis")
        op.axis = 'Z'
        op.restrict_axis = 'NONE'
        
        op = layout.operator("object.rotate_by_average_normal", text="Align to Z Axis (Restrict to Y)")
        op.axis = 'Z'
        op.restrict_axis = 'Y'


def register():
    bpy.utils.register_class(OBJECT_OT_rotate_by_average_normal)
    bpy.utils.register_class(VIEW3D_PT_rotate_by_average_normal)

def unregister():
    bpy.utils.unregister_class(OBJECT_OT_rotate_by_average_normal)
    bpy.utils.unregister_class(VIEW3D_PT_rotate_by_average_normal)

if __name__ == "__main__":
    register()
