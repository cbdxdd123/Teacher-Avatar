from flask import Flask, request, jsonify, render_template
from flask_socketio import SocketIO, emit
from core.processors.document_processor import DocumentProcessor
from core.agents.knowledge_graph_agent import KnowledgeGraphAgent
from core.agents.slide_explanation_agent import SlideExplanationAgent
from core.agents.course_optimizer_agent import CourseOptimizerAgent
import os
import json
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder='templates', static_folder='static', static_url_path='')
socketio = SocketIO(app, cors_allowed_origins="*")

# 初始化处理器和代理
doc_processor = DocumentProcessor()
knowledge_graph_agent = KnowledgeGraphAgent()
slide_explanation_agent = SlideExplanationAgent()
course_optimizer_agent = CourseOptimizerAgent()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        logger.error("没有上传文件")
        return jsonify({'success': False, 'error': '没有上传文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        logger.error("没有选择文件")
        return jsonify({'success': False, 'error': '没有选择文件'}), 400
    
    try:
        logger.info(f"开始处理文件: {file.filename}")
        send_message(f"开始处理文件: {file.filename}")
        
        # 保存文件
        file_path = os.path.join('uploads', file.filename)
        os.makedirs('uploads', exist_ok=True)
        file.save(file_path)
        logger.info(f"文件已保存到: {file_path}")
        send_message(f"文件已保存到系统，准备分析...")
        
        # 处理文件
        logger.info("开始处理PPT文件...")
        send_message("正在分析PPT内容，请稍等...")
        content = doc_processor.process_file(file_path)
        logger.info(f"PPT处理完成，共 {len(content)} 页")
        send_message(f"PPT分析完成，共 {len(content)} 页")
        
        # 生成课程上下文描述（替代知识图谱）
        logger.info("开始生成课程上下文描述...")
        send_message("正在分析课程结构，生成上下文描述...")
        course_context = knowledge_graph_agent.generate_knowledge_graph(content)
        logger.info("课程上下文描述生成完成")
        send_message("课程结构分析完成！")
        
        # 生成每张PPT的讲解内容
        logger.info("开始生成PPT讲解内容...")
        explanations = []
        for i, slide in enumerate(content):
            progress = int((i+1) / len(content) * 100)
            logger.info(f"正在处理第 {i+1}/{len(content)} 页PPT")
            send_message(f"正在生成第 {i+1}/{len(content)} 页PPT的讲解内容... ({progress}%)")
            
            previous_slide = content[i-1] if i > 0 else None
            next_slide = content[i+1] if i < len(content)-1 else None
            
            explanation = slide_explanation_agent.generate_explanation(
                slide, course_context, previous_slide, next_slide
            )
            explanations.append(explanation)
            logger.info(f"第 {i+1} 页PPT讲解内容生成完成")
        
        # 优化课程内容
        logger.info("开始优化课程内容...")
        send_message("正在优化课程内容，提升教学质量...")
        optimization = course_optimizer_agent.optimize_course(content, course_context, explanations)
        logger.info("课程内容优化完成")
        
        # 应用优化建议
        logger.info("开始应用优化建议...")
        send_message("正在应用优化建议...")
        optimized_explanations = course_optimizer_agent.apply_optimizations(
            content, course_context, explanations, optimization
        )
        logger.info("优化建议应用完成")
        send_message("课程内容优化完成！准备开始教学...")
        
        # 开始教学
        logger.info("开始教学...")
        send_message("\n=============== 课程开始 ===============")
        send_message(f"\n【课程概览】\n{course_context}\n")
        
        for i, explanation in enumerate(optimized_explanations):
            logger.info(f"正在讲解第 {i+1}/{len(optimized_explanations)} 页PPT")
            send_message(f"\n----- 第 {i+1} 页 PPT -----")
            
            # 修复切片错误，确保content[i]是字符串
            slide_content = content[i]
            if not isinstance(slide_content, str):
                slide_content = str(slide_content)
            # 限制显示的内容长度
            content_preview = slide_content[:100] if len(slide_content) > 100 else slide_content
            send_message(f"内容: {content_preview}...")
            
            slide_explanation_agent.present_explanation(explanation)
            # 在每页PPT讲解之后添加小间隔
            if i < len(optimized_explanations) - 1:
                send_message("\n...")
        
        send_message("\n=============== 课程结束 ===============")
        send_message("\n感谢您的参与！希望本次课程对您有所帮助。")
        
        logger.info("教学完成")
        return jsonify({'success': True, 'message': '文件处理成功'})
    except Exception as e:
        logger.error(f"处理过程中出错: {str(e)}", exc_info=True)
        send_message(f"处理过程中出错: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/stop', methods=['POST'])
def stop_teaching():
    try:
        logger.info("正在停止教学...")
        slide_explanation_agent.tts_manager.stop()
        logger.info("教学已停止")
        send_message("教学已停止")
        return jsonify({'success': True, 'message': '教学已停止'})
    except Exception as e:
        logger.error(f"停止教学时出错: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@socketio.on('connect')
def handle_connect():
    logger.info('客户端已连接')
    send_message('系统已准备就绪，请上传文件...')

@socketio.on('disconnect')
def handle_disconnect():
    logger.info('客户端已断开连接')

def send_message(content):
    socketio.emit('message', {'type': 'message', 'content': content})
    print(f"[消息] {content}")

def send_question(question):
    socketio.emit('question', {'type': 'question', 'content': question})
    print(f"[问题] {question}")

if __name__ == '__main__':
    logger.info("启动服务器...")
    socketio.run(app, debug=True) 