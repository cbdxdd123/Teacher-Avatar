from core.tts.manager import TTSManager
from openai import OpenAI
import os
import json

class TeachingAgent:
    def __init__(self):
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if not api_key:
            raise ValueError("未设置DASHSCOPE_API_KEY环境变量")
            
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
        self.tts_manager = TTSManager()
    
    def _check_api_status(self):
        """检查API状态"""
        try:
            response = self.client.chat.completions.create(
                model="qwen-omni-turbo",
                messages=[{"role": "user", "content": "测试连接"}],
                max_tokens=10,
                stream=True
            )
            # 由于是流式响应，我们需要遍历它
            for chunk in response:
                if chunk.choices:
                    content = chunk.choices[0].delta.content
                    if content:
                        print(content, end='', flush=True)
            return True
        except Exception as e:
            if "Arrearage" in str(e):
                raise ValueError("DashScope API账户余额不足，请充值后重试")
            elif "Access denied" in str(e):
                raise ValueError("DashScope API访问被拒绝，请检查API密钥是否正确")
            else:
                raise ValueError(f"DashScope API访问错误: {str(e)}")
    
    def teach_section(self, section_content):
        # 检查API状态
        self._check_api_status()
        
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
        for slide in slides:
            print(f"\n正在讲解第{slide['slide_number']}页：{slide['title']}")
            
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
            
            try:
                self._process_segment(prompt)
                self._add_interaction(slide)
            except Exception as e:
                print(f"处理幻灯片时出错: {str(e)}")
                continue
    
    def _teach_pdf_pages(self, pages):
        for page in pages:
            print(f"\n正在讲解第{page['page_number']}页")
            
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
            
            if page.get('page_image'):
                prompt += f"\n\n[页面图片已提供，请结合图片进行讲解]"
            
            self._process_teaching_response(prompt)
            self._add_interaction(page)
    
    def _teach_doc_paragraphs(self, paragraphs):
        for para in paragraphs:
            print(f"\n正在讲解第{para['paragraph_number']}段")
            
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
            self._add_interaction(para)
    
    def _teach_general_content(self, content):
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
        self._add_interaction(content)
    
    def _process_teaching_response(self, prompt):
        max_length = 25000
        
        if len(prompt) > max_length:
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
            
            for segment in segments:
                self._process_segment(segment)
        else:
            self._process_segment(prompt)
    
    def _process_segment(self, prompt):
        """处理文本段落"""
        try:
            response = self.client.chat.completions.create(
                model="qwen-omni-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2048,
                stream=True
            )
            
            for chunk in response:
                if chunk.choices:
                    content = chunk.choices[0].delta.content
                    if content:
                        print(content, end='', flush=True)
                        self.tts_manager.add_text(content)
            
            self.tts_manager.flush()
        except Exception as e:
            print(f"处理文本段落时出错: {str(e)}")
            raise
    
    def _add_interaction(self, content):
        """添加互动问题"""
        prompt = f"""
        基于以下内容，生成2-3个互动问题：
        {json.dumps(content, ensure_ascii=False)}
        
        要求：
        1. 问题要能引导学生深入思考
        2. 问题要贴近实际应用
        3. 问题要有一定的挑战性
        4. 问题要能检验学生对知识的理解程度
        """
        
        try:
            response = self.client.chat.completions.create(
                model="qwen-omni-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2048,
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
                            self.tts_manager.add_text(current_question)
                            current_question = ""
            
            if current_question:
                questions.append(current_question)
                self.tts_manager.add_text(current_question)
            
            self.tts_manager.flush()
            return questions
        except Exception as e:
            print(f"生成互动问题时出错: {str(e)}")
            raise
    
    def _evaluate_answer(self, question, answer, context):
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