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
        if not pptx_path or not os.path.exists(pptx_path):
            print(f"PPT转换失败，文件不存在: {pptx_path}")
            return [{
                "slide_number": 1,
                "title": "文件错误",
                "content": ["PPT文件转换失败，无法处理"],
                "notes": ""
            }]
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
    content = []

    try:
        prs = Presentation(pptx_path)
    except Exception as e:
        print(f"无法打开PPTX文件: {str(e)}")
        return [{
            "slide_number": 1,
            "title": "文件错误",
            "content": [f"无法打开PPT文件: {str(e)}"],
            "notes": ""
        }]

    has_powerpoint = False
    powerpoint = None
    presentation = None

    try:
        pythoncom.CoInitialize()
        powerpoint = win32com.client.Dispatch("PowerPoint.Application")
        powerpoint.Visible = False
        presentation = powerpoint.Presentations.Open(os.path.abspath(pptx_path), WithWindow=False)
        has_powerpoint = True
        print("PowerPoint COM对象初始化成功")
    except Exception as e:
        print(f"PowerPoint COM对象访问失败: {str(e)}")
        print("将使用纯文本模式处理PPT...")
        has_powerpoint = False

    try:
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

            content.append(slide_content)

    except Exception as e:
        print(f"处理PPT文件时出错: {str(e)}")

    finally:
        if presentation:
            try:
                presentation.Close()
            except:
                pass

        if powerpoint:
            try:
                powerpoint.Quit()
            except:
                pass

        try:
            pythoncom.CoUninitialize()
        except:
            pass

    if not content:
        content = [{
            "slide_number": 1,
            "title": "处理错误",
            "content": ["处理PPT时发生错误"],
            "notes": ""
        }]

    return content