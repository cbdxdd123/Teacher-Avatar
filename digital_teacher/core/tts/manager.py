from queue import Queue
import threading
from .callback import TTSCallback
from dashscope.audio.tts_v2 import SpeechSynthesizer, AudioFormat
import time

class TTSManager:
    def __init__(self):
        self.text_queue = Queue()
        self.is_running = True
        self.current_callback = None
        self.buffer = ""
        self.last_synthesis_time = 0
        self.min_segment_length = 100
        self.max_segment_length = 300
        self.thread = threading.Thread(target=self._process_queue)
        self.thread.daemon = True
        self.thread.start()
    
    def add_text(self, text):
        self.buffer += text
        self._check_buffer()
    
    def _check_buffer(self):
        sentence_end_marks = ['。', '！', '？']
        clause_marks = ['；', '：']
        
        for mark in sentence_end_marks:
            index = self.buffer.rfind(mark)
            if index >= self.min_segment_length:
                text = self.buffer[:index + 1].strip()
                if text:
                    text = self._remove_leading_conjunctions(text)
                    self.text_queue.put(text)
                self.buffer = self.buffer[index + 1:]
                return
        
        if len(self.buffer) >= self.max_segment_length:
            last_mark_index = -1
            
            for mark in clause_marks:
                pos = self.buffer.rfind(mark, 0, self.max_segment_length)
                last_mark_index = max(last_mark_index, pos)
            
            if last_mark_index > self.min_segment_length:
                text = self.buffer[:last_mark_index + 1].strip()
                if text:
                    text = self._remove_leading_conjunctions(text)
                    self.text_queue.put(text)
                self.buffer = self.buffer[last_mark_index + 1:]
                return
            
            comma_index = self.buffer.rfind('，', 0, self.max_segment_length)
            if comma_index > self.min_segment_length:
                text = self.buffer[:comma_index + 1].strip()
                if text:
                    text = self._remove_leading_conjunctions(text)
                    self.text_queue.put(text)
                self.buffer = self.buffer[comma_index + 1:]
                return
            
            if len(self.buffer) > self.max_segment_length:
                text = self.buffer[:self.max_segment_length].strip()
                if text:
                    text = self._remove_leading_conjunctions(text)
                    self.text_queue.put(text)
                self.buffer = self.buffer[self.max_segment_length:]
    
    def _remove_leading_conjunctions(self, text):
        conjunctions = ['首先', '然后', '接着', '最后', '第一', '第二', '第三', '另外', '其次']
        text = text.strip()
        for conj in conjunctions:
            if text.startswith(conj):
                text = text[len(conj):].strip()
        return text
    
    def _process_queue(self):
        while self.is_running:
            try:
                if not self.text_queue.empty():
                    text = self.text_queue.get()
                    if text.strip():
                        current_time = time.time()
                        time_diff = current_time - self.last_synthesis_time
                        
                        base_wait_time = len(text) * 0.001
                        if text[-1] in ['。', '！', '？']:
                            wait_time = base_wait_time + 0.3
                        elif text[-1] in ['；', '：']:
                            wait_time = base_wait_time + 0.2
                        elif text[-1] == '，':
                            wait_time = base_wait_time + 0.1
                        else:
                            wait_time = base_wait_time
                        
                        wait_time = min(0.8, max(0.1, wait_time))
                        
                        if time_diff < wait_time:
                            time.sleep(wait_time - time_diff)
                        
                        self._synthesize_speech(text)
                        self.last_synthesis_time = time.time()
                else:
                    time.sleep(0.01)
            except Exception as e:
                print(f"语音处理错误: {str(e)}")
    
    def _synthesize_speech(self, text):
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
        self.is_running = False
        if self.current_callback:
            self.current_callback.on_close()

    def flush(self):
        if self.buffer.strip():
            self.text_queue.put(self.buffer)
            self.buffer = ""
    
    # ... 其他方法 ... 