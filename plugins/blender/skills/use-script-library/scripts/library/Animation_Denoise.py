import bpy
import os
import glob
import shutil
import struct

# === 用户设置：原始序列目录 和 降噪后目标目录 ===
input_dir  = r"D:\Resources\Projects\3D\VR_Space\Export\Tian_he_Images_2"
output_dir = r"D:\Resources\Projects\3D\VR_Space\Export\Tian_he_Images_3"
# =======================================================

# 1. 自动检测 EXR 位深（16 或 32）通过解析 EXR 文件头
def detect_exr_bit_depth(path):
    with open(path, 'rb') as f:
        f.read(4)  # magic number
        f.read(4)  # version field
        while True:
            # 读取属性名（null 结尾）
            name_bytes = bytearray()
            while True:
                b = f.read(1)
                if not b:
                    return '16'
                if b == b'\x00':
                    break
                name_bytes += b
            name = name_bytes.decode('ascii')
            if name == '':
                break
            # 跳过类型名
            while f.read(1) != b'\x00':
                pass
            # 属性数据大小
            size = int.from_bytes(f.read(4), 'little')
            data = f.read(size)
            if name == 'channels':
                # 频道子头：name\0 + pixelType (4 bytes)
                idx = data.find(b'\x00')
                pos = idx + 1
                pixelType = int.from_bytes(data[pos:pos+4], 'little')
                # OpenEXR PixelType: 1=HALF, 0=FLOAT
                return '16' if pixelType == 1 else '32'
    return '16'

# 检测首帧位深
first_exr = next(f for f in os.listdir(input_dir) if f.lower().endswith('.exr'))
bit_depth = detect_exr_bit_depth(os.path.join(input_dir, first_exr))
print(f"Detected EXR bit depth: {bit_depth}-bit")

# 2. 准备：创建输出目录并复制原始序列（保留源文件）
os.makedirs(output_dir, exist_ok=True)
for fn in os.listdir(input_dir):
    if fn.lower().endswith('.exr'):
        shutil.copy2(
            os.path.join(input_dir, fn),
            os.path.join(output_dir, fn)
        )

# 3. 场景设置：Cycles + OptiX 与降噪配置
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
# 强制开启 OptiX GPU 设备
prefs = bpy.context.preferences
cycles_prefs = prefs.addons['cycles'].preferences
cycles_prefs.compute_device_type = 'OPTIX'
for dev in cycles_prefs.devices:
    dev.use = (dev.type == 'OPTIX')
# 选择 OptiX 降噪器
scene.cycles.denoiser = 'OPTIX'
scene.cycles.use_denoising = True

# 4. 输出格式与自动位深
scene.render.filepath = output_dir + os.sep
scene.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
scene.render.image_settings.color_depth = bit_depth
scene.render.use_file_extension = True

# 5. 启用必需 Passes
view_layer = scene.view_layers[0]
view_layer.use_pass_vector = True
view_layer.cycles.use_denoising_data = True

# 6. 自动检测帧范围（假设文件名为数字命名，如 0001.exr）
paths = sorted(glob.glob(os.path.join(output_dir, '*.exr')))
frames = [int(os.path.splitext(os.path.basename(p))[0]) for p in paths]
scene.frame_start = min(frames)
scene.frame_end   = max(frames)
print(f"Processing frames {scene.frame_start} to {scene.frame_end}")

# 7. 执行 OptiX 时间域降噪（空参模式读取 scene.render.filepath & frame_start/end）
bpy.ops.cycles.denoise_animation()
print(f"Temporal denoise complete: frames {scene.frame_start}–{scene.frame_end}")
