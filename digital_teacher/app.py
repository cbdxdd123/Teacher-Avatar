from flask import Flask, request, jsonify, render_template
from flask_socketio import SocketIO, emit
from core.processors.document_processor import DocumentProcessor
from core.agents.teaching_agent import TeachingAgent
import os
import json

app = Flask(__name__, template_folder='templates', static_folder='static', static_url_path='')
socketio = SocketIO(app, cors_allowed_origins="*")

# 初始化处理器和代理
doc_processor = DocumentProcessor()

# 修改TeachingAgent类以使用WebSocket
class WebSocketTeachingAgent(TeachingAgent):
    def _process_segment(self, prompt):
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
                        send_message(content)
                        self.tts_manager.add_text(content)
            
            self.tts_manager.flush()
        except Exception as e:
            print(f"处理文本段落时出错: {str(e)}")
            send_message(f"错误：{str(e)}")
    
    def _add_interaction(self, content):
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
            
            send_message("\n\n让我们来进行一些互动练习：")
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
                            send_question(current_question)
                            self.tts_manager.add_text(current_question)
                            current_question = ""
            
            if current_question:
                questions.append(current_question)
                send_question(current_question)
                self.tts_manager.add_text(current_question)
            
            self.tts_manager.flush()
            return questions
        except Exception as e:
            print(f"生成互动问题时出错: {str(e)}")
            send_message(f"错误：{str(e)}")
            raise

# 使用WebSocketTeachingAgent替代普通的TeachingAgent
teaching_agent = WebSocketTeachingAgent()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': '没有上传文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': '没有选择文件'}), 400
    
    try:
        # 保存文件
        file_path = os.path.join('uploads', file.filename)
        os.makedirs('uploads', exist_ok=True)
        file.save(file_path)
        
        # 处理文件
        content = doc_processor.process_file(file_path)
        
        # 开始教学
        teaching_agent.teach_section(content)
        
        return jsonify({'success': True, 'message': '文件处理成功'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/stop', methods=['POST'])
def stop_teaching():
    try:
        teaching_agent.tts_manager.stop()
        return jsonify({'success': True, 'message': '教学已停止'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@socketio.on('connect')
def handle_connect():
    print('Client connected')

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

def send_message(content):
    socketio.emit('message', {'type': 'message', 'content': content})

def send_question(question):
    socketio.emit('question', {'type': 'question', 'content': question})

if __name__ == '__main__':
    socketio.run(app, debug=True) 