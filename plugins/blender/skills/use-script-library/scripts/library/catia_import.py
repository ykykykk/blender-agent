# Blender-Add-on-Information
bl_info = {
    "name": "CSV FEA 属性导入工具",
    "author": "Gemini",
    "version": (5, 3),
    "blender": (3, 4, 0),
    "location": "3D视图 > UI面板(N键) > FEA 工具",
    "description": "从CSV导入FEA数据，将应力值作为原始数据存入顶点颜色属性。",
    "warning": "推荐使用Blender 3.4及以上版本。属性传递需使用几何节点。",
    "doc_url": "",
    "category": "Import-Export",
}

import bpy
import csv
import os

# --- 辅助函数：读取CSV数据（坐标+应力） ---
def read_csv_stress_data(filepath):
    """
    读取CSV文件，仅返回坐标和应力浮点数列表。
    - 坐标: 列索引 1,2,3
    - 应力值: 列索引 8 (兼容新格式) 或 4 (兼容旧格式)
    """
    coords, stresses = [], []
    encodings_to_try = ['utf-8-sig', 'gbk']
    last_exception = None

    for encoding in encodings_to_try:
        try:
            coords, stresses = [], []
            with open(filepath, 'r', encoding=encoding, newline='') as csvfile:
                reader = csv.reader(csvfile)
                header = next(reader)
                
                for row in reader:
                    try:
                        x = float(row[1]) / 1000.0
                        y = float(row[2]) / 1000.0
                        z = float(row[3]) / 1000.0
                        coords.append((x, y, z))
                        
                        stress = 0.0
                        try: # 优先尝试新格式的第9列
                            stress = float(row[8])
                        except (ValueError, IndexError): # 失败则尝试旧格式的第5列
                            stress = float(row[4])
                        stresses.append(stress)
                        
                    except (ValueError, IndexError):
                        continue
            
            if not stresses: continue
            return coords, stresses, None
        
        except Exception as e:
            last_exception = str(e)
            
    return [], [], f"读取CSV文件失败: {last_exception}"

# --- 操作：导入CSV为带颜色属性的点云 ---
class OBJECT_OT_import_csv_stress_attribute(bpy.types.Operator):
    bl_idname = "object.import_csv_stress_attribute"
    bl_label = "1. 导入应力到顶点色"
    bl_options = {'REGISTER', 'UNDO'}

    filepath: bpy.props.StringProperty(subtype='FILE_PATH')
    filter_glob: bpy.props.StringProperty(default='*.csv', options={'HIDDEN'})
    
    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        coords, stresses, error_msg = read_csv_stress_data(self.filepath)

        if error_msg:
            self.report({'ERROR'}, error_msg)
            return {'CANCELLED'}
            
        if not coords:
            self.report({'ERROR'}, "CSV文件中未找到有效数据。")
            return {'CANCELLED'}

        mesh_name = os.path.basename(self.filepath) + "_StressData"
        mesh = bpy.data.meshes.new(name=mesh_name)
        mesh.from_pydata(coords, [], [])
        obj = bpy.data.objects.new(name=mesh_name, object_data=mesh)
        context.collection.objects.link(obj)

        # 创建一个顶点颜色类型的属性
        color_attr = mesh.color_attributes.new(name='StressValue', type='FLOAT_COLOR', domain='POINT')
        
        # 将原始应力值存入红色(R)通道
        for i, stress_val in enumerate(stresses):
            color_attr.data[i].color = (stress_val, 0.0, 0.0, 1.0)

        self.report({'INFO'}, f"成功导入 {len(coords)} 个点，并将应力值存入'StressValue'顶点色的R通道。")
        return {'FINISHED'}

# --- UI 面板 (Blender 4.x+) ---
class OBJECT_PT_csv_tools_panel(bpy.types.Panel):
    bl_label = "FEA 属性工具"
    bl_idname = "OBJECT_PT_csv_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "FEA 工具"

    def draw(self, context):
        layout = self.layout
        box = layout.box()
        box.label(text="应力属性可视化 (Blender 4+)", icon='NODETREE')
        
        col = box.column(align=True)
        col.label(text="第一步: 导入数据")
        col.operator(OBJECT_OT_import_csv_stress_attribute.bl_idname, icon='IMPORT')
        
        col = box.column(align=True)
        col.separator()
        col.label(text="第二步: 用几何节点传递属性")
        col.label(text="1. 选中STL, 添加'几何节点'修改器并新建。")
        col.label(text="2. 使用'采样最近的'等节点网络,")
        col.label(text="   将点云的'StressValue'(颜色)属性传递过来。")
        col.label(text="3. 用'存储命名属性'将这个颜色属性保存到STL上。")

        col = box.column(align=True)
        col.separator()
        col.label(text="第三步: 在着色器中使用属性")
        col.label(text="1. 为STL新建材质, 打开着色器编辑器。")
        col.label(text="2. 添加'属性'节点, 名称填入'StressValue'。")
        col.label(text="3. 添加'分离颜色'节点。")
        col.label(text="4. 将'属性'节点的'颜色'输出, 连接到'分离颜色'。")
        col.label(text="5. 将'分离颜色'的'红(R)'通道输出,")
        col.label(text="   连接到'颜色渐变'节点的系数输入。")

# --- 注册 ---
def register():
    bpy.utils.register_class(OBJECT_OT_import_csv_stress_attribute)
    bpy.utils.register_class(OBJECT_PT_csv_tools_panel)

def unregister():
    bpy.utils.unregister_class(OBJECT_OT_import_csv_stress_attribute)
    bpy.utils.unregister_class(OBJECT_PT_csv_tools_panel)

if __name__ == "__main__":
    register()

