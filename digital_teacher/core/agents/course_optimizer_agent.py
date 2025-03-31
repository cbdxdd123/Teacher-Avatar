from openai import OpenAI
import os
import json
import logging
import re

logger = logging.getLogger(__name__)

class CourseOptimizerAgent:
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
                        "content": [{"type": "text", "text": "You are a helpful assistant. Always ensure your JSON output is complete and correctly formatted."}]
                    },
                    {
                        "role": "user",
                        "content": [{"type": "text", "text": prompt}]
                    }
                ],
                stream=True,
                max_tokens=200  # 减少token数量，避免响应过长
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
        print("正在修复JSON格式...")
        
        # 1. 修复未终止的字符串
        open_quotes = json_str.count('"')
        if open_quotes % 2 != 0:
            logger.warning(f"检测到未闭合引号，共 {open_quotes} 个引号")
            print(f"发现未闭合引号: {open_quotes}个")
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
            print(f"添加了 {open_braces - close_braces} 个右大括号")
        
        # 3. 确保JSON数组被正确闭合
        open_brackets = json_str.count('[')
        close_brackets = json_str.count(']')
        if open_brackets > close_brackets:
            json_str = json_str + "]" * (open_brackets - close_brackets)
            logger.info(f"添加了 {open_brackets - close_brackets} 个右中括号")
            print(f"添加了 {open_brackets - close_brackets} 个右中括号")
        
        # 4. 修复缺失的逗号
        json_str = re.sub(r'"\s*{', '",{', json_str)
        json_str = re.sub(r'"\s*\[', '",[', json_str)
        
        # 5. 删除多余的逗号
        json_str = re.sub(r',\s*}', '}', json_str)
        json_str = re.sub(r',\s*]', ']', json_str)
        
        logger.info("JSON字符串修复完成")
        print("JSON修复完成")
        return json_str
        
    def _parse_json_safely(self, json_str):
        """安全解析JSON字符串"""
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.warning(f"JSON解析失败: {str(e)}")
            print(f"JSON解析失败: {str(e)}")
            # 尝试修复JSON
            fixed_json = self._fix_json_string(json_str)
            try:
                return json.loads(fixed_json)
            except json.JSONDecodeError as e:
                logger.error(f"修复后的JSON仍然无法解析: {str(e)}")
                logger.error(f"修复后的JSON: {fixed_json}")
                print("修复后的JSON仍然无法解析，将使用默认结构")
                # 返回默认结构
                return {
                    "course_structure": ["按原顺序进行"],
                    "content_adjustments": ["无需调整"],
                    "teaching_suggestions": ["按原内容讲解"],
                    "knowledge_gaps": ["无明显知识缺口"]
                }

    def optimize_course(self, slides, course_context, explanations):
        """优化课程内容"""
        logger.info("开始优化课程内容...")
        
        # 简化输入数据，只保留关键信息
        simplified_slides = []
        for slide in slides:
            if isinstance(slide, dict):
                content = slide.get('content', '')
                if isinstance(content, list):
                    content = ' '.join(content)
                title = slide.get('title', '')
                simplified_slides.append(f"标题: {title}\n内容: {content[:200]}")
            else:
                simplified_slides.append(str(slide)[:200])
        
        # 简化讲解内容
        simplified_explanations = []
        for explanation in explanations:
            if isinstance(explanation, dict) and "content" in explanation:
                simplified_explanations.append(explanation["content"][:200])
            else:
                simplified_explanations.append(str(explanation)[:200])
        
        prompt = f"""
        请直接优化以下课程内容，使其更加连贯流畅：
        
        课程上下文：
        {course_context[:500]}
        
        幻灯片内容概览（{len(slides)}页）：
        {', '.join(simplified_slides[:5])}...
        
        当前讲解内容（节选）:
        {simplified_explanations[:3]}...
        
        请直接给出优化建议，重点关注：
        1. 如何让内容更加连贯流畅，像一篇自然的文章
        2. 如何让讲解更加生动有趣
        3. 如何让知识点之间的过渡更加自然
        4. 如何让例子更加贴近实际
        5. 如何设计更有启发性的问题
        
        请直接给出文本内容，不要使用任何格式化的标题或结构。
        """
        
        print("\n正在优化课程内容...")
        
        try:
            logger.info("调用API优化课程...")
            response = self.client.chat.completions.create(
                model="qwen-omni-turbo",
                messages=[
                    {
                        "role": "system", 
                        "content": [{"type": "text", "text": "你是一位教育专家，擅长优化教学内容，使其更加生动有趣。"}]
                    },
                    {
                        "role": "user",
                        "content": [{"type": "text", "text": prompt}]
                    }
                ],
                stream=True,
                max_tokens=400
            )
            
            result = ""
            print("开始接收优化建议...")
            for chunk in response:
                if chunk.choices:
                    content = chunk.choices[0].delta.content
                    if content:
                        result += content
                        print(content, end="", flush=True)
            
            print("\n\n优化建议接收完成，长度:", len(result))
            return result
            
        except Exception as e:
            logger.error(f"优化课程内容失败: {str(e)}")
            print(f"优化失败: {str(e)}")
            # 返回默认优化建议
            return "建议让内容更加连贯流畅，使用更生动的语言，并确保知识点之间的过渡自然。"
    
    def apply_optimizations(self, slides, course_context, explanations, optimization_suggestions):
        """应用优化建议"""
        logger.info("开始应用优化建议...")
        print("\n正在对整个课程进行整体优化，确保内容与PPT完全匹配且连贯无重复...")
        
        # 整合所有页面的原始内容和PPT内容
        all_content = []
        all_slides_content = []
        for i, explanation in enumerate(explanations):
            if isinstance(explanation, dict) and "content" in explanation:
                all_content.append(explanation["content"])
            else:
                all_content.append(str(explanation))
            
            # 获取PPT内容
            if i < len(slides):
                if isinstance(slides[i], dict):
                    title = slides[i].get('title', '')
                    content = slides[i].get('content', '')
                    if isinstance(content, list):
                        content = ' '.join(content)
                    all_slides_content.append(f"标题: {title}\n内容: {content}")
                else:
                    all_slides_content.append(str(slides[i]))
            else:
                all_slides_content.append("未知PPT内容")
        
        # 构建一个整体优化提示，包含PPT内容确保匹配
        full_prompt = f"""
        请对整个课程内容进行全局优化，确保内容与PPT完全匹配、完全连贯且无重复：
        
        课程上下文：
        {course_context[:500]}
        
        整体优化建议：
        {optimization_suggestions}
        
        以下是当前各页PPT内容和讲解内容，请针对每页内容给出优化建议，特别需要解决的问题：
        1. 确保讲解内容必须严格匹配当前页PPT内容（这是最关键的要求）
        2. 删除各页之间的重复内容（例如相同的风筝历史不应在多个页面出现）
        3. 每页内容应与前后页自然衔接，但不应有重复的过渡语
        4. 不要在任何页面使用"同学们"、"今天我们"等开场白
        5. 内容简洁精炼，每页控制在100-150字左右
        
        PPT内容与讲解内容对比：
        """
        
        # 使用普通字符串连接而不是在f-string中使用chr(10)
        slide_comparisons = []
        for i in range(len(all_content)):
            slide_comparison = f"第{i+1}页PPT: {all_slides_content[i][:150]}...\n第{i+1}页讲解: {all_content[i][:150]}..."
            slide_comparisons.append(slide_comparison)
        
        full_prompt += "\n".join(slide_comparisons)
        
        full_prompt += """
        
        请输出一个优化方案，明确指出每页讲解内容与PPT内容的匹配问题，并给出具体修改建议。
        """
        
        print("正在分析全课程内容，检测内容匹配错误和连贯性问题...")
        
        try:
            # 调用大模型进行整体分析
            response = self.client.chat.completions.create(
                model="qwen-omni-turbo",
                messages=[
                    {
                        "role": "system", 
                        "content": [{"type": "text", "text": "你是一位课程设计专家，擅长修正内容错误，确保PPT内容与讲解内容完全匹配，避免任何主题不符情况。"}]
                    },
                    {
                        "role": "user",
                        "content": [{"type": "text", "text": full_prompt}]
                    }
                ],
                max_tokens=1000
            )
            
            global_analysis = response.choices[0].message.content
            print("\n全局内容分析结果：")
            print(global_analysis)
            
            # 重新优化各页内容
            optimized_explanations = []
            
            # 应用优化建议到每页PPT的讲解内容
            for i, explanation in enumerate(explanations):
                print(f"正在优化第 {i+1}/{len(explanations)} 页讲解内容...")
                
                # 获取上下文信息
                previous_content = ""
                if i > 0:
                    prev_explanation = explanations[i-1]
                    if isinstance(prev_explanation, dict) and "content" in prev_explanation:
                        previous_content = prev_explanation["content"][:150]
                    else:
                        previous_content = str(prev_explanation)[:150]
                    
                next_content = ""
                if i < len(explanations) - 1:
                    next_explanation = explanations[i+1]
                    if isinstance(next_explanation, dict) and "content" in next_explanation:
                        next_content = next_explanation["content"][:150]
                    else:
                        next_content = str(next_explanation)[:150]
                
                # 获取当前PPT内容（确保强制匹配这部分内容）
                ppt_content = ""
                primary_topic = "未知主题"
                if i < len(slides):
                    if isinstance(slides[i], dict):
                        title = slides[i].get('title', '')
                        content = slides[i].get('content', '')
                        if isinstance(content, list):
                            content = ' '.join(content)
                        ppt_content = f"标题: {title}\n内容: {content}"
                        
                        # 提取主要主题
                        if title:
                            primary_topic = title
                        elif content:
                            # 尝试从内容中提取主题
                            if len(content) > 10:
                                primary_topic = content[:30]
                            else:
                                primary_topic = content
                    else:
                        ppt_content = str(slides[i])
                        primary_topic = ppt_content[:30]
                
                # 构建提示词
                prompt = f"""
                请修正并优化第{i+1}页的PPT讲解内容，确保与PPT内容完全匹配：

                PPT内容（必须严格匹配这部分内容）:
                {ppt_content}
                
                主要主题:
                {primary_topic}
                
                原始讲解内容:
                {explanation.get('content', str(explanation))}
                
                上下文信息:
                上一页内容: {previous_content}
                下一页内容: {next_content}
                
                全局分析要求:
                {global_analysis[:300]}...
                
                要求：
                1. 内容必须百分之百聚焦于当前PPT内容，完全匹配PPT中的主题（这是最重要的要求）
                2. 如果原讲解内容与PPT不匹配，必须完全重写
                3. 不使用任何开场白和过渡语（如"同学们"、"接下来"、"让我们"等）
                4. 文字简洁精炼，不超过150字
                5. 与前后页自然衔接，但不使用明显的连接词
                6. 控制讲解的语气和风格一致
                
                请直接输出优化后的内容，不要使用任何格式标记或解释。
                """
                
                try:
                    # 调用大模型进行优化
                    print(f"正在为第 {i+1} 页生成与PPT匹配的讲解内容...")
                    response = self.client.chat.completions.create(
                        model="qwen-omni-turbo",
                        messages=[
                            {
                                "role": "system", 
                                "content": [{"type": "text", "text": "你是一位教育专家，负责确保讲解内容与PPT内容完全匹配，绝不允许内容错配。"}]
                            },
                            {
                                "role": "user",
                                "content": [{"type": "text", "text": prompt}]
                            }
                        ],
                        stream=False,
                        max_tokens=300
                    )
                    
                    optimized_text = response.choices[0].message.content
                    print(f"第 {i+1} 页内容优化完成，长度: {len(optimized_text)}")
                    
                    # 清理可能出现的格式标记
                    optimized_text = optimized_text.replace("###", "").replace("####", "").replace("###", "")
                    optimized_text = re.sub(r'^介绍:|^主要知识点:|^例子:|^关联:|^总结:|^问题:', '', optimized_text, flags=re.MULTILINE)
                    optimized_text = re.sub(r'^###|^####', '', optimized_text, flags=re.MULTILINE)
                    optimized_text = re.sub(r'^[0-9]+\.\s*', '', optimized_text, flags=re.MULTILINE)
                    optimized_text = re.sub(r'^[-*]\s*', '', optimized_text, flags=re.MULTILINE)
                    optimized_text = re.sub(r'\n{3,}', '\n\n', optimized_text)  # 删除多余的空行
                    
                    # 移除常见的开场白和结束语
                    optimized_text = re.sub(r'^同学们，|^今天我们|^接下来，|^首先，|^让我们一起|^通过今天的学习|^希望你们能', '', optimized_text, flags=re.IGNORECASE)
                    optimized_text = re.sub(r'今天的学习.*?$|希望你们能.*?$|接下来.*?将|让我们继续|我们来看看', '', optimized_text, flags=re.IGNORECASE)
                    optimized_text = optimized_text.strip()
                    
                    # 检查内容是否包含PPT主题关键词，如果不包含，可能是内容不匹配
                    if primary_topic and len(primary_topic) > 5 and primary_topic not in optimized_text:
                        print(f"警告：第 {i+1} 页内容可能与PPT主题不匹配，将重新生成")
                        retry_prompt = f"""
                        请重新编写第{i+1}页的讲解内容，确保必须包含主题"{primary_topic}"并与PPT内容完全一致。
                        
                        PPT完整内容:
                        {ppt_content}
                        
                        请写一段不超过150字的讲解内容，完全聚焦于PPT内容，不要加入任何额外话题，不要使用任何开场白。
                        """
                        
                        response = self.client.chat.completions.create(
                            model="qwen-omni-turbo",
                            messages=[
                                {
                                    "role": "system", 
                                    "content": [{"type": "text", "text": "你是一位教育专家，负责改正主题不匹配的讲解内容。"}]
                                },
                                {
                                    "role": "user",
                                    "content": [{"type": "text", "text": retry_prompt}]
                                }
                            ],
                            stream=False,
                            max_tokens=300
                        )
                        
                        optimized_text = response.choices[0].message.content
                        print(f"第 {i+1} 页内容重新生成完成，长度: {len(optimized_text)}")
                    
                    # 返回优化后的内容
                    optimized_explanations.append({"content": optimized_text})
                    
                except Exception as e:
                    logger.error(f"优化第 {i+1} 页内容失败: {str(e)}")
                    print(f"优化第 {i+1} 页内容失败: {str(e)}")
                    # 保留原始内容
                    optimized_explanations.append(explanation)
            
            print("所有内容优化完成！")
            
            # 最后一次统一检查连贯性
            optimized_explanations = self._check_final_coherence(optimized_explanations)
            
            return optimized_explanations
            
        except Exception as e:
            logger.error(f"全局内容分析失败: {str(e)}")
            print(f"全局分析失败: {str(e)}, 将使用单页优化")
            # 返回使用原始方法优化的结果
            return self._optimize_individual_pages(slides, course_context, explanations, optimization_suggestions)
    
    def _check_final_coherence(self, explanations):
        """最终检查连贯性，确保内容流畅且无重复"""
        print("\n执行最终连贯性检查...")
        
        # 没有时间进行复杂处理，仅检查相邻页面是否有重复内容
        for i in range(1, len(explanations)):
            curr_content = explanations[i].get('content', '')
            prev_content = explanations[i-1].get('content', '')
            
            # 检查前30个字符是否有超过50%的重复
            curr_start = curr_content[:30]
            if len(curr_start) > 5:
                common_count = 0
                for j in range(len(prev_content) - 5):
                    if prev_content[j:j+5] in curr_start:
                        common_count += 5
                
                if common_count / len(curr_start) > 0.5:
                    # 发现重复，去除开头
                    print(f"检测到第{i+1}页与第{i}页开头重复，将调整内容")
                    new_content = curr_content[curr_content.find("。")+1:] if "。" in curr_content else curr_content[30:]
                    if new_content:
                        explanations[i]['content'] = new_content
        
        return explanations
        
    def _optimize_individual_pages(self, slides, course_context, explanations, optimization_suggestions):
        """单独优化每一页内容，强调与PPT匹配（备用方法）"""
        print("\n正在单独优化每页内容并确保与PPT匹配...")
        
        optimized_explanations = []
        
        for i, explanation in enumerate(explanations):
            print(f"正在优化第 {i+1}/{len(explanations)} 页讲解内容...")
            
            # 获取上下文信息
            previous_content = ""
            if i > 0:
                prev_explanation = explanations[i-1]
                if isinstance(prev_explanation, dict) and "content" in prev_explanation:
                    previous_content = prev_explanation["content"][:150]
                else:
                    previous_content = str(prev_explanation)[:150]
                
            next_content = ""
            if i < len(explanations) - 1:
                next_explanation = explanations[i+1]
                if isinstance(next_explanation, dict) and "content" in next_explanation:
                    next_content = next_explanation["content"][:150]
                else:
                    next_content = str(next_explanation)[:150]
            
            # 获取当前PPT内容
            ppt_content = ""
            if i < len(slides):
                if isinstance(slides[i], dict):
                    title = slides[i].get('title', '')
                    content = slides[i].get('content', '')
                    if isinstance(content, list):
                        content = ' '.join(content)
                    ppt_content = f"标题: {title}\n内容: {content}"
                else:
                    ppt_content = str(slides[i])
            
            # 构建提示词
            prompt = f"""
            请优化第{i+1}页的PPT讲解内容，确保与PPT内容完全匹配：

            PPT内容（必须严格匹配这部分内容）:
            {ppt_content}
            
            原始讲解内容:
            {explanation.get('content', str(explanation))}
            
            页面编号: {i+1}/{len(explanations)}
            
            上下文信息:
            上一页内容: {previous_content}
            下一页内容: {next_content}
            
            整体优化建议:
            {optimization_suggestions}
            
            要求：
            1. 内容必须百分之百聚焦于当前PPT内容，完全匹配PPT中的主题（这是最重要的要求）
            2. 如果原讲解内容与PPT不匹配，必须完全重写
            3. 直接讲解内容，不使用任何开场白
            4. 确保与前后页不重复，每页应有独特内容
            5. 内容简洁精炼，限制在150字以内
            6. 适合口语朗读，语气自然流畅
            
            请直接给出优化后的内容，不要有任何格式标记或解释。
            """
            
            try:
                # 调用大模型进行优化
                print(f"正在为第 {i+1} 页生成与PPT匹配的讲解内容...")
                response = self.client.chat.completions.create(
                    model="qwen-omni-turbo",
                    messages=[
                        {
                            "role": "system", 
                            "content": [{"type": "text", "text": "你是一位教育专家，负责确保讲解内容与PPT内容完全匹配，绝不允许内容错配。"}]
                        },
                        {
                            "role": "user",
                            "content": [{"type": "text", "text": prompt}]
                        }
                    ],
                    stream=False,
                    max_tokens=300
                )
                
                optimized_text = response.choices[0].message.content
                print(f"第 {i+1} 页内容优化完成，长度: {len(optimized_text)}")
                
                # 清理可能出现的格式标记
                optimized_text = optimized_text.replace("###", "").replace("####", "").replace("###", "")
                optimized_text = re.sub(r'^介绍:|^主要知识点:|^例子:|^关联:|^总结:|^问题:', '', optimized_text, flags=re.MULTILINE)
                optimized_text = re.sub(r'^###|^####', '', optimized_text, flags=re.MULTILINE)
                optimized_text = re.sub(r'^[0-9]+\.\s*', '', optimized_text, flags=re.MULTILINE)
                optimized_text = re.sub(r'^[-*]\s*', '', optimized_text, flags=re.MULTILINE)
                optimized_text = re.sub(r'\n{3,}', '\n\n', optimized_text)  # 删除多余的空行
                
                # 移除常见的开场白和结束语
                optimized_text = re.sub(r'^同学们，|^今天我们|^接下来，|^首先，|^让我们一起|^通过今天的学习|^希望你们能', '', optimized_text, flags=re.IGNORECASE)
                optimized_text = re.sub(r'今天的学习.*?$|希望你们能.*?$|接下来.*?将|让我们继续|我们来看看', '', optimized_text, flags=re.IGNORECASE)
                optimized_text = optimized_text.strip()
                
                # 返回优化后的内容
                optimized_explanations.append({"content": optimized_text})
                
            except Exception as e:
                logger.error(f"优化第 {i+1} 页内容失败: {str(e)}")
                print(f"优化第 {i+1} 页内容失败: {str(e)}")
                # 保留原始内容
                optimized_explanations.append(explanation)
        
        print("单页优化完成！")
        return optimized_explanations 