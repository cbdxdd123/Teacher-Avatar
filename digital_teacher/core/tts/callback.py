from dashscope.audio.tts_v2 import ResultCallback
import pyaudio

class TTSCallback(ResultCallback):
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