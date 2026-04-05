import win32com.client
import pythoncom
import tempfile
from datetime import datetime
import os
import shutil
import time

def convert_ppt_to_pptx(ppt_path):
    """将.ppt文件转换为.pptx格式"""
    if not os.path.exists(ppt_path):
        print(f"源文件不存在: {ppt_path}")
        return None

    temp_dir = tempfile.gettempdir()
    pptx_path = os.path.join(temp_dir, f"temp_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pptx")

    try:
        pythoncom.CoInitialize()
        try:
            powerpoint = win32com.client.Dispatch("PowerPoint.Application")

            abs_ppt_path = os.path.abspath(ppt_path)
            print(f"正在打开PPT: {abs_ppt_path}")
            presentation = powerpoint.Presentations.Open(abs_ppt_path, WithWindow=False)
            print(f"PPT已打开，幻灯片数量: {presentation.Slides.Count}")
            
            # 确保目录存在
            temp_dir = os.path.dirname(pptx_path)
            os.makedirs(temp_dir, exist_ok=True)
            
            print(f"正在保存为PPTX: {pptx_path}")
            # 使用正确的格式代码: ppSaveAsOpenXMLPresentation = 24
            presentation.SaveAs(pptx_path, 24)
            print(f"保存命令已执行")
            
            presentation.Close()
            print(f"PPT已关闭")
            powerpoint.Quit()
            print(f"PowerPoint已退出")

            try:
                pythoncom.CoUninitialize()
            except:
                pass

            time.sleep(1)  # 增加等待时间

            if os.path.exists(pptx_path):
                print(f"PPT转换成功: {pptx_path}")
                return pptx_path
            else:
                print(f"PPT转换后文件不存在: {pptx_path}")
                return None

        except Exception as e:
            print(f"PowerPoint COM转换失败: {str(e)}")
            try:
                pythoncom.CoUninitialize()
            except:
                pass
            print("提示: 请将PPT文件另存为 .pptx 格式后重新上传")
            return None

    except Exception as e:
        print(f"PPT转换错误: {str(e)}")
        print("提示: 请将PPT文件另存为 .pptx 格式后重新上传")
        return None