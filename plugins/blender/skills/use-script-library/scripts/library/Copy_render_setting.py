bl_info = {
    "name": "Copy Render/Output/ColorMgmt from External .blend (Blender 4.5, No Compositing)",
    "blender": (4, 5, 0),
    "category": "Render",
    "version": (1, 0, 0),
    "author": "ChatGPT",
    "description": "从外部 .blend 的指定 Scene 复制：Render（含 Cycles/Eevee+Ray Tracing）、Output、Color Management；临时加载后清理无残留（不复制合成 Compositing）",
}

import bpy, os

# 仅复制简单 RNA 属性类型，避免只读/集合/指针导致报错
_SIMPLE_TYPES = {'BOOLEAN', 'INT', 'FLOAT', 'STRING', 'ENUM'}

def copy_simple_props(src, dst):
    for prop in src.bl_rna.properties:
        pid = prop.identifier
        if pid == "rna_type" or prop.is_readonly:
            continue
        if prop.type in _SIMPLE_TYPES:
            try:
                setattr(dst, pid, getattr(src, pid))
            except Exception:
                pass  # 版本/枚举差异时安全跳过

def copy_known_ptrs(src, dst, names):
    for n in names:
        try:
            s = getattr(src, n, None)
            d = getattr(dst, n, None)
            if s is not None and d is not None:
                copy_simple_props(s, d)
        except Exception:
            pass

def copy_full_render_output_color(src_scene, dst_scene):
    # 1) 渲染引擎（Eevee/Cycles/Workbench）
    try:
        dst_scene.render.engine = src_scene.render.engine
    except Exception:
        pass

    # 2) Render 主体（Film / Sampling / Motion Blur / Stamp / Performance …）
    copy_simple_props(src_scene.render, dst_scene.render)

    # 3) Output 图像设置与输出路径
    copy_simple_props(src_scene.render.image_settings, dst_scene.render.image_settings)
    try:
        dst_scene.render.filepath = src_scene.render.filepath
    except Exception:
        pass

    # 4) Cycles 全量
    if hasattr(src_scene, "cycles") and hasattr(dst_scene, "cycles"):
        copy_simple_props(src_scene.cycles, dst_scene.cycles)

    # 5) Eevee Next 全量 + Ray Tracing 子结构
    if hasattr(src_scene, "eevee") and hasattr(dst_scene, "eevee"):
        copy_simple_props(src_scene.eevee, dst_scene.eevee)
        # 4.5 中 Eevee Ray Tracing 的详细选项在 ray_tracing_options 指针下：
        copy_known_ptrs(src_scene.eevee, dst_scene.eevee, ["ray_tracing_options"])

    # 6) Color Management（场景级）
    #   - view_settings（Look/Exposure/Gamma…）
    #   - display_settings（Display Device）
    #   - sequencer_colorspace_settings（VSE）
    try: copy_simple_props(src_scene.view_settings, dst_scene.view_settings)
    except Exception: pass
    try: copy_simple_props(src_scene.display_settings, dst_scene.display_settings)
    except Exception: pass
    try: copy_simple_props(src_scene.sequencer_colorspace_settings, dst_scene.sequencer_colorspace_settings)
    except Exception: pass

def load_external_scene(filepath, scene_name):
    with bpy.data.libraries.load(filepath, link=False) as (df, dt):
        if scene_name not in df.scenes:
            raise ValueError("来源 Scene 不存在")
        dt.scenes = [scene_name]
    return dt.scenes[0]  # 临时 Scene（将在复制后删除）

def purge_ids(ids):
    # 批量删除，随后清理孤儿，避免任何残留
    try:
        bpy.data.batch_remove(ids=ids)
    except Exception:
        for x in ids:
            try:
                if isinstance(x, bpy.types.Scene):
                    bpy.data.scenes.remove(x, do_unlink=True)
            except Exception:
                pass
    try:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception:
        pass

# ---------------- UI & Operator ----------------
class COPYP_Props(bpy.types.PropertyGroup):
    filepath: bpy.props.StringProperty(name="外部 .blend", subtype='FILE_PATH')

    def _scene_items(self, _ctx):
        p = self.filepath
        if not p or not os.path.exists(p):
            return []
        try:
            with bpy.data.libraries.load(p, link=False) as (df, _dt):
                return [(s, s, "") for s in df.scenes]
        except Exception:
            return []
    src_scene: bpy.props.EnumProperty(name="来源 Scene", items=_scene_items)

class COPYP_OT_Copy(bpy.types.Operator):
    bl_idname = "copyp.copy_render_output_color"
    bl_label = "复制到当前场景（不含合成）"
    bl_description = "从外部 .blend 的指定 Scene 复制 Render/Output/Color Management 到当前场景（不复制 Compositing）"

    def execute(self, context):
        p = context.window_manager.copyp_props
        if not p.filepath or not os.path.exists(p.filepath):
            self.report({'ERROR'}, "文件不存在")
            return {'CANCELLED'}
        if not p.src_scene:
            self.report({'ERROR'}, "请选择来源 Scene")
            return {'CANCELLED'}

        src_tmp = load_external_scene(p.filepath, p.src_scene)
        try:
            copy_full_render_output_color(src_tmp, context.scene)
        finally:
            purge_ids([src_tmp])

        self.report({'INFO'}, "复制完成：Render（含 Cycles/Eevee+Ray Tracing）/ Output / Color Management")
        return {'FINISHED'}

class COPYP_PT_Panel(bpy.types.Panel):
    bl_label = "Copy Render/Output/ColorMgmt (External, 4.5)"
    bl_idname = "COPYP_PT_panel"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"
    def draw(self, context):
        layout = self.layout
        p = context.window_manager.copyp_props
        layout.prop(p, "filepath")
        layout.prop(p, "src_scene", text="来源 Scene")
        layout.operator("copyp.copy_render_output_color", icon='DUPLICATE')

classes = (COPYP_Props, COPYP_OT_Copy, COPYP_PT_Panel)

def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.WindowManager.copyp_props = bpy.props.PointerProperty(type=COPYP_Props)

def unregister():
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
    del bpy.types.WindowManager.copyp_props

if __name__ == "__main__":
    register()
