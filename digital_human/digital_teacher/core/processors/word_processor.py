from docx import Document
import olefile
import win32com.client
import pythoncom
import os


def process_doc(doc_path):
    """处理Word文档（支持.doc和.docx）"""
    # 首先尝试使用COM接口获取真实页面
    try:
        return _process_with_com(doc_path)
    except Exception as e:
        print(f"COM接口处理失败，使用备用方法: {str(e)}")
        # COM失败时使用备用方法
        if doc_path.lower().endswith('.doc'):
            return _process_doc_binary(doc_path)
        else:
            return _process_docx_simple(doc_path)


def _process_with_com(doc_path):
    """使用Word COM接口获取真实页面内容"""
    pythoncom.CoInitialize()
    word = None
    doc = None
    
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        word.DisplayAlerts = False
        
        abs_path = os.path.abspath(doc_path)
        doc = word.Documents.Open(abs_path, ReadOnly=True)
        
        pages = []
        total_pages = doc.ComputeStatistics(2)  # 2 = wdStatisticPages
        
        # 获取文档中所有段落
        all_paragraphs = []
        for para in doc.Paragraphs:
            if para.Range.Text.strip():
                all_paragraphs.append({
                    'text': para.Range.Text.strip(),
                    'page': para.Range.Information(3)  # 3 = wdActiveEndPageNumber
                })
        
        # 按页面分组
        for page_num in range(1, total_pages + 1):
            page_paragraphs = [p['text'] for p in all_paragraphs if p['page'] == page_num]
            
            if page_paragraphs:
                pages.append({
                    'slide_number': page_num,
                    'title': f'第 {page_num} 页',
                    'content': page_paragraphs,
                    'notes': '',
                    'image': None
                })
        
        doc.Close(SaveChanges=False)
        word.Quit()
        
        try:
            pythoncom.CoUninitialize()
        except:
            pass
        
        return pages if pages else [{
            'slide_number': 1,
            'title': '文档为空',
            'content': [],
            'notes': '',
            'image': None
        }]
        
    except Exception as e:
        if doc:
            try:
                doc.Close(SaveChanges=False)
            except:
                pass
        if word:
            try:
                word.Quit()
            except:
                pass
        try:
            pythoncom.CoUninitialize()
        except:
            pass
        raise e


def _process_doc_binary(doc_path):
    """使用olefile读取二进制.doc文件中的文本"""
    try:
        ole = olefile.OleFileIO(doc_path)
        
        if ole.exists('WordDocument'):
            doc_stream = ole.openstream('WordDocument').read()
            text_parts = _extract_text_from_doc_stream(doc_stream)
            
            if text_parts:
                ole.close()
                # 无法知道真实页面，作为单页返回
                return [{
                    'slide_number': 1,
                    'title': '文档内容',
                    'content': text_parts,
                    'notes': '（无法获取实际页面布局）',
                    'image': None
                }]
        
        ole.close()
        
    except Exception as e:
        print(f"读取DOC文件失败: {str(e)}")
    
    return [{
        'slide_number': 1,
        'title': '读取错误',
        'content': [f'无法读取DOC文件: {str(e)}'],
        'notes': '',
        'image': None
    }]


def _extract_text_from_doc_stream(stream_data):
    """从DOC二进制流中提取文本"""
    texts = []
    
    unicode_texts = _extract_unicode_strings(stream_data)
    texts.extend(unicode_texts)
    
    if not texts:
        ansi_texts = _extract_ansi_strings(stream_data)
        texts.extend(ansi_texts)
    
    cleaned = []
    seen = set()
    for text in texts:
        text = text.strip()
        if text and len(text) > 2 and text not in seen:
            if any(c.isalnum() or '\u4e00' <= c <= '\u9fff' for c in text):
                seen.add(text)
                cleaned.append(text)
    
    return cleaned


def _extract_unicode_strings(data):
    """从二进制数据中提取Unicode字符串"""
    texts = []
    i = 0
    
    while i < len(data) - 2:
        if 32 <= data[i] <= 126 and data[i+1] == 0:
            j = i
            chars = []
            while j < len(data) - 1 and 32 <= data[j] <= 126 and data[j+1] == 0:
                chars.append(chr(data[j]))
                j += 2
            
            if len(chars) >= 3:
                text = ''.join(chars)
                if text.strip():
                    texts.append(text)
            
            i = j if j > i else i + 1
        else:
            i += 1
    
    return texts


def _extract_ansi_strings(data):
    """从二进制数据中提取ANSI字符串"""
    texts = []
    i = 0
    
    while i < len(data):
        if 32 <= data[i] <= 126:
            j = i
            chars = []
            while j < len(data) and 32 <= data[j] <= 126:
                chars.append(chr(data[j]))
                j += 1
            
            if len(chars) >= 4:
                text = ''.join(chars)
                if text.strip():
                    texts.append(text)
            
            i = j
        else:
            i += 1
    
    return texts


def _process_docx_simple(docx_path):
    """备用方法：使用python-docx读取DOCX"""
    try:
        doc = Document(docx_path)
        
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text.strip())
        
        if not paragraphs:
            return [{
                'slide_number': 1,
                'title': '文档为空',
                'content': [],
                'notes': '',
                'image': None
            }]
        
        # 无法知道真实页面，作为单页返回
        return [{
            'slide_number': 1,
            'title': '文档内容',
            'content': paragraphs,
            'notes': '（无法获取实际页面布局，请安装Microsoft Word以获得准确分页）',
            'image': None
        }]
            
    except Exception as e:
        print(f"处理DOCX文件失败: {str(e)}")
        return [{
            'slide_number': 1,
            'title': '处理错误',
            'content': [f'无法读取DOCX文件: {str(e)}'],
            'notes': '',
            'image': None
        }]
