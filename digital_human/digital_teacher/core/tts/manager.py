from .callback import TTSCallback
from dashscope.audio.tts_v2 import SpeechSynthesizer, AudioFormat
import wave
import os

class TTSManager:
    def __init__(self):
        self.model = "cosyvoice-clone-v1"
        self.voice = "longxiaochun"

    def synthesize_batch(self, text, output_path):
        """一次性合成完整文本并保存为WAV文件"""
        print(f"开始批处理合成，文本长度: {len(text)} 字符")

        callback = TTSCallback()
        synthesizer = SpeechSynthesizer(
            model=self.model,
            voice=self.voice,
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

    def stop(self):
        pass
