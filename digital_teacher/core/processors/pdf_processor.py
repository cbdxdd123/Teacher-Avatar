import fitz  # PyMuPDF
import base64

def process_pdf(pdf_path):
    """处理PDF文件"""
    doc = fitz.open(pdf_path)
    content = []
    
    for page_number, page in enumerate(doc, 1):
        page_content = {
            'page_number': page_number,
            'text': page.get_text(),
            'images': [],
            'page_image': None
        }
        
        image_list = page.get_images()
        for img_index, img in enumerate(image_list):
            page_content['images'].append({
                'index': img_index + 1,
                'xref': img[0],
                'bbox': img[1],
                'width': img[2],
                'height': img[3]
            })
        
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
        img_data = pix.tobytes("png")
        page_content['page_image'] = base64.b64encode(img_data).decode()
        
        content.append(page_content)
    
    return content 