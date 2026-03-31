from queue import Queue, Empty
import threading
from .callback import TTSCallback
from dashscope.audio.tts_v2 import SpeechSynthesizer, AudioFormat
import time
import wave
import os

class TTSManager:
    def __init__(self, enable_playback=False):
        self.text_queue = Queue()
        self.is_running = True
        self.current_callback = None
        self.buffer = ""
        self.last_synthesis_time = 0
        self.min_segment_length = 100
        self.max_segment_length = 300
        self.all_audio_data = []
        self.enable_playback = enable_playback
        self.queue_processed_count = 0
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
                    self.queue_processed_count += 1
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
            callback = TTSCallback(enable_playback=self.enable_playback)
            self.current_callback = callback
            synthesizer = SpeechSynthesizer(
                model="cosyvoice-clone-v1",
                voice="longxiaochun",
                format=AudioFormat.PCM_22050HZ_MONO_16BIT,
                callback=callback
            )
            synthesizer.streaming_call(text)
            synthesizer.streaming_complete()

            if callback.audio_data:
                self.all_audio_data.extend(callback.audio_data)
                print(f"已收集 {len(callback.audio_data)} 个音频块，累计 {len(self.all_audio_data)} 个音频块")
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

    def wait_for_completion(self, timeout=60):
        start_time = time.time()
        last_count = -1

        while time.time() - start_time < timeout:
            current_count = self.queue_processed_count
            queue_size = self.text_queue.qsize()

            if queue_size == 0 and current_count == last_count:
                time.sleep(0.5)
                print(f"等待完成，最终收集了 {len(self.all_audio_data)} 个音频块")
                return True

            last_count = current_count
            print(f"等待处理中... 队列剩余: {queue_size}, 已处理: {current_count}, 已收集音频块: {len(self.all_audio_data)}")
            time.sleep(0.5)

        print(f"等待超时，已收集 {len(self.all_audio_data)} 个音频块")
        return False

    def save_audio(self, output_path):
        if not self.all_audio_data:
            print("没有音频数据可保存")
            return None

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with wave.open(output_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(22050)

            for chunk in self.all_audio_data:
                wf.writeframes(chunk)

        print(f"音频已保存到: {output_path}, 共 {len(self.all_audio_data)} 个音频块")
        return output_path

    def get_audio_bytes(self):
        return b''.join(self.all_audio_data)

    def clear_audio_data(self):
        self.all_audio_data = []

    def synthesize_batch(self, text, output_path):
        """一次性合成完整文本并保存为WAV文件（批处理模式）"""
        print(f"开始批处理合成，文本长度: {len(text)} 字符")

        callback = TTSCallback(enable_playback=False)
        synthesizer = SpeechSynthesizer(
            model="cosyvoice-clone-v1",
            voice="longxiaochun",
            format=AudioFormat.PCM_22050HZ_MONO_16BIT,
            callback=callback
        )

        synthesizer.streaming_call(text)
        synthesizer.streaming_complete()

        if not callback.audio_data:
            print("没有音频数据")
            return None

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with wave.open(output_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(22050)

            for chunk in callback.audio_data:
                wf.writeframes(chunk)

        print(f"批处理音频已保存到: {output_path}, 共 {len(callback.audio_data)} 个音频块")
        return output_path
