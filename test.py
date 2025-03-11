import os
from openai import OpenAI
import base64
import sounddevice as sd
import numpy as np
import soundfile as sf
import wave
from datetime import datetime
import requests
import json
from dashscope.audio.tts_v2 import SpeechSynthesizer, ResultCallback, AudioFormat
import dashscope
import pygame  # 用于播放音频
import pyaudio
import time
from queue import Queue
import threading

client = OpenAI(
    # 若没有配置环境变量，请用百炼API Key将下行替换为：api_key="sk-xxx",
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)


def encode_audio(audio_path):
    with open(audio_path, "rb") as audio_file:
        return base64.b64encode(audio_file.read()).decode("utf-8")


def record_audio(duration=5, sample_rate=44100):
    """录制音频"""
    print("开始录音...")
    audio_data = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1)
    sd.wait()
    print("录音结束")
    return audio_data, sample_rate

def save_audio(audio_data, sample_rate, filename):
    """保存音频为MP3文件"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}.wav"
    sf.write(filename, audio_data, sample_rate)
    return filename

def get_latest_conversation_file():
    """获取最新的对话历史文件"""
    files = [f for f in os.listdir() if f.startswith('conversation_') and f.endswith('.json')]
    if not files:
        return None
    return max(files)  # 返回最新的文件名

def auto_save_conversation(conversation_history):
    """自动保存对话历史"""
    filename = f"conversation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(conversation_history, f, ensure_ascii=False, indent=2)
    return filename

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
    def __init__(self):
        self.text_queue = Queue()
        self.is_running = True
        self.current_callback = None
        self.buffer = ""  # 添加文本缓冲区
        self.last_synthesis_time = 0  # 记录上次合成时间
        # 启动处理线程
        self.thread = threading.Thread(target=self._process_queue)
        self.thread.daemon = True
        self.thread.start()
    
    def add_text(self, text):
        """添加文本到缓冲区"""
        self.buffer += text
        self._check_buffer()
    
    def _check_buffer(self):
        """检查并处理缓冲区"""
        # 定义结束标记
        end_marks = ['。', '！', '？', '：', '.', '!', '?', ':', '\n']
        
        # 如果缓冲区有完整句子，进行处理
        for i, char in enumerate(self.buffer):
            if char in end_marks:
                # 获取到当前标点符号的文本
                text = self.buffer[:i+1]
                if text.strip():
                    self.text_queue.put(text)
                self.buffer = self.buffer[i+1:]
                return
        
        # 如果缓冲区积累了足够长的文本，也进行处理
        if len(self.buffer) >= 100:  # 调整阈值
            # 尝试在最后一个逗号处分段
            last_comma = max(self.buffer.rfind('，'), self.buffer.rfind(','))
            if last_comma > 0:
                text = self.buffer[:last_comma+1]
                self.text_queue.put(text)
                self.buffer = self.buffer[last_comma+1:]
    
    def _process_queue(self):
        """处理队列中的文本"""
        while self.is_running:
            try:
                if not self.text_queue.empty():
                    text = self.text_queue.get()
                    if text.strip():
                        # 控制合成间隔
                        current_time = time.time()
                        if current_time - self.last_synthesis_time < 0.08:
                            time.sleep(0.08)
                        self._synthesize_speech(text)
                        self.last_synthesis_time = time.time()
                else:
                    time.sleep(0.05)  # 减少空闲等待时间
            except Exception as e:
                print(f"语音处理错误: {str(e)}")
    
    def _synthesize_speech(self, text):
        """合成语音"""
        try:
            callback = TTSCallback()
            self.current_callback = callback
            synthesizer = SpeechSynthesizer(
                model="cosyvoice-v1",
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

def stream_text_to_speech(text):
    """流式文本转语音"""
    try:
        callback = TTSCallback()
        synthesizer = SpeechSynthesizer(
            model="cosyvoice-v1",
            voice="longxiaochun",
            format=AudioFormat.PCM_22050HZ_MONO_16BIT,
            callback=callback
        )

        # 将文本分段处理
        segments = split_text_into_segments(text)
        for segment in segments:
            synthesizer.streaming_call(segment)
            time.sleep(0.1)  # 添加小延迟确保流畅播放
        
        synthesizer.streaming_complete()
        
        print(f'[语音合成] 请求ID: {synthesizer.get_last_request_id()}, '
              f'首包延迟: {synthesizer.get_first_package_delay()}ms')
        
    except Exception as e:
        print(f"语音合成错误: {str(e)}")

def split_text_into_segments(text, max_length=50):
    """将长文本分割成适合流式处理的片段"""
    segments = []
    
    # 按标点符号分割
    punctuation = ['。', '！', '？', '；', '，', '.', '!', '?', ';', ',']
    current_segment = ""
    
    for char in text:
        current_segment += char
        
        # 当遇到标点符号或达到最大长度时分段
        if (char in punctuation or len(current_segment) >= max_length) and current_segment.strip():
            segments.append(current_segment)
            current_segment = ""
            
    # 添加最后一个片段
    if current_segment.strip():
        segments.append(current_segment)
        
    return segments

def play_audio(file_path):
    """播放音频文件"""
    try:
        pygame.mixer.init()
        pygame.mixer.music.load(file_path)
        pygame.mixer.music.play()
        
        # 等待音频播放完成
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)
            
        pygame.mixer.music.stop()
        pygame.mixer.quit()
    except Exception as e:
        print(f"音频播放错误: {str(e)}")

def stream_text_to_speech_realtime(text_chunk):
    """实时流式文本转语音"""
    try:
        callback = TTSCallback()
        synthesizer = SpeechSynthesizer(
            model="cosyvoice-v1",
            voice="longxiaochun",
            format=AudioFormat.PCM_22050HZ_MONO_16BIT,
            callback=callback
        )
        
        # 直接处理文本块
        synthesizer.streaming_call(text_chunk)
        synthesizer.streaming_complete()
        
    except Exception as e:
        print(f"语音合成错误: {str(e)}")

def chat_with_voice():
    # 尝试加载最近的对话历史
    latest_file = get_latest_conversation_file()
    if latest_file:
        try:
            with open(latest_file, 'r', encoding='utf-8') as f:
                conversation_history = json.load(f)
            print(f"\n已加载最近的对话历史: {latest_file}")
        except Exception as e:
            print(f"\n加载对话历史失败: {str(e)}")
            conversation_history = [
                {
                    "role": "system",
                    "content": [
                        {
                            "type": "text", 
                            "text": """你是一位专业的教师，擅长：
                            1. 理解学生的问题并给出详细的解答
                            2. 用通俗易懂的方式讲解复杂的概念
                            3. 引导学生思考和学习
                            4. 纠正学生的错误理解
                            5. 给出适当的练习和建议
                            请以教师的身份与学生进行对话，给予专业、耐心的指导。"""
                        }
                    ],
                }
            ]
    else:
        # 如果没有历史文件，使用默认的初始化
        conversation_history = [
            {
                "role": "system",
                "content": [
                    {
                        "type": "text", 
                        "text": """你是一位专业的教师，擅长：
                        1. 理解学生的问题并给出详细的解答
                        2. 用通俗易懂的方式讲解复杂的概念
                        3. 引导学生思考和学习
                        4. 纠正学生的错误理解
                        5. 给出适当的练习和建议
                        请以教师的身份与学生进行对话，给予专业、耐心的指导。"""
                    }
                ],
            }
        ]
    
    try:
        tts_manager = TTSManager()
        
        while True:
            print("\n选择输入方式：")
            print("1. 语音输入")
            print("2. 文字输入")
            print("3. 查看对话历史")
            print("4. 手动保存对话历史")
            print("5. 加载其他对话历史")
            print("6. 退出")
            
            choice = input("请选择 (1-6): ")
            
            if choice == "1":
                # 语音输入
                print("\n请说出你的问题...")
                audio_data, sample_rate = record_audio()
                audio_file = save_audio(audio_data, sample_rate, "temp_audio.wav")
                base64_audio = encode_audio(audio_file)
                
                user_message = {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_audio",
                            "input_audio": {
                                "data": f"data:;base64,{base64_audio}",
                                "format": "wav",
                            },
                        },
                        {"type": "text", "text": "作为一位老师，请理解并回答我的问题，给出专业的讲解和建议。"},
                    ],
                }
                os.remove(audio_file)  # 清理临时文件
                
            elif choice == "2":
                # 文字输入
                text_input = input("\n请输入你的问题: ")
                user_message = {
                    "role": "user",
                    "content": [{"type": "text", "text": text_input}],
                }
                
            elif choice == "3":
                # 显示对话历史
                print("\n对话历史:")
                for msg in conversation_history[1:]:  # 跳过系统消息
                    role = "学生" if msg["role"] == "user" else "老师"
                    content = msg["content"][0]["text"] if isinstance(msg["content"], list) else msg["content"]
                    print(f"\n{role}: {content}")
                continue
                
            elif choice == "4":
                # 保存对话历史
                filename = f"conversation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(conversation_history, f, ensure_ascii=False, indent=2)
                print(f"\n对话历史已保存到: {filename}")
                continue
                
            elif choice == "5":
                # 加载对话历史
                filename = input("\n请输入要加载的文件名: ")
                if os.path.exists(filename):
                    with open(filename, 'r', encoding='utf-8') as f:
                        conversation_history = json.load(f)
                    print("对话历史已加载")
                else:
                    print("文件不存在")
                continue
                
            elif choice == "6":
                print("\n感谢使用！再见！")
                break
                
            else:
                print("\n无效的选择，请重试")
                continue

            # 在每次对话后自动保存
            if choice in ["1", "2"]:
                # 添加用户消息到对话历史
                conversation_history.append(user_message)
                
                # 发送到API并获取回复
                completion = client.chat.completions.create(
                    model="qwen-omni-turbo",
                    messages=conversation_history,
                    modalities=["text"],
                    stream=True,
                    stream_options={"include_usage": True},
                )

                # 收集并显示回复，同时进行语音合成
                assistant_response = ""
                print("\n老师回答：")
                
                for chunk in completion:
                    if chunk.choices:
                        content = chunk.choices[0].delta.content
                        if content:
                            assistant_response += content
                            print(content, end='', flush=True)
                            # 直接添加到TTS管理器的缓冲区
                            tts_manager.add_text(content)
                    else:
                        print("\n使用情况：", chunk.usage)
                
                # 处理剩余的文本
                tts_manager.flush()
                
                # 将助手的回复添加到对话历史
                conversation_history.append({
                    "role": "assistant",
                    "content": [{"type": "text", "text": assistant_response}],
                })
                
                # 自动保存对话历史
                saved_file = auto_save_conversation(conversation_history)
                print(f"\n对话已自动保存到: {saved_file}")
                
                # 等待语音队列处理完成
                while not tts_manager.text_queue.empty() or tts_manager.buffer:
                    time.sleep(0.1)
            
    except KeyboardInterrupt:
        # 停止语音合成
        tts_manager.stop()
        # 确保在程序终止时保存
        saved_file = auto_save_conversation(conversation_history)
        print(f"\n\n对话已自动保存到: {saved_file}")
        print("程序已终止")
    except Exception as e:
        # 发生错误时也尝试保存
        try:
            saved_file = auto_save_conversation(conversation_history)
            print(f"\n对话已自动保存到: {saved_file}")
        except:
            pass
        print(f"\n发生错误: {str(e)}")

if __name__ == "__main__":
    chat_with_voice()