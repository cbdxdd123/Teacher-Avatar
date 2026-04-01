import requests
import uuid
import logging

logger = logging.getLogger(__name__)

FACE2FACE_API_URL = "http://127.0.0.1:8383/easy"
AUDIO_OUTPUT_PATH = "/code/data/teaching_audio.wav"
VIDEO_TEMPLATE_PATH = "/code/data/template.mp4"

def submit_video_task(audio_path=None, video_path=None):
    audio_url = audio_path or AUDIO_OUTPUT_PATH
    video_url = video_path or VIDEO_TEMPLATE_PATH

    import time
    task_code = f"teaching_{int(time.time())}"

    param = {
        "audio_url": audio_url,
        "video_url": video_url,
        "code": task_code,
        "chaofen": 0,
        "watermark_switch": 0,
        "pn": 1
    }

    logger.info(f"提交视频生成任务: {param}")

    try:
        response = requests.post(f"{FACE2FACE_API_URL}/submit", json=param, timeout=30)
        response.raise_for_status()
        result = response.json()
        logger.info(f"视频生成任务提交成功: {result}")
        return {
            "success": True,
            "task_code": task_code,
            "result": result
        }
    except requests.exceptions.RequestException as e:
        logger.error(f"视频生成任务提交失败: {str(e)}")
        return {
            "success": False,
            "task_code": task_code,
            "error": str(e)
        }

def query_video_status(task_code):
    try:
        response = requests.get(f"{FACE2FACE_API_URL}/query?code={task_code}", timeout=10)
        response.raise_for_status()
        result = response.json()
        return {
            "success": True,
            "result": result
        }
    except requests.exceptions.RequestException as e:
        logger.error(f"查询视频状态失败: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }
