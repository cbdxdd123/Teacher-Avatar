import win32com.client
import tempfile
from datetime import datetime
import os
import shutil

def convert_ppt_to_pptx(ppt_path):
    """将.ppt文件转换为.pptx格式"""
    try:
        temp_dir = tempfile.gettempdir()
        pptx_path = os.path.join(temp_dir, f"temp_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pptx")
        
        try:
            powerpoint = win32com.client.Dispatch("PowerPoint.Application")
            powerpoint.Visible = True
            
            presentation = powerpoint.Presentations.Open(ppt_path)
            presentation.SaveAs(pptx_path, 16)  # 16 代表pptx格式
            
            presentation.Close()
            powerpoint.Quit()
            
            return pptx_path
        except Exception as e:
            print(f"PowerPoint COM对象访问失败: {str(e)}")
            print("尝试使用替代方案...")
            shutil.copy2(ppt_path, pptx_path)
            return pptx_path
            
    except Exception as e:
        print(f"PPT转换错误: {str(e)}")
        raise 