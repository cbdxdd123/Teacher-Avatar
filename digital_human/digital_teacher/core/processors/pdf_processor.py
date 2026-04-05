import fitz  # PyMuPDF


def process_pdf(pdf_path):
    """处理PDF文件 - 按实际页面返回内容"""
    try:
        doc = fitz.open(pdf_path)
        
        pages = []
        
        for page_num, page in enumerate(doc, 1):
            # 提取页面文本
            text = page.get_text().strip()
            
            # 将文本按段落分割
            paragraphs = [p.strip() for p in text.split('\n') if p.strip()]
            
            pages.append({
                'slide_number': page_num,
                'title': f'第 {page_num} 页',
                'content': paragraphs,
                'notes': '',
                'image': None
            })
        
        doc.close()
        
        if not pages:
            return [{
                'slide_number': 1,
                'title': '文档为空',
                'content': [],
                'notes': '',
                'image': None
            }]
        
        return pages
        
    except Exception as e:
        print(f"处理PDF文件失败: {str(e)}")
        return [{
            'slide_number': 1,
            'title': '处理错误',
            'content': [f'无法读取PDF文件: {str(e)}'],
            'notes': '',
            'image': None
        }]
