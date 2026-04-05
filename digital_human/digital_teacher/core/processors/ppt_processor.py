from pptx import Presentation
from utils.ppt_utils import convert_ppt_to_pptx
import os


def process_ppt(ppt_path):
    """处理PPT文件（支持.ppt和.pptx）"""
    if ppt_path.lower().endswith('.ppt'):
        # 尝试转换为pptx
        pptx_path = convert_ppt_to_pptx(ppt_path)
        if pptx_path and os.path.exists(pptx_path):
            try:
                content = _process_pptx(pptx_path)
                # 清理临时文件
                try:
                    os.remove(pptx_path)
                except:
                    pass
                return content
            except Exception as e:
                print(f"处理转换后的PPTX失败: {str(e)}")
                try:
                    os.remove(pptx_path)
                except:
                    pass
        
        # 转换失败，返回错误信息
        return [{
            'slide_number': 1,
            'title': '格式不支持',
            'content': [
                '无法读取 .ppt 格式的文件。',
                '',
                '解决方案：',
                '1. 请将文件另存为 .pptx 格式后重新上传',
                '2. 或使用 Microsoft PowerPoint 打开后保存为 .pptx 格式',
                '3. 确保 PowerPoint 已安装且未在运行其他任务'
            ],
            'notes': '',
            'image': None
        }]
    else:
        return _process_pptx(ppt_path)


def _process_pptx(pptx_path):
    """处理PPTX文件 - 使用python-pptx库"""
    content = []
    
    try:
        prs = Presentation(pptx_path)
    except Exception as e:
        print(f"无法打开PPTX文件: {str(e)}")
        return [{
            'slide_number': 1,
            'title': '文件错误',
            'content': [f'无法打开PPT文件: {str(e)}'],
            'notes': '',
            'image': None
        }]
    
    try:
        for slide_number, slide in enumerate(prs.slides, 1):
            slide_content = {
                'slide_number': slide_number,
                'title': '',
                'content': [],
                'notes': '',
                'image': None
            }
            
            # 提取标题
            if slide.shapes.title:
                slide_content['title'] = slide.shapes.title.text.strip()
            
            # 提取所有文本内容
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    text = shape.text.strip()
                    if text and text != slide_content['title']:
                        slide_content['content'].append(text)
            
            # 提取备注
            if slide.has_notes_slide:
                notes_slide = slide.notes_slide
                if notes_slide and notes_slide.notes_text_frame:
                    slide_content['notes'] = notes_slide.notes_text_frame.text.strip()
            
            content.append(slide_content)
            
    except Exception as e:
        print(f"处理PPTX文件时出错: {str(e)}")
        return [{
            'slide_number': 1,
            'title': '处理错误',
            'content': [f'处理PPT文件时出错: {str(e)}'],
            'notes': '',
            'image': None
        }]
    
    return content
