from dashscope.audio.tts_v2 import ResultCallback
import pyaudio
import wave
import os
import io

class TTSCallback(ResultCallback):
    _player = None
    _stream = None

    def __init__(self, enable_playback=False):
        super().__init__()
        self.audio_data = []
        self.sample_rate = 22050
        self.channels = 1
        self.sample_width = 2
        self.enable_playback = enable_playback

    def on_open(self):
        print("语音合成开始...")
        self.audio_data = []
        if self.enable_playback:
            self._player = pyaudio.PyAudio()
            self._stream = self._player.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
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
        self.audio_data.append(data)
        if self.enable_playback and self._stream:
            self._stream.write(data)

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
        
        print(f"音频已保存到: {output_path}")
        return output_path

    def get_audio_bytes(self):
        return b''.join(self.audio_data)
