import os
from openai import OpenAI
import base64
import sounddevice as sd
import numpy as np
import soundfile as sf
from datetime import datetime
import json
from dashscope.audio.tts_v2 import SpeechSynthesizer, ResultCallback, AudioFormat
import dashscope
import pyaudio
import time
from queue import Queue
import threading
from pptx import Presentation
from docx import Document
import fitz  # PyMuPDF for PDF processing
import win32com.client
import tempfile
from PIL import Image
import io
import win32gui
import win32ui
import win32con
import win32api
from ctypes import windll
import cv2
import numpy as np

def convert_ppt_to_pptx(ppt_path):
    """将.ppt文件转换为.pptx格式"""
    try:
        # 创建临时文件路径
        temp_dir = tempfile.gettempdir()
        pptx_path = os.path.join(temp_dir, f"temp_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pptx")
        
        # 使用PowerPoint COM对象进行转换
        try:
            powerpoint = win32com.client.Dispatch("PowerPoint.Application")
            powerpoint.Visible = True
            
            # 打开PPT文件
            presentation = powerpoint.Presentations.Open(ppt_path)
            
            # 保存为PPTX
            presentation.SaveAs(pptx_path, 16)  # 16 代表pptx格式
            
            # 关闭文件
            presentation.Close()
            powerpoint.Quit()
            
            return pptx_path
        except Exception as e:
            print(f"PowerPoint COM对象访问失败: {str(e)}")
            print("尝试使用替代方案...")
            
            # 如果转换失败，直接复制文件
            import shutil
            shutil.copy2(ppt_path, pptx_path)
            return pptx_path
            
    except Exception as e:
        print(f"PPT转换错误: {str(e)}")
        raise

def capture_window(window_title):
    """捕获指定窗口的截图"""
    try:
        # 查找窗口
        hwnd = win32gui.FindWindow(None, window_title)
        if not hwnd:
            return None

        # 获取窗口大小
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        width = right - left
        height = bottom - top

        # 创建设备上下文
        hwndDC = win32gui.GetWindowDC(hwnd)
        mfcDC = win32ui.CreateDCFromHandle(hwndDC)
        saveDC = mfcDC.CreateCompatibleDC()

        # 创建位图对象
        saveBitMap = win32ui.CreateBitmap()
        saveBitMap.CreateCompatibleBitmap(mfcDC, width, height)
        saveDC.SelectObject(saveBitMap)

        # 复制窗口内容
        result = windll.user32.PrintWindow(hwnd, saveDC.GetSafeHdc(), 0)

        # 转换为PIL图像
        bmpinfo = saveBitMap.GetInfo()
        bmpstr = saveBitMap.GetBitmapBits(True)
        im = Image.frombuffer(
            'RGB',
            (bmpinfo['bmWidth'], bmpinfo['bmHeight']),
            bmpstr, 'raw', 'BGRX', 0, 1)

        # 清理资源
        win32gui.DeleteObject(saveBitMap.GetHandle())
        saveDC.DeleteDC()
        mfcDC.DeleteDC()
        win32gui.ReleaseDC(hwnd, hwndDC)

        return im
    except Exception as e:
        print(f"截图错误: {str(e)}")
        return None

def save_image_to_base64(image):
    """将PIL图像转换为base64字符串"""
    buffered = io.BytesIO()
    image.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()

class TTSCallback(ResultCallback):
    """语音合成回调类"""
    _player = None
    _stream = None

    def on_open(self):
        print("语音合成开始...")
        self._player = pyaudio.PyAudio()
        self._stream = self._player.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=22050,
            output=True
        )

    def on_complete(self):
        print("语音合成完成")

    def on_error(self, message: str):
        print(f"语音合成失败: {message}")

    def on_close(self):
        print("语音播放结束")
        if self._stream:
            self._stream.stop_stream()
            self._stream.close()
        if self._player:
            self._player.terminate()

    def on_event(self, message):
        pass

    def on_data(self, data: bytes) -> None:
        if self._stream:
            self._stream.write(data)

class TTSManager:
    """语音合成管理器"""
    def __init__(self):
        self.text_queue = Queue()
        self.is_running = True
        self.current_callback = None
        self.buffer = ""
        self.last_synthesis_time = 0
        self.min_segment_length = 100  # 增加最小分段长度，让句子更长
        self.max_segment_length = 300  # 增加最大分段长度，避免过于频繁的断句
        self.thread = threading.Thread(target=self._process_queue)
        self.thread.daemon = True
        self.thread.start()
    
    def add_text(self, text):
        """添加文本到缓冲区"""
        self.buffer += text
        self._check_buffer()
    
    def _check_buffer(self):
        """检查并处理缓冲区"""
        # 只在完整句子结束时分段
        sentence_end_marks = ['。', '！', '？']
        clause_marks = ['；', '：']
        
        # 1. 优先在句子结束标记处分段
        for mark in sentence_end_marks:
            index = self.buffer.rfind(mark)
            if index >= self.min_segment_length:
                text = self.buffer[:index + 1].strip()
                if text:
                    # 移除开头的连接词
                    text = self._remove_leading_conjunctions(text)
                    self.text_queue.put(text)
                self.buffer = self.buffer[index + 1:]
                return
        
        # 2. 如果缓冲区太长，尝试在分句标记处分段
        if len(self.buffer) >= self.max_segment_length:
            last_mark_index = -1
            
            # 先尝试在分句标记处分段
            for mark in clause_marks:
                pos = self.buffer.rfind(mark, 0, self.max_segment_length)
                last_mark_index = max(last_mark_index, pos)
            
            # 如果找到合适的分段点
            if last_mark_index > self.min_segment_length:
                text = self.buffer[:last_mark_index + 1].strip()
                if text:
                    text = self._remove_leading_conjunctions(text)
                    self.text_queue.put(text)
                self.buffer = self.buffer[last_mark_index + 1:]
                return
            
            # 如果没有找到合适的分段点，尝试在逗号处分段
            comma_index = self.buffer.rfind('，', 0, self.max_segment_length)
            if comma_index > self.min_segment_length:
                text = self.buffer[:comma_index + 1].strip()
                if text:
                    text = self._remove_leading_conjunctions(text)
                    self.text_queue.put(text)
                self.buffer = self.buffer[comma_index + 1:]
                return
            
            # 如果还是没有找到合适的分段点，强制分段
            if len(self.buffer) > self.max_segment_length:
                text = self.buffer[:self.max_segment_length].strip()
                if text:
                    text = self._remove_leading_conjunctions(text)
                    self.text_queue.put(text)
                self.buffer = self.buffer[self.max_segment_length:]
    
    def _remove_leading_conjunctions(self, text):
        """移除开头的连接词，使语音更自然"""
        conjunctions = ['首先', '然后', '接着', '最后', '第一', '第二', '第三', '另外', '其次']
        text = text.strip()
        for conj in conjunctions:
            if text.startswith(conj):
                text = text[len(conj):].strip()
        return text
    
    def _process_queue(self):
        """处理队列中的文本"""
        while self.is_running:
            try:
                if not self.text_queue.empty():
                    text = self.text_queue.get()
                    if text.strip():
                        # 根据文本长度动态调整等待时间
                        current_time = time.time()
                        time_diff = current_time - self.last_synthesis_time
                        
                        # 根据句子长度和标点符号调整等待时间
                        base_wait_time = len(text) * 0.001  # 基础等待时间
                        if text[-1] in ['。', '！', '？']:
                            wait_time = base_wait_time + 0.3  # 句末停顿更长
                        elif text[-1] in ['；', '：']:
                            wait_time = base_wait_time + 0.2  # 分句停顿适中
                        elif text[-1] == '，':
                            wait_time = base_wait_time + 0.1  # 逗号停顿较短
                        else:
                            wait_time = base_wait_time
                        
                        # 限制等待时间范围
                        wait_time = min(0.8, max(0.1, wait_time))
                        
                        if time_diff < wait_time:
                            time.sleep(wait_time - time_diff)
                        
                        self._synthesize_speech(text)
                        self.last_synthesis_time = time.time()
                else:
                    time.sleep(0.01)  # 减少空闲等待时间
            except Exception as e:
                print(f"语音处理错误: {str(e)}")
    
    def _synthesize_speech(self, text):
        """合成语音"""
        try:
            callback = TTSCallback()
            self.current_callback = callback
            synthesizer = SpeechSynthesizer(
                model="cosyvoice-clone-v1",
                voice="longxiaochun",
                format=AudioFormat.PCM_22050HZ_MONO_16BIT,
                callback=callback
            )
            synthesizer.streaming_call(text)
            synthesizer.streaming_complete()
        except Exception as e:
            print(f"语音合成错误: {str(e)}")
    
    def stop(self):
        """停止处理"""
        self.is_running = False
        if self.current_callback:
            self.current_callback.on_close()

    def flush(self):
        """处理剩余的缓冲区文本"""
        if self.buffer.strip():
            self.text_queue.put(self.buffer)
            self.buffer = ""

class DocumentProcessor:
    """文档处理智能体"""
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
    
    def process_ppt(self, ppt_path):
        """处理PPT文件"""
        # 如果是.ppt格式，先转换为.pptx
        if ppt_path.lower().endswith('.ppt'):
            pptx_path = convert_ppt_to_pptx(ppt_path)
            try:
                content = self._process_pptx(pptx_path)
                return content
            finally:
                # 清理临时文件
                try:
                    os.remove(pptx_path)
                except:
                    pass
        else:
            return self._process_pptx(ppt_path)
    
    def _process_pptx(self, pptx_path):
        """处理PPTX文件"""
        prs = Presentation(pptx_path)
        content = []
        
        # 尝试使用PowerPoint COM对象进行截图
        try:
            powerpoint = win32com.client.Dispatch("PowerPoint.Application")
            powerpoint.Visible = True
            presentation = powerpoint.Presentations.Open(pptx_path)
        except Exception as e:
            print(f"PowerPoint COM对象访问失败: {str(e)}")
            print("将使用纯文本模式处理PPT...")
            powerpoint = None
            presentation = None
        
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
                slide_content['title'] = slide.shapes.title.text
            
            # 提取正文内容
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    if shape.text.strip():
                        slide_content['content'].append(shape.text)
            
            # 提取备注
            if slide.has_notes_slide:
                notes_slide = slide.notes_slide
                if notes_slide.notes_text_frame:
                    slide_content['notes'] = notes_slide.notes_text_frame.text
            
            # 尝试截图
            if powerpoint and presentation:
                try:
                    presentation.Slides(slide_number).Select()
                    time.sleep(0.5)  # 等待幻灯片切换
                    image = capture_window("PowerPoint")
                    if image:
                        slide_content['image'] = save_image_to_base64(image)
                except Exception as e:
                    print(f"幻灯片 {slide_number} 截图失败: {str(e)}")
            
            content.append(slide_content)
        
        # 关闭PowerPoint
        if powerpoint and presentation:
            try:
                presentation.Close()
                powerpoint.Quit()
            except:
                pass
        
        return content
    
    def process_doc(self, doc_path):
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
    
    def process_pdf(self, pdf_path):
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
            
            # 提取图片信息
            image_list = page.get_images()
            for img_index, img in enumerate(image_list):
                page_content['images'].append({
                    'index': img_index + 1,
                    'xref': img[0],
                    'bbox': img[1],
                    'width': img[2],
                    'height': img[3]
                })
            
            # 将页面转换为图片
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2倍放大以提高清晰度
            img_data = pix.tobytes("png")
            page_content['page_image'] = base64.b64encode(img_data).decode()
            
            content.append(page_content)
        
        return content

class CoursePlanner:
    """课程规划智能体"""
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
    
    def plan_course(self, content):
        """规划课程内容"""
        # 将内容组织成结构化的课程计划
        course_plan = {
            'sections': [],
            'key_points': [],
            'exercises': []
        }
        
        # 使用AI分析内容并生成课程计划
        prompt = f"""
        请根据以下内容生成一个结构化的课程计划：
        {json.dumps(content, ensure_ascii=False)}
        
        请包含：
        1. 课程章节划分
        2. 重点内容
        3. 练习建议
        
        请以JSON格式返回，包含以下字段：
        {{
            "sections": [
                {{
                    "title": "章节标题",
                    "content": "章节内容"
                }}
            ],
            "key_points": ["重点1", "重点2"],
            "exercises": ["练习1", "练习2"]
        }}
        """
        
        response = self.client.chat.completions.create(
            model="qwen-omni-turbo",
            messages=[{"role": "user", "content": prompt}],
            stream=True
        )
        
        # 收集完整的响应
        full_response = ""
        for chunk in response:
            if chunk.choices:
                content = chunk.choices[0].delta.content
                if content:
                    full_response += content
        
        try:
            # 尝试解析JSON响应
            course_plan = json.loads(full_response)
        except json.JSONDecodeError as e:
            print(f"解析课程计划失败: {str(e)}")
            print("原始响应:", full_response)
            # 如果解析失败，使用默认结构
            course_plan = {
                'sections': [
                    {
                        'title': '课程内容',
                        'content': full_response
                    }
                ],
                'key_points': [],
                'exercises': []
            }
        
        return course_plan

class TeachingAgent:
    """授课智能体"""
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
        self.tts_manager = TTSManager()
    
    def teach_section(self, section_content):
        """讲解课程内容"""
        # 根据内容类型选择不同的讲解方式
        if isinstance(section_content, list):
            if 'slide_number' in section_content[0]:
                self._teach_ppt_slides(section_content)
            elif 'page_number' in section_content[0]:
                self._teach_pdf_pages(section_content)
            elif 'paragraph_number' in section_content[0]:
                self._teach_doc_paragraphs(section_content)
        else:
            self._teach_general_content(section_content)
    
    def _teach_ppt_slides(self, slides):
        """讲解PPT幻灯片"""
        for slide in slides:
            print(f"\n正在讲解第{slide['slide_number']}页：{slide['title']}")
            
            # 生成讲解内容
            prompt = f"""
            请详细讲解以下PPT内容：
            标题：{slide['title']}
            内容：{json.dumps(slide['content'], ensure_ascii=False)}
            备注：{slide['notes']}
            
            要求：
            1. 首先介绍本页内容的主题和重点
            2. 逐点讲解内容，确保每个要点都清晰易懂
            3. 结合备注信息补充重要说明
            4. 使用具体的例子和类比来帮助理解
            5. 适当使用教学技巧，如：
               - 提问引导思考
               - 总结归纳
               - 联系实际应用
               - 强调关键概念
            6. 在讲解过程中：
               - 使用通俗易懂的语言
               - 适当停顿，让学生有时间思考
               - 适时进行小结
               - 指出容易混淆的地方
            7. 最后对本页内容进行总结
            
            请直接进行讲解，不要使用"讲师"、"老师"等称呼，让讲解更加自然流畅。
            """
            
            # 如果有图片，添加到提示中
            if slide.get('image'):
                prompt += f"\n\n[图片内容已提供，请结合图片进行讲解]"
            
            self._process_teaching_response(prompt)
            
            # 添加互动环节
            self._add_interaction(slide)
    
    def _teach_pdf_pages(self, pages):
        """讲解PDF页面"""
        for page in pages:
            print(f"\n正在讲解第{page['page_number']}页")
            
            # 生成讲解内容
            prompt = f"""
            请详细讲解以下PDF页面内容：
            页码：{page['page_number']}
            内容：{page['text']}
            图片数量：{len(page['images'])}
            
            要求：
            1. 首先介绍本页内容的主题和重点
            2. 分段讲解文本内容，确保每个部分都清晰易懂
            3. 如果有图片，描述图片内容并解释其与文本的关系
            4. 使用具体的例子和类比来帮助理解
            5. 适当使用教学技巧，如：
               - 提问引导思考
               - 总结归纳
               - 联系实际应用
               - 强调关键概念
            6. 在讲解过程中：
               - 使用通俗易懂的语言
               - 适当停顿，让学生有时间思考
               - 适时进行小结
               - 指出容易混淆的地方
            7. 最后对本页内容进行总结
            
            请直接进行讲解，不要使用"讲师"、"老师"等称呼，让讲解更加自然流畅。
            """
            
            # 如果有页面图片，添加到提示中
            if page.get('page_image'):
                prompt += f"\n\n[页面图片已提供，请结合图片进行讲解]"
            
            self._process_teaching_response(prompt)
            
            # 添加互动环节
            self._add_interaction(page)
    
    def _teach_doc_paragraphs(self, paragraphs):
        """讲解Word文档段落"""
        for para in paragraphs:
            print(f"\n正在讲解第{para['paragraph_number']}段")
            
            # 生成讲解内容
            prompt = f"""
            请详细讲解以下文档段落：
            段落编号：{para['paragraph_number']}
            内容：{para['text']}
            样式：{para['style']}
            
            要求：
            1. 首先介绍本段内容的主题和重点
            2. 根据段落样式和内容进行针对性讲解
            3. 使用具体的例子和类比来帮助理解
            4. 适当使用教学技巧，如：
               - 提问引导思考
               - 总结归纳
               - 联系实际应用
               - 强调关键概念
            5. 在讲解过程中：
               - 使用通俗易懂的语言
               - 适当停顿，让学生有时间思考
               - 适时进行小结
               - 指出容易混淆的地方
            6. 最后对本段内容进行总结
            
            请直接进行讲解，不要使用"讲师"、"老师"等称呼，让讲解更加自然流畅。
            """
            
            self._process_teaching_response(prompt)
            
            # 添加互动环节
            self._add_interaction(para)
    
    def _teach_general_content(self, content):
        """讲解一般内容"""
        prompt = f"""
        请详细讲解以下内容：
        {json.dumps(content, ensure_ascii=False)}
        
        要求：
        1. 首先介绍内容的整体框架和重点
        2. 对每个知识点进行深入浅出的讲解
        3. 使用具体的例子和类比来帮助理解
        4. 适当使用教学技巧，如：
           - 提问引导思考
           - 总结归纳
           - 联系实际应用
           - 强调关键概念
        5. 在讲解过程中：
           - 使用通俗易懂的语言
           - 适当停顿，让学生有时间思考
           - 适时进行小结
           - 指出容易混淆的地方
        6. 最后进行内容总结
        
        请直接进行讲解，不要使用"讲师"、"老师"等称呼，让讲解更加自然流畅。
        """
        
        self._process_teaching_response(prompt)
        
        # 添加互动环节
        self._add_interaction(content)
    
    def _process_teaching_response(self, prompt):
        """处理教学响应"""
        # 将长文本分段处理
        max_length = 25000  # 设置安全的最大长度
        
        if len(prompt) > max_length:
            # 分段处理长文本
            segments = []
            current_segment = ""
            sentences = prompt.split('\n')
            
            for sentence in sentences:
                if len(current_segment) + len(sentence) + 1 <= max_length:
                    current_segment += sentence + '\n'
                else:
                    if current_segment:
                        segments.append(current_segment)
                    current_segment = sentence + '\n'
            
            if current_segment:
                segments.append(current_segment)
            
            # 处理每个分段
            for segment in segments:
                self._process_segment(segment)
        else:
            # 直接处理短文本
            self._process_segment(prompt)
    
    def _process_segment(self, prompt):
        """处理单个文本段落"""
        try:
            response = self.client.chat.completions.create(
                model="qwen-omni-turbo",
                messages=[{"role": "user", "content": prompt}],
                stream=True
            )
            
            # 处理流式响应并转换为语音
            for chunk in response:
                if chunk.choices:
                    content = chunk.choices[0].delta.content
                    if content:
                        print(content, end='', flush=True)
                        self.tts_manager.add_text(content)
            
            self.tts_manager.flush()
        except Exception as e:
            print(f"处理文本段落时出错: {str(e)}")
    
    def _add_interaction(self, content):
        """添加互动环节"""
        prompt = f"""
        基于以下内容，生成2-3个互动问题：
        {json.dumps(content, ensure_ascii=False)}
        
        要求：
        1. 问题要能引导学生深入思考
        2. 问题要贴近实际应用
        3. 问题要有一定的挑战性
        4. 问题要能检验学生对知识的理解程度
        """
        
        response = self.client.chat.completions.create(
            model="qwen-omni-turbo",
            messages=[{"role": "user", "content": prompt}],
            stream=True
        )
        
        print("\n\n让我们来进行一些互动练习：")
        questions = []
        current_question = ""
        
        for chunk in response:
            if chunk.choices:
                content = chunk.choices[0].delta.content
                if content:
                    print(content, end='', flush=True)
                    current_question += content
                    if content.endswith('？') or content.endswith('?'):
                        questions.append(current_question)
                        current_question = ""
        
        if current_question:
            questions.append(current_question)
        
        # 等待学生回答
        for i, question in enumerate(questions, 1):
            print(f"\n\n问题{i}：{question}")
            answer = input("请思考并回答（按回车继续）：")
            if answer:
                # 对学生的回答进行点评
                self._evaluate_answer(question, answer, content)
    
    def _evaluate_answer(self, question, answer, context):
        """评价学生的回答"""
        prompt = f"""
        基于以下内容：
        问题：{question}
        学生回答：{answer}
        课程内容：{json.dumps(context, ensure_ascii=False)}
        
        请对学生的回答进行评价，要求：
        1. 肯定回答中的正确部分
        2. 指出需要改进的地方
        3. 补充重要的知识点
        4. 给出改进建议
        5. 使用鼓励性的语言
        """
        
        response = self.client.chat.completions.create(
            model="qwen-omni-turbo",
            messages=[{"role": "user", "content": prompt}],
            stream=True
        )
        
        print("\n教师点评：")
        for chunk in response:
            if chunk.choices:
                content = chunk.choices[0].delta.content
                if content:
                    print(content, end='', flush=True)
                    self.tts_manager.add_text(content)
        
        self.tts_manager.flush()

class QAAgent:
    """问答智能体"""
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
        self.tts_manager = TTSManager()
    
    def answer_question(self, question, context):
        """回答学生问题"""
        prompt = f"""
        基于以下课程内容：
        {json.dumps(context, ensure_ascii=False)}
        
        请回答学生的问题：
        {question}
        
        要求：
        1. 给出详细准确的答案
        2. 使用通俗易懂的语言
        3. 必要时提供例子
        4. 引导学生思考
        """
        
        response = self.client.chat.completions.create(
            model="qwen-omni-turbo",
            messages=[{"role": "user", "content": prompt}],
            stream=True
        )
        
        # 处理流式响应并转换为语音
        for chunk in response:
            if chunk.choices:
                content = chunk.choices[0].delta.content
                if content:
                    print(content, end='', flush=True)
                    self.tts_manager.add_text(content)
        
        self.tts_manager.flush()

class DigitalTeacher:
    """数字教师主类"""
    def __init__(self):
        self.doc_processor = DocumentProcessor()
        self.course_planner = CoursePlanner()
        self.teaching_agent = TeachingAgent()
        self.qa_agent = QAAgent()
    
    def start_teaching(self, file_path):
        """开始授课"""
        # 1. 处理文档
        file_ext = os.path.splitext(file_path)[1].lower()
        try:
            if file_ext in ['.pptx', '.ppt']:  # 支持更多PPT格式
                content = self.doc_processor.process_ppt(file_path)
            elif file_ext in ['.docx', '.doc']:  # 支持更多Word格式
                content = self.doc_processor.process_doc(file_path)
            elif file_ext == '.pdf':
                content = self.doc_processor.process_pdf(file_path)
            else:
                raise ValueError(f"不支持的文件格式: {file_ext}。支持的格式包括：.pptx, .ppt, .docx, .doc, .pdf")
        except Exception as e:
            print(f"文档处理错误: {str(e)}")
            print("请确保：")
            print("1. 文件格式正确且未损坏")
            print("2. 文件未被其他程序占用")
            print("3. 对于PPT文件，请确保已安装Microsoft PowerPoint")
            raise
        
        # 2. 规划课程
        course_plan = self.course_planner.plan_course(content)
        
        # 3. 开始授课
        print("\n开始授课...")
        for section in course_plan['sections']:
            print(f"\n正在讲解：{section['title']}")
            self.teaching_agent.teach_section(section)
            
            # 等待学生提问
            while True:
                question = input("\n学生是否有问题？(输入问题或按回车继续): ")
                if not question:
                    break
                self.qa_agent.answer_question(question, section)
        
        print("\n课程结束！")

def main():
    teacher = DigitalTeacher()
    
    while True:
        print("\n数字教师系统")
        print("1. 开始新课程")
        print("2. 退出")
        
        choice = input("请选择 (1-2): ")
        
        if choice == "1":
            file_path = input("\n请输入课件文件路径: ")
            if os.path.exists(file_path):
                try:
                    teacher.start_teaching(file_path)
                except Exception as e:
                    print(f"授课过程中出现错误: {str(e)}")
            else:
                print("文件不存在！")
        elif choice == "2":
            print("\n感谢使用！再见！")
            break
        else:
            print("\n无效的选择，请重试")

if __name__ == "__main__":
    main() 