import bpy

def motion_path_to_curve(obj):
    # Ensure object has motion path
    if not obj.motion_path:
        print(f"Object {obj.name} has no motion path!")
        return None
    
    # Create a new curve data object
    curve_data = bpy.data.curves.new(name=f"{obj.name}_motion_path_curve", type='CURVE')
    curve_data.dimensions = '3D'
    
    # Create a new spline in the curve
    polyline = curve_data.splines.new('POLY')
    
    # Set the number of points in the spline to match the motion path points
    polyline.points.add(len(obj.motion_path.points) - 1)
    
    # Assign motion path coordinates to the curve points
    for idx, point in enumerate(obj.motion_path.points):
        x, y, z = point.co
        polyline.points[idx].co = (x, y, z, 1)  # The last value is the homogeneous coordinate (set to 1 for usual cases)
    
    # Link curve data to scene
    curve_object = bpy.data.objects.new(f"{obj.name}_motion_path_curve_obj", curve_data)
    bpy.context.collection.objects.link(curve_object)
    
    return curve_object

# Assuming you want to convert motion path of the active object
active_obj = bpy.context.active_object
if active_obj:
    motion_path_to_curve(active_obj)
