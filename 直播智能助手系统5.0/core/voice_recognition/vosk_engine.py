#!/usr/bin/env python3
"""
Vosk引擎封装
"""
import json
import logging
import queue
import threading
import time
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class VoskEngine:
    """Vosk语音识别引擎"""
    
    def __init__(self, model_path: str = "data/voice_models/vosk-model-small-cn-0.22",
                 sample_rate: int = 16000):
        self.model_path = model_path
        self.sample_rate = sample_rate
        self.model = None
        self.recognizer = None
        self.is_listening = False
        self.result_queue = queue.Queue()
        self.audio_thread = None
        
    def initialize(self) -> bool:
        """初始化引擎"""
        try:
            import vosk
            import pyaudio
            
            # 检查模型路径
            from pathlib import Path
            model_dir = Path(self.model_path)
            if not model_dir.exists():
                logger.error(f"模型路径不存在: {self.model_path}")
                return False
            
            # 加载模型
            self.model = vosk.Model(str(model_dir))
            self.recognizer = vosk.KaldiRecognizer(self.model, self.sample_rate)
            
            # 初始化音频
            self.audio = pyaudio.PyAudio()
            
            logger.info("Vosk引擎初始化成功")
            return True
            
        except ImportError as e:
            logger.error(f"导入Vosk失败: {e}")
            return False
        except Exception as e:
            logger.error(f"初始化失败: {e}")
            return False
    
    def start_listening(self) -> bool:
        """开始监听"""
        if not self.recognizer:
            if not self.initialize():
                return False
        
        self.is_listening = True
        self.audio_thread = threading.Thread(target=self._audio_loop, daemon=True)
        self.audio_thread.start()
        
        logger.info("开始语音监听")
        return True
    
    def stop_listening(self):
        """停止监听"""
        self.is_listening = False
        if self.audio_thread:
            self.audio_thread.join(timeout=2)
    
    def _audio_loop(self):
        """音频循环"""
        try:
            stream = self.audio.open(
                format=self.audio.get_format_from_width(2),
                channels=1,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=4096
            )
            
            while self.is_listening:
                data = stream.read(4096, exception_on_overflow=False)
                if self.recognizer.AcceptWaveform(data):
                    result = json.loads(self.recognizer.Result())
                    text = result.get('text', '').strip()
                    if text:
                        self.result_queue.put({
                            'text': text,
                            'confidence': result.get('confidence', 0),
                            'timestamp': time.time()
                        })
            
            stream.stop_stream()
            stream.close()
            
        except Exception as e:
            logger.error(f"音频循环错误: {e}")
    
    def get_result(self, timeout: float = 1.0) -> Optional[Dict]:
        """获取识别结果"""
        try:
            return self.result_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def __del__(self):
        """析构函数"""
        self.stop_listening()
        if hasattr(self, 'audio'):
            self.audio.terminate()