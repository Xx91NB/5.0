"""
语音识别模块包
"""
from .listener import VoiceListener
from .vosk_engine import VoskEngine

__all__ = ['VoiceListener', 'VoskEngine']