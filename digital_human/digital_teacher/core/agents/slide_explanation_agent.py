from openai import OpenAI
import os
import logging
import re

logger = logging.getLogger(__name__)

class SlideExplanationAgent:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )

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

        if not isinstance(slide_content, str):
            slide_content = str(slide_content)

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
        {f'上下文信息：{knowledge_graph}' if knowledge_graph else ''}
        {f'前页内容：{previous_context}' if previous_context else ''}
        {f'后页内容：{next_context}' if next_context else ''}

        当前PPT内容：
        {slide_content}

        请生成一段流畅、连贯的讲解内容，不要使用列表格式，直接生成段落形式的讲解文本。
        讲解应该自然地融入课程节奏，不要重复前后页已经讲过的内容。
        """
        try:
            response = self._call_api(prompt)
            return {"content": response}
        except Exception as e:
            logger.error(f"生成讲解内容失败: {str(e)}")
            print(f"\n生成讲解内容失败: {str(e)}")
            return {"content": "这一页讲解了相关的知识点，这与前面的内容有密切联系。"}

    def present_explanation(self, explanation):
        """呈现讲解内容，返回文本"""
        try:
            if isinstance(explanation, dict) and "content" in explanation:
                content = explanation["content"]
                print("\n📝 讲解内容")
                print(content)
                return content
            else:
                full_text = ""
                if explanation:
                    for key in explanation:
                        if isinstance(explanation[key], str):
                            explanation[key] = explanation[key].replace("【优化】", "").replace("【重点】", "")
                        elif isinstance(explanation[key], list):
                            explanation[key] = [item.replace("【优化】", "").replace("【重点】", "") for item in explanation[key]]

                    if "introduction" in explanation:
                        print("\n📚 介绍")
                        intro_text = explanation["introduction"]
                        print(intro_text)
                        full_text += intro_text + "\n"

                    if "main_points" in explanation and explanation["main_points"]:
                        print("\n🔑 主要知识点")
                        for i, point in enumerate(explanation["main_points"]):
                            point_text = f"第{i+1}点：{point}"
                            print(point_text)
                            full_text += point_text + "\n"

                    if "examples" in explanation and explanation["examples"]:
                        print("\n💡 例子")
                        for example in explanation["examples"]:
                            example_text = f"例如：{example}"
                            print(example_text)
                            full_text += example_text + "\n"

                    if "connections" in explanation:
                        print("\n🔄 内容关联")
                        connection_text = explanation["connections"]
                        print(connection_text)
                        full_text += connection_text + "\n"

                    if "summary" in explanation:
                        print("\n📝 总结")
                        summary_text = explanation["summary"]
                        print(summary_text)
                        full_text += summary_text + "\n"

                    if "questions" in explanation and explanation["questions"]:
                        print("\n❓ 思考问题")
                        for question in explanation["questions"]:
                            question_text = f"问题：{question}"
                            print(question_text)
                            full_text += question_text + "\n"

                return full_text

        except Exception as e:
            logger.error(f"呈现讲解内容时出错: {str(e)}")
            error_message = "在呈现内容时遇到了问题，请稍后再试。"
            print(error_message)
            return error_message
