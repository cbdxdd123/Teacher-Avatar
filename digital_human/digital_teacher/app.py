from flask import Flask, request, jsonify, render_template, redirect, session
from flask_socketio import SocketIO, emit
from core.processors.document_processor import DocumentProcessor
from core.agents.knowledge_graph_agent import KnowledgeGraphAgent
from core.agents.slide_explanation_agent import SlideExplanationAgent
from core.agents.course_optimizer_agent import CourseOptimizerAgent
from core.tts.manager import TTSManager
from core.integrations.face2face_client import submit_video_task, query_video_status
from werkzeug.utils import secure_filename
import os
import json
import shutil
import logging
import time
import threading
import uuid

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder='templates', static_folder='static', static_url_path='')
app.secret_key = 'your-secret-key-here-change-in-production'
socketio = SocketIO(app, cors_allowed_origins="*")

doc_processor = DocumentProcessor()
knowledge_graph_agent = KnowledgeGraphAgent()
slide_explanation_agent = SlideExplanationAgent()
course_optimizer_agent = CourseOptimizerAgent()
batch_tts_manager = TTSManager()

def send_message(message):
    print(message)
    logger.info(message)

@app.route('/')
def index():
    if not session.get('logged_in'):
        return redirect('/login')
    return render_template('index.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/pdf_viewer')
def pdf_viewer():
    """PDF预览页面"""
    return render_template('pdf_viewer.html')

@app.route('/api/login', methods=['POST'])
def api_login():
    try:
        data = request.get_json()
        username = data.get('username', '')
        password = data.get('password', '')
        
        if username == '123456' and password == '000000':
            session['logged_in'] = True
            session['username'] = username
            return jsonify({'success': True, 'message': '登录成功'})
        else:
            return jsonify({'success': False, 'error': '账号或密码错误'}), 401
    except Exception as e:
        logger.error(f"登录失败: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.pop('logged_in', None)
    session.pop('username', None)
    return jsonify({'success': True, 'message': '退出成功'})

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
        # 获取原始文件名
        original_filename = file.filename
        
        logger.info(f"开始处理文件: {original_filename}")
        send_message(f"开始处理文件: {original_filename}")

        # 使用原始文件名存储
        file_path = os.path.join(BASE_DIR, '..', 'uploads', original_filename)
        os.makedirs(os.path.join(BASE_DIR, '..', 'uploads'), exist_ok=True)
        file.save(file_path)
        logger.info(f"文件已保存到: {file_path}")
        send_message(f"文件已保存到系统，准备分析...")

        logger.info("开始处理文件...")
        send_message("正在分析文件内容，请稍等...")
        content = doc_processor.process_file(file_path)
        logger.info(f"文件处理完成，共 {len(content)} 页/段")
        send_message(f"文件分析完成，共 {len(content)} 页/段")

        logger.info("开始生成课程上下文描述...")
        send_message("正在分析课程结构，生成上下文描述...")
        course_context = knowledge_graph_agent.generate_knowledge_graph(content)
        logger.info("课程上下文描述生成完成")
        send_message("课程结构分析完成！")

        logger.info("开始生成内容讲解...")
        explanations = []
        for i, slide in enumerate(content):
            progress = int((i+1) / len(content) * 100)
            logger.info(f"正在处理第 {i+1}/{len(content)} 页/段内容")
            send_message(f"正在生成第 {i+1}/{len(content)} 页/段内容的讲解... ({progress}%)")

            previous_slide = content[i-1] if i > 0 else None
            next_slide = content[i+1] if i < len(content)-1 else None

            explanation = slide_explanation_agent.generate_explanation(
                slide, course_context, previous_slide, next_slide
            )
            explanations.append(explanation)
            logger.info(f"第 {i+1} 页/段内容讲解生成完成")

        logger.info("开始优化课程内容...")
        send_message("正在优化课程内容，提升教学质量...")
        optimization = course_optimizer_agent.optimize_course(content, course_context, explanations)
        logger.info("课程内容优化完成")

        logger.info("开始应用优化建议...")
        send_message("正在应用优化建议...")
        optimized_explanations = course_optimizer_agent.apply_optimizations(
            content, course_context, explanations, optimization
        )
        logger.info("优化建议应用完成")
        send_message("课程内容优化完成！准备开始教学...")

        logger.info("开始教学...")
        send_message("\n=============== 课程开始 ===============")
        send_message(f"\n【课程概览】\n{course_context}\n")

        full_text = ""
        for i, explanation in enumerate(optimized_explanations):
            logger.info(f"正在讲解第 {i+1}/{len(optimized_explanations)} 页/段内容")
            send_message(f"\n----- 第 {i+1} 页/段内容 -----")

            slide_data = content[i]
            # 处理新的字典格式
            if isinstance(slide_data, dict):
                title = slide_data.get('title', '')
                body_content = slide_data.get('content', [])
                if isinstance(body_content, list):
                    body_text = ' '.join(body_content)
                else:
                    body_text = str(body_content)
                slide_content = f"{title} {body_text}".strip()
            else:
                slide_content = str(slide_data)
            content_preview = slide_content[:100] if len(slide_content) > 100 else slide_content
            send_message(f"内容: {content_preview}...")

            explanation_text = slide_explanation_agent.present_explanation(explanation)
            full_text += explanation_text + "\n\n"

            if i < len(optimized_explanations) - 1:
                send_message("\n...")

        send_message("\n=============== 课程结束 ================")
        send_message("\n感谢您的参与！希望本次课程对您有所帮助。")

        logger.info("开始批处理合成完整音频...")
        send_message("\n正在合成完整教学音频，请稍等...")

        audio_output_dir = os.path.join(BASE_DIR, '..', 'outputs', 'audio')
        os.makedirs(audio_output_dir, exist_ok=True)
        audio_output_path = os.path.join(audio_output_dir, 'teaching_audio.wav')

        saved_path = batch_tts_manager.synthesize_batch(full_text, audio_output_path)
        if saved_path:
            logger.info(f"音频已保存到: {saved_path}")
            send_message(f"\n音频已保存到: {saved_path}")

            duix_audio_path = 'd:/Project/teacher-ai/duix_avatar_data/face2face/teaching_audio.wav'
            os.makedirs(os.path.dirname(duix_audio_path), exist_ok=True)
            shutil.copy(saved_path, duix_audio_path)
            logger.info(f"音频已复制到: {duix_audio_path}")
            send_message(f"\n音频已准备好，可以手动生成视频了")
        else:
            logger.warning("音频合成失败")
            send_message("\n音频合成失败")

        logger.info("教学完成")
        return jsonify({'success': True, 'message': '文件处理成功', 'audio_path': saved_path, 'filename': original_filename})
    except Exception as e:
        logger.error(f"处理过程中出错: {str(e)}", exc_info=True)
        send_message(f"处理过程中出错: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/save_audio', methods=['POST'])
def save_audio():
    try:
        logger.info("保存音频接口调用")

        audio_output_dir = os.path.join(BASE_DIR, '..', 'outputs', 'audio')
        os.makedirs(audio_output_dir, exist_ok=True)
        audio_output_path = os.path.join(audio_output_dir, 'teaching_audio.wav')

        saved_path = batch_tts_manager.save_audio(audio_output_path)
        if saved_path:
            logger.info(f"音频已保存到: {saved_path}")
            return jsonify({'success': True, 'message': '音频保存成功', 'audio_path': saved_path})
        else:
            logger.warning("没有音频数据可保存")
            return jsonify({'success': False, 'error': '没有音频数据'}), 400
    except Exception as e:
        logger.error(f"保存音频时出错: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/videos', methods=['GET'])
def get_videos():
    try:
        video_dir = 'd:/Project/teacher-ai/duix_avatar_data/face2face/temp'
        if not os.path.exists(video_dir):
            return jsonify({'success': True, 'videos': []})

        videos = []
        for f in os.listdir(video_dir):
            if f.endswith('.mp4'):
                filepath = os.path.join(video_dir, f)
                videos.append({
                    'name': f,
                    'size': os.path.getsize(filepath),
                    'modified': os.path.getmtime(filepath)
                })
        videos.sort(key=lambda x: x['modified'], reverse=True)
        return jsonify({'success': True, 'videos': videos})
    except Exception as e:
        logger.error(f"获取视频列表失败: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/video/<path:filename>', methods=['GET'])
def get_video(filename):
    try:
        video_dir = 'd:/Project/teacher-ai/duix_avatar_data/face2face/temp'
        video_path = os.path.join(video_dir, filename)
        if not os.path.exists(video_path):
            return jsonify({'success': False, 'error': '视频不存在'}), 404
        from flask import send_file
        return send_file(video_path, mimetype='video/mp4')
    except Exception as e:
        logger.error(f"获取视频失败: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/file/<path:filename>', methods=['GET'])
def get_file(filename):
    """通用文件预览API，支持多种文档格式"""
    try:
        file_dir = 'd:/Project/teacher-ai/digital_human/uploads'
        file_path = os.path.join(file_dir, filename)
        if not os.path.exists(file_path):
            return jsonify({'success': False, 'error': '文件不存在'}), 404
        
        from flask import send_file
        ext = filename.lower()
        
        # 定义各种文件类型的mimetype
        mimetypes = {
            '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            '.ppt': 'application/vnd.ms-powerpoint',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.doc': 'application/msword',
            '.pdf': 'application/pdf',
            '.txt': 'text/plain',
            '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            '.xls': 'application/vnd.ms-excel'
        }
        
        # 获取文件扩展名
        file_ext = os.path.splitext(ext)[1]
        mimetype = mimetypes.get(file_ext, 'application/octet-stream')
        
        return send_file(
            file_path, 
            mimetype=mimetype,
            as_attachment=False
        )
    except Exception as e:
        logger.error(f"获取文件失败: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

video_generation_state = {
    'is_generating': False,
    'progress': 0,
    'task_code': None
}

def poll_video_generation(task_code):
    """后台轮询视频生成状态"""
    global video_generation_state
    max_attempts = 300
    for i in range(max_attempts):
        if not video_generation_state['is_generating']:
            break
        try:
            result = query_video_status(task_code)
            if result['success']:
                data = result.get('result', {})
                status = data.get('status', '')
                if status == 'success':
                    video_generation_state['progress'] = 100
                    socketio.emit('video_progress', {'progress': 100, 'status': 'completed'})
                    socketio.emit('video_ready', {'message': '视频生成完成'})
                    break
                elif status == 'failed':
                    socketio.emit('video_progress', {'progress': 0, 'status': 'failed', 'error': '视频生成失败'})
                    break
            video_generation_state['progress'] = min(95, int((i / max_attempts) * 100))
            socketio.emit('video_progress', {'progress': video_generation_state['progress'], 'status': 'generating'})
        except Exception as e:
            logger.error(f"轮询视频状态失败: {str(e)}")
        time.sleep(2)
    video_generation_state['is_generating'] = False

@app.route('/api/generate-video', methods=['POST'])
def generate_video():
    global video_generation_state
    try:
        if video_generation_state['is_generating']:
            return jsonify({'success': False, 'error': '视频正在生成中'}), 400

        audio_path = 'd:/Project/teacher-ai/duix_avatar_data/face2face/teaching_audio.wav'
        if not os.path.exists(audio_path):
            return jsonify({'success': False, 'error': '音频文件不存在，请先上传PPT'}), 400

        video_generation_state['is_generating'] = True
        video_generation_state['progress'] = 0

        socketio.emit('video_progress', {'progress': 5, 'status': 'starting'})
        send_message("正在提交视频生成任务...")

        result = submit_video_task()
        if result['success']:
            task_code = result['task_code']
            video_generation_state['task_code'] = task_code
            socketio.emit('video_progress', {'progress': 10, 'status': 'submitted', 'task_code': task_code})
            send_message(f"视频生成任务已提交，任务码: {task_code}")
            threading.Thread(target=poll_video_generation, args=(task_code,), daemon=True).start()
            return jsonify({'success': True, 'task_code': task_code, 'message': '视频生成已开始'})
        else:
            video_generation_state['is_generating'] = False
            error_msg = result.get('error', '未知错误')
            socketio.emit('video_progress', {'progress': 0, 'status': 'failed', 'error': error_msg})
            send_message(f"视频生成任务提交失败: {error_msg}")
            return jsonify({'success': False, 'error': error_msg}), 500
    except Exception as e:
        video_generation_state['is_generating'] = False
        logger.error(f"生成视频失败: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/video-progress', methods=['GET'])
def get_video_progress():
    return jsonify({
        'is_generating': video_generation_state['is_generating'],
        'progress': video_generation_state['progress']
    })

@socketio.on('connect')
def handle_connect():
    logger.info("Websocket connected")
    send_message("连接成功！")

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=False)
