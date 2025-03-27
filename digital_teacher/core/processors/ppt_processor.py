from pptx import Presentation
import win32com.client
import pythoncom
import time
from utils.ppt_utils import convert_ppt_to_pptx
from utils.image_utils import capture_window, save_image_to_base64
import os

def process_ppt(ppt_path):
    """处理PPT文件"""
    if ppt_path.lower().endswith('.ppt'):
        pptx_path = convert_ppt_to_pptx(ppt_path)
        try:
            content = _process_pptx(pptx_path)
            return content
        finally:
            try:
                os.remove(pptx_path)
            except:
                pass
    else:
        return _process_pptx(ppt_path)

def _process_pptx(pptx_path):
    """处理PPTX文件"""
    # 初始化COM
    pythoncom.CoInitialize()
    
    try:
        prs = Presentation(pptx_path)
        content = []
        
        try:
            powerpoint = win32com.client.Dispatch("PowerPoint.Application")
            powerpoint.Visible = True
            presentation = powerpoint.Presentations.Open(os.path.abspath(pptx_path))
            has_powerpoint = True
        except Exception as e:
            print(f"PowerPoint COM对象访问失败: {str(e)}")
            print("将使用纯文本模式处理PPT...")
            powerpoint = None
            presentation = None
            has_powerpoint = False
        
        for slide_number, slide in enumerate(prs.slides, 1):
            slide_content = {
                'slide_number': slide_number,
                'title': '',
                'content': [],
                'notes': '',
                'image': None
            }
            
            if slide.shapes.title:
                slide_content['title'] = slide.shapes.title.text.strip()
            
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    text = shape.text.strip()
                    if text and text != slide_content['title']:
                        slide_content['content'].append(text)
            
            if slide.has_notes_slide:
                notes_slide = slide.notes_slide
                if notes_slide and notes_slide.notes_text_frame:
                    slide_content['notes'] = notes_slide.notes_text_frame.text.strip()
            
            if has_powerpoint:
                try:
                    presentation.Slides(slide_number).Select()
                    time.sleep(0.5)
                    image = capture_window("PowerPoint")
                    if image:
                        slide_content['image'] = save_image_to_base64(image)
                except Exception as e:
                    print(f"幻灯片 {slide_number} 截图失败: {str(e)}")
            
            content.append(slide_content)
        
        return content
        
    except Exception as e:
        print(f"处理PPT文件时出错: {str(e)}")
        return [{
            "slide_number": 1,
            "title": "处理错误",
            "content": [f"处理PPT时发生错误: {str(e)}"],
            "notes": ""
        }]
    finally:
        # 清理资源
        if 'presentation' in locals() and presentation:
            try:
                presentation.Close()
            except:
                pass
        
        if 'powerpoint' in locals() and powerpoint:
            try:
                powerpoint.Quit()
            except:
                pass
        
        # 取消COM初始化
        pythoncom.CoUninitialize() 