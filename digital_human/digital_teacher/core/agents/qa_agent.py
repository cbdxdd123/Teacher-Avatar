from core.tts.manager import TTSManager
from openai import OpenAI
import os
import json

class QAAgent:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
        self.tts_manager = TTSManager() 