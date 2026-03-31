import os
from openai import OpenAI
from .ppt_processor import process_ppt
from .pdf_processor import process_pdf
from .word_processor import process_doc

class DocumentProcessor:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
    
    def process_file(self, file_path):
        file_ext = os.path.splitext(file_path)[1].lower()
        if file_ext in ['.pptx', '.ppt']:
            return process_ppt(file_path)
        elif file_ext in ['.docx', '.doc']:
            return process_doc(file_path)
        elif file_ext == '.pdf':
            return process_pdf(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {file_ext}") 