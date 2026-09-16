import bpy

# 设置速度上限
MAX_LINEAR_VELOCITY = 1.0  # 线速度上限
MAX_ANGULAR_VELOCITY = 2.0  # 角速度上限（弧度每秒）

# 设置生效的时间范围（帧数）
START_FRAME = 10
END_FRAME = 250

def clamp_velocity(scene, depsgraph):
    frame = scene.frame_current
    if START_FRAME <= frame <= END_FRAME:
        for obj in [d.object for d in depsgraph.object_instances if d.object.rigid_body]:
            # 线速度限制
            linear_velocity = obj.rigid_body.linear_velocity
            if linear_velocity.length > MAX_LINEAR_VELOCITY:
                obj.rigid_body.linear_velocity = (linear_velocity.normalized() * MAX_LINEAR_VELOCITY)

            # 角速度限制
            angular_velocity = obj.rigid_body.angular_velocity
            if angular_velocity.length > MAX_ANGULAR_VELOCITY:
                obj.rigid_body.angular_velocity = (angular_velocity.normalized() * MAX_ANGULAR_VELOCITY)

# 将clamp_velocity函数添加到帧更改后处理器中
bpy.app.handlers.frame_change_post.append(clamp_velocity)

print("Rigid body velocity clamp script added.")
