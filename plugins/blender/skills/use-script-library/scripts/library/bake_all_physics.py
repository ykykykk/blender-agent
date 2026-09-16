import bpy

def rebake_physics():
    # 1. 对使用点缓存系统（cloth、soft body、粒子）的物理模拟：
    # 先清除所有的点缓存
    bpy.ops.ptcache.free_bake_all()
    # 然后重新烘焙所有点缓存
    bpy.ops.ptcache.bake_all()
    
    # 2. 对流体模拟（包括烟雾域）：
    # 遍历场景中所有物体，寻找Fluid域
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type == 'FLUID' and hasattr(mod, "domain_settings") and mod.domain_settings:
                # 将当前物体设为激活对象（fluid烘焙需要正确的上下文）
                bpy.context.view_layer.objects.active = obj
                # 清除该物体的流体缓存
                bpy.ops.fluid.free_all()
                # 重新烘焙该物体的流体数据
                bpy.ops.fluid.bake_all()
    
    # 3. 对刚体模拟：
    # 先清除现有刚体烘焙数据
    bpy.ops.rigidbody.free_bake()
    # 再将刚体模拟烘焙到关键帧上
    bpy.ops.rigidbody.bake_to_keyframes()

if __name__ == "__main__":
    rebake_physics()
