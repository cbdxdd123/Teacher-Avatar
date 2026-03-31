from openai import OpenAI
import os
import logging
from core.tts.manager import TTSManager
import re

logger = logging.getLogger(__name__)

class SlideExplanationAgent:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
        self.tts_manager = TTSManager(enable_playback=False)
    
    def _call_api(self, prompt):
        """调用API并处理流式响应"""
        try:
            logger.info("开始调用API...")
            response = self.client.chat.completions.create(
                model="qwen-omni-turbo",
                messages=[
                    {
                        "role": "system", 
                        "content": [{"type": "text", "text": "You are a helpful assistant specializing in creating engaging educational content."}]
                    },
                    {
                        "role": "user",
                        "content": [{"type": "text", "text": prompt}]
                    }
                ],
                stream=True,
                max_tokens=500
            )
            
            full_response = ""
            logger.info("开始接收API响应...")
            for chunk in response:
                if chunk.choices:
                    content = chunk.choices[0].delta.content
                    if content:
                        full_response += content
                        logger.debug(f"收到响应片段: {content}")
            
            logger.info(f"API响应接收完成，响应长度: {len(full_response)}")
            if not full_response:
                logger.error("API返回空响应")
                raise Exception("API返回空响应")
                
            return full_response.strip()
        except Exception as e:
            logger.error(f"API调用失败: {str(e)}")
            raise

    def generate_explanation(self, slide_content, knowledge_graph, previous_slide=None, next_slide=None):
        """生成PPT讲解内容"""
        
        # 确保slide_content是字符串
        if not isinstance(slide_content, str):
            slide_content = str(slide_content)
            
        # 构建上下文信息
        previous_context = ""
        if previous_slide:
            if not isinstance(previous_slide, str):
                previous_slide = str(previous_slide)
            previous_content = f"上一页内容: {previous_slide}"
            previous_context = previous_content[:200] + "..." if len(previous_content) > 200 else previous_content
            
        next_context = ""
        if next_slide:
            if not isinstance(next_slide, str):
                next_slide = str(next_slide)
            next_content = f"下一页内容: {next_slide}"
            next_context = next_content[:200] + "..." if len(next_content) > 200 else next_context
        
        prompt = f"""
        请为以下PPT内容生成讲解，作为完整课程的一部分，确保与前后内容无缝衔接：

        当前PPT内容:
        {slide_content}
        
        课程上下文信息:
        {knowledge_graph}
        
        {previous_context}
        {next_context}
        
        要求：
        1. 直接讲解内容，无需任何形式的开场白（如"同学们"、"今天我们"等）
        2. 无需提供任何总结或过渡（如"今天的学习"、"希望大家"等）
        3. 不要使用任何格式化的标题或结构
        4. 假设这只是整节课中的一个连续部分，避免任何暗示这是独立内容的表述
        5. 使用生动的语言讲解，但务必简洁（1-2段文字即可）
        6. 不要提到"上节课"、"下节课"或"这节课"，因为这是同一节课的连续内容
        7. 不要重复介绍已经介绍过的内容
        
        请直接给我一段自然的讲解文本，就像课堂上老师正在连贯讲解的一部分，是整节课流畅叙述中的一个片段。
        """
        
        print("\n正在生成讲解内容...")
        
        try:
            response = self._call_api(prompt)
            # 清理可能出现的格式标记
            response = response.replace("###", "").replace("####", "").replace("###", "")
            response = re.sub(r'^介绍:|^主要知识点:|^例子:|^关联:|^总结:|^问题:', '', response, flags=re.MULTILINE)
            response = re.sub(r'^###|^####', '', response, flags=re.MULTILINE)
            response = re.sub(r'^[0-9]+\.\s*', '', response, flags=re.MULTILINE)
            response = re.sub(r'^[-*]\s*', '', response, flags=re.MULTILINE)
            response = re.sub(r'\n{3,}', '\n\n', response)  # 删除多余的空行
            
            # 移除常见的开场白和结束语
            patterns_to_remove = [r'^同学们，', r'^今天我们', r'^接下来，', r'^首先，', r'^让我们一起', r'^通过今天的学习', r'^希望你们能']
            for pattern in patterns_to_remove:
                response = re.sub(pattern, '', response, flags=re.IGNORECASE)
            
            ending_patterns = [r'今天的学习.*?$', r'希望你们能.*?$', r'接下来.*?将', r'让我们继续', r'我们来看看']
            for pattern in ending_patterns:
                response = re.sub(pattern, '', response, flags=re.IGNORECASE)
            
            response = response.strip()
            
            print(f"\n生成的讲解内容:\n{response}\n")
            
            # 直接返回文本内容
            return {"content": response}
            
        except Exception as e:
            logger.error(f"生成讲解内容失败: {str(e)}")
            print(f"\n生成讲解内容失败: {str(e)}")
            # 返回默认讲解内容
            return {"content": "这一页讲解了相关的知识点，这与前面的内容有密切联系。"}
    
    def present_explanation(self, explanation, use_tts=True):
        """呈现讲解内容

        Args:
            explanation: 讲解内容字典或字符串
            use_tts: 是否使用TTS合成语音，默认为True。设为False时可批量收集文本
        """
        try:
            if isinstance(explanation, dict) and "content" in explanation:
                content = explanation["content"]
                print("\n📝 讲解内容")
                print(content)
                if use_tts:
                    self.tts_manager.add_text(content)
                    self.tts_manager.flush()
                return content
            else:
                if explanation:
                    for key in explanation:
                        if isinstance(explanation[key], str):
                            explanation[key] = explanation[key].replace("【优化】", "").replace("【重点】", "")
                        elif isinstance(explanation[key], list):
                            explanation[key] = [item.replace("【优化】", "").replace("【重点】", "") for item in explanation[key]]

                full_text = ""

                if "introduction" in explanation:
                    print("\n📚 介绍")
                    intro_text = explanation["introduction"]
                    print(intro_text)
                    full_text += intro_text + "\n"
                    if use_tts:
                        self.tts_manager.add_text(intro_text)

                if "main_points" in explanation and explanation["main_points"]:
                    print("\n🔑 主要知识点")
                    for i, point in enumerate(explanation["main_points"]):
                        point_text = f"第{i+1}点：{point}"
                        print(point_text)
                        full_text += point_text + "\n"
                        if use_tts:
                            self.tts_manager.add_text(point_text)

                if "examples" in explanation and explanation["examples"]:
                    print("\n💡 例子")
                    for example in explanation["examples"]:
                        example_text = f"例如：{example}"
                        print(example_text)
                        full_text += example_text + "\n"
                        if use_tts:
                            self.tts_manager.add_text(example_text)

                if "connections" in explanation:
                    print("\n🔄 内容关联")
                    connection_text = explanation["connections"]
                    print(connection_text)
                    full_text += connection_text + "\n"
                    if use_tts:
                        self.tts_manager.add_text(connection_text)

                if "summary" in explanation:
                    print("\n📝 总结")
                    summary_text = explanation["summary"]
                    print(summary_text)
                    full_text += summary_text + "\n"
                    if use_tts:
                        self.tts_manager.add_text(summary_text)

                if "questions" in explanation and explanation["questions"]:
                    print("\n❓ 思考问题")
                    for question in explanation["questions"]:
                        question_text = f"问题：{question}"
                        print(question_text)
                        full_text += question_text + "\n"
                        if use_tts:
                            self.tts_manager.add_text(question_text)

                if use_tts:
                    self.tts_manager.flush()

                return full_text

        except Exception as e:
            logger.error(f"呈现讲解内容时出错: {str(e)}")
            error_message = "在呈现内容时遇到了问题，请稍后再试。"
            print(error_message)
            if use_tts:
                try:
                    self.tts_manager.add_text(error_message)
                    self.tts_manager.flush()
                except Exception as inner_e:
                    logger.error(f"尝试发送错误信息时出错: {str(inner_e)}")
            return error_message 