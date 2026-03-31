import os
from core.processors.document_processor import DocumentProcessor
from core.agents.teaching_agent import TeachingAgent

def main():
    # 检查环境变量
    if not os.getenv("DASHSCOPE_API_KEY"):
        print("错误：未设置DASHSCOPE_API_KEY环境变量")
        return
    
    # 初始化处理器和代理
    doc_processor = DocumentProcessor()
    teaching_agent = TeachingAgent()
    
    try:
        # 获取文件路径
        file_path = input("请输入要处理的文件路径：").strip()
        if not os.path.exists(file_path):
            print(f"错误：文件 {file_path} 不存在")
            return
        
        # 处理文件
        print(f"正在处理文件：{file_path}")
        content = doc_processor.process_file(file_path)
        
        # 开始教学
        print("\n开始教学...")
        teaching_agent.teach_section(content)
        
    except Exception as e:
        print(f"发生错误：{str(e)}")
    finally:
        # 清理资源
        teaching_agent.tts_manager.stop()

if __name__ == "__main__":
    main() 