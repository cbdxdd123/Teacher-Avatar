from dashscope.audio.tts_v2 import ResultCallback
import wave
import os

class TTSCallback(ResultCallback):
    def __init__(self):
        super().__init__()
        self.audio_data = []
        self.sample_rate = 22050
        self.channels = 1
        self.sample_width = 2

    def on_open(self):
        print("语音合成开始...")
        self.audio_data = []

    def on_complete(self):
        print("语音合成完成")

    def on_error(self, message: str):
        print(f"语音合成失败: {message}")

    def on_close(self):
        print("语音合成关闭")

    def on_event(self, message):
        pass

    def on_data(self, data: bytes) -> None:
        self.audio_data.append(data)

    def save_to_wav(self, output_path):
        if not self.audio_data:
            print("没有音频数据可保存")
            return None

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with wave.open(output_path, 'wb') as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(self.sample_width)
            wf.setframerate(self.sample_rate)

            for chunk in self.audio_data:
                wf.writeframes(chunk)

        return output_path
