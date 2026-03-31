from docx import Document

def process_doc(doc_path):
    """处理Word文档"""
    doc = Document(doc_path)
    content = []
    
    for para_number, para in enumerate(doc.paragraphs, 1):
        if para.text.strip():
            content.append({
                'paragraph_number': para_number,
                'text': para.text,
                'style': para.style.name
            })
    
    return content 