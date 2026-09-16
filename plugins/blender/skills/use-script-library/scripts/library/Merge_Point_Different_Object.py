import bpy
import bmesh
from mathutils import Vector
from itertools import combinations, product

def merge_closest_points(selected_objects, merge_threshold):
    bpy.ops.object.mode_set(mode='OBJECT')  # Ensure operations are in Object mode

    for obj_a, obj_b in combinations(selected_objects, 2):
        # Create a bmesh for each object
        bm_a = bmesh.new()
        bm_a.from_mesh(obj_a.data)
        bm_a.verts.ensure_lookup_table()
        bm_b = bmesh.new()
        bm_b.from_mesh(obj_b.data)
        bm_b.verts.ensure_lookup_table()

        # Create a mapping of vertices to their global positions
        verts_a_global = {v: obj_a.matrix_world @ v.co for v in bm_a.verts}
        verts_b_global = {v: obj_b.matrix_world @ v.co for v in bm_b.verts}

        # Find the closest pairs of vertices between the objects
        for vert_a, vert_b in product(bm_a.verts, bm_b.verts):
            if vert_a.index != vert_b.index:  # Check if not comparing the same vertex
                dist = (verts_a_global[vert_a] - verts_b_global[vert_b]).length
                if dist < merge_threshold:
                    # Calculate the global midpoint
                    mid_point_global = (verts_a_global[vert_a] + verts_b_global[vert_b]) / 2
                    # Transform to each object's local space
                    vert_a.co = bm_a.verts[vert_a.index].co.lerp(obj_a.matrix_world.inverted() @ mid_point_global, 0.5)
                    vert_b.co = bm_b.verts[vert_b.index].co.lerp(obj_b.matrix_world.inverted() @ mid_point_global, 0.5)

        # Write the changes back to the mesh
        bm_a.to_mesh(obj_a.data)
        bm_a.free()  # Release the bmesh
        obj_a.data.update()  # Update mesh data

        bm_b.to_mesh(obj_b.data)
        bm_b.free()  # Release the bmesh
        obj_b.data.update()  # Update mesh data

# Get all selected objects
selected_objects = bpy.context.selected_objects

# Set the merge threshold
merge_threshold = 0.01

# Run the function
merge_closest_points(selected_objects, merge_threshold)

print("Merging completed.")
