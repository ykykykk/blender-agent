import bpy

print("Starting script...")

# Iterate over all selected objects
for obj in bpy.context.selected_editable_objects:
    print(f"Checking object: {obj.name}")

    # Process only if the object is a mesh
    if obj.type == 'MESH':
        print(f"Object {obj.name} is a mesh. Attempting to clear custom split normals.")

        # Set the object as the active object
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode='OBJECT')

        # Attempt to clear custom split normals data
        try:
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
            print(f"Custom split normals cleared for: {obj.name}")
        except Exception as e:
            print(f"Failed to clear custom split normals for {obj.name}: {e}")

print("Script finished.")
