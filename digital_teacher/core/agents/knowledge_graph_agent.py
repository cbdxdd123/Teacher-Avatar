from openai import OpenAI
import os
import json
import logging
import re

logger = logging.getLogger(__name__)

class KnowledgeGraphAgent:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
    
    def _call_api(self, prompt):
        """调用API并处理流式响应"""
        try:
            response = self.client.chat.completions.create(
                model="qwen-omni-turbo",
                messages=[
                    {
                        "role": "system", 
                        "content": [{"type": "text", "text": "You are a helpful assistant specializing in education and curriculum design."}]
                    },
                    {
                        "role": "user",
                        "content": [{"type": "text", "text": prompt}]
                    }
                ],
                stream=True,
                max_tokens=400  # 控制token数量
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
    
    def _fix_json_string(self, json_str):
        """修复不完整的JSON字符串"""
        logger.info("尝试修复JSON字符串...")
        
        # 1. 修复未终止的字符串
        open_quotes = json_str.count('"')
        if open_quotes % 2 != 0:
            logger.warning(f"检测到未闭合引号，共 {open_quotes} 个引号")
            # 找到最后一个双引号的位置
            last_quote_pos = json_str.rfind('"')
            # 在字符串中查找可能缺失右引号的位置
            pattern = r'"[^"]*$'
            matches = re.findall(pattern, json_str)
            if matches:
                for match in matches:
                    if match.endswith(',') or match.endswith('}') or match.endswith(']'):
                        continue
                    # 在可能缺失右引号的地方添加右引号
                    fixed_match = match + '"'
                    json_str = json_str.replace(match, fixed_match)
                    logger.info(f"修复了未闭合的引号: {match} -> {fixed_match}")
        
        # 2. 确保JSON对象被正确闭合
        open_braces = json_str.count('{')
        close_braces = json_str.count('}')
        if open_braces > close_braces:
            json_str = json_str + "}" * (open_braces - close_braces)
            logger.info(f"添加了 {open_braces - close_braces} 个右大括号")
        
        # 3. 确保JSON数组被正确闭合
        open_brackets = json_str.count('[')
        close_brackets = json_str.count(']')
        if open_brackets > close_brackets:
            json_str = json_str + "]" * (open_brackets - close_brackets)
            logger.info(f"添加了 {open_brackets - close_brackets} 个右中括号")
        
        # 4. 修复缺失的逗号
        json_str = re.sub(r'"\s*{', '",{', json_str)
        json_str = re.sub(r'"\s*\[', '",[', json_str)
        
        # 5. 删除多余的逗号
        json_str = re.sub(r',\s*}', '}', json_str)
        json_str = re.sub(r',\s*]', ']', json_str)
        
        logger.info("JSON字符串修复完成")
        return json_str
        
    def _parse_json_safely(self, json_str):
        """安全解析JSON字符串"""
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.warning(f"JSON解析失败: {str(e)}")
            # 尝试修复JSON
            fixed_json = self._fix_json_string(json_str)
            try:
                return json.loads(fixed_json)
            except json.JSONDecodeError as e:
                logger.error(f"修复后的JSON仍然无法解析: {str(e)}")
                logger.error(f"修复后的JSON: {fixed_json}")
                raise
    
    def _generate_course_context(self, content_batch, start_id):
        """生成一批课程内容上下文描述"""
        prompt = f"""
        请为以下PPT内容生成课程上下文描述:
        
        PPT内容:
        {json.dumps(content_batch, ensure_ascii=False)}
        
        要求:
        1. 提供对课程内容的总体描述
        2. 提炼主要知识点及其关系
        3. 说明这部分内容在整个课程中的位置和作用
        4. 突出重要概念和关键信息
        5. 描述各知识点之间的联系
        
        输出格式为自然流畅的文本段落，不要使用JSON或其他结构化格式。
        内容要简洁明了，不超过200字。
        """
        
        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                print(f"正在分析第 {start_id} 到 {start_id + len(content_batch) - 1} 页PPT的内容...")
                response = self._call_api(prompt)
                return response
            except Exception as e:
                logger.error(f"第 {retry_count + 1} 次生成课程上下文失败: {str(e)}")
                retry_count += 1
                if retry_count >= max_retries:
                    logger.error("达到最大重试次数，无法生成课程上下文")
                    # 返回简单的默认描述
                    return f"这部分内容（第{start_id}到{start_id + len(content_batch) - 1}页）包含了课程的重要知识点，需要重点理解和掌握。"

    def generate_knowledge_graph(self, content):
        """生成课程上下文描述（替代知识图谱）"""
        try:
            logger.info("开始生成课程上下文描述...")
            print("开始分析课程内容，生成上下文描述...")
            
            # 分批生成上下文描述
            batch_size = 5  # 每批处理5页PPT
            context_sections = []
            
            for i in range(0, len(content), batch_size):
                batch = content[i:i+batch_size]
                start_id = i + 1
                batch_context = self._generate_course_context(batch, start_id)
                context_sections.append(batch_context)
                print(f"已完成第 {start_id} 到 {min(start_id + len(batch) - 1, len(content))} 页PPT的分析")
            
            # 整合所有批次的描述
            prompt = f"""
            请基于以下各部分内容描述，生成一个整体的课程上下文总结:
            
            {json.dumps(context_sections, ensure_ascii=False)}
            
            要求:
            1. 整合上述各部分内容，形成连贯的课程描述
            2. 突出课程的整体结构和主要知识点
            3. 说明各知识点之间的联系和递进关系
            4. 强调课程的学习目标和重点难点
            
            输出格式为自然流畅的文本，不超过300字。
            """
            
            logger.info("正在整合课程上下文描述...")
            print("正在整合全部内容，生成课程整体上下文...")
            
            try:
                final_context = self._call_api(prompt)
                logger.info("课程上下文描述生成完成")
                print("\n课程上下文描述已生成完成：")
                print("-"*50)
                print(final_context)
                print("-"*50)
                return final_context
            except Exception as e:
                logger.error(f"整合课程上下文描述失败: {str(e)}")
                # 简单拼接所有批次的描述
                combined_context = "\n\n".join(context_sections)
                return combined_context
            
        except Exception as e:
            logger.error(f"生成课程上下文描述时出错: {str(e)}", exc_info=True)
            # 返回一个默认的上下文描述
            return "本课程涵盖了多个重要知识点，这些知识点之间存在紧密的联系。学习时应当注意知识点的递进关系，掌握关键概念，理解各部分内容的联系。" 