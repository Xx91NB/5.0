#!/usr/bin/env python3
"""
语音监听器 - 基于Vosk的语音识别
"""
import os
import sys
import json
import queue
import threading
import time
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class VoiceCommand:
    """语音命令"""
    text: str
    confidence: float
    timestamp: float
    raw_result: Dict

class VoiceListener:
    """语音监听器"""
    
    def __init__(self, config: Optional[Dict] = None):
        """
        初始化语音监听器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # Vosk组件
        self.model = None
        self.recognizer = None
        self.audio_stream = None
        
        # 音频输入
        self.audio = None
        self.stream = None
        
        # 状态管理
        self.is_listening = False
        self.listening_thread = None
        self.command_queue = queue.Queue(maxsize=50)
        self.event_handlers = {}
        
        # 关键词管理
        self.keywords = self._load_keywords()
        self.last_command_time = 0
        self.command_cooldown = self.config.get('recognition', {}).get('command_cooldown', 2.0)
        
        # 统计信息
        self.stats = {
            'commands_received': 0,
            'keywords_detected': 0,
            'audio_errors': 0,
            'last_activity': 0
        }
        
        # 初始化Vosk
        self._init_vosk()
        
        logger.info("语音监听器初始化完成")
    
    def _load_keywords(self) -> Dict[str, List[str]]:
        """加载关键词配置"""
        keywords_config = self.config.get('keywords', {})
        
        keywords = {
            'primary': keywords_config.get('primary', [
                '添加商品', '识别商品', '什么商品'
            ]),
            'secondary': keywords_config.get('secondary', [
                '拍照', '截图', '上架', '上链接', '一百八'
            ]),
            'system': keywords_config.get('system', [
                '停止', '退出', '帮助', '暂停', '继续'
            ])
        }
        
        logger.info(f"加载关键词: {sum(len(v) for v in keywords.values())}个")
        return keywords
    
    def _init_vosk(self):
        """初始化Vosk引擎"""
        try:
            import vosk
            import pyaudio
            
            # 获取模型路径
            model_config = self.config.get('model', {})
            model_path = model_config.get('path', 'data/voice_models/vosk-model-small-cn-0.22')
            
            # 检查模型文件
            model_dir = Path(model_path)
            if not model_dir.exists():
                # 尝试查找模型
                possible_paths = [
                    model_dir,
                    Path("vosk-model-small-cn-0.22"),
                    Path.home() / ".cache" / "vosk" / "vosk-model-small-cn-0.22"
                ]
                
                for path in possible_paths:
                    if path.exists():
                        model_dir = path
                        break
                else:
                    raise FileNotFoundError(f"Vosk模型未找到: {model_path}")
            
            logger.info(f"加载Vosk模型: {model_dir}")
            self.model = vosk.Model(str(model_dir))
            
            # 创建识别器
            sample_rate = model_config.get('sample_rate', 16000)
            self.recognizer = vosk.KaldiRecognizer(self.model, sample_rate)
            self.recognizer.SetWords(True)  # 启用单词级识别
            
            # 初始化音频输入
            audio_config = self.config.get('audio', {})
            self.audio = pyaudio.PyAudio()
            
            # 选择音频设备
            device_index = audio_config.get('device_index')
            if device_index is None:
                # 自动选择输入设备
                device_index = self._find_input_device()
            
            self.stream = self.audio.open(
                format=pyaudio.paInt16,
                channels=audio_config.get('channels', 1),
                rate=sample_rate,
                input=True,
                input_device_index=device_index,
                frames_per_buffer=audio_config.get('chunk_size', 4096),
                stream_callback=self._audio_callback
            )
            
            logger.info("Vosk引擎初始化成功")
            
        except ImportError as e:
            logger.error(f"导入Vosk依赖失败: {e}")
            logger.error("请安装: pip install vosk pyaudio")
            self.recognizer = None
        except Exception as e:
            logger.error(f"初始化Vosk失败: {e}")
            self.recognizer = None
    
    def _find_input_device(self) -> int:
        """查找输入设备"""
        try:
            for i in range(self.audio.get_device_count()):
                dev_info = self.audio.get_device_info_by_index(i)
                if dev_info['maxInputChannels'] > 0:
                    logger.info(f"找到输入设备 {i}: {dev_info['name']}")
                    return i
        except:
            pass
        return 0  # 默认设备
    
    def _audio_callback(self, in_data, frame_count, time_info, status):
        """音频回调函数（用于PyAudio）"""
        if status:
            logger.warning(f"音频流状态: {status}")
        
        if self.is_listening and self.recognizer:
            # 处理音频数据
            self._process_audio_chunk(in_data)
        
        return (in_data, pyaudio.paContinue)
    
    def _process_audio_chunk(self, audio_data: bytes):
        """处理音频数据块"""
        try:
            if self.recognizer.AcceptWaveform(audio_data):
                # 获取最终识别结果
                result = json.loads(self.recognizer.Result())
                text = result.get('text', '').strip()
                
                if text:
                    self._handle_recognition_result(result, text)
            else:
                # 获取部分结果
                partial = json.loads(self.recognizer.PartialResult())
                text = partial.get('partial', '').strip()
                
                if text:
                    # 可以在这里处理部分结果（如实时显示）
                    pass
        
        except Exception as e:
            logger.error(f"处理音频数据失败: {e}")
            self.stats['audio_errors'] += 1
    
    def _handle_recognition_result(self, result: Dict, text: str):
        """处理识别结果"""
        try:
            confidence = result.get('confidence', 0.0)
            
            # 创建命令对象
            command = VoiceCommand(
                text=text,
                confidence=confidence,
                timestamp=time.time(),
                raw_result=result
            )
            
            # 检查是否是关键词
            is_keyword, keyword_type = self._check_keyword(text)
            
            if is_keyword:
                # 检查冷却时间
                current_time = time.time()
                if current_time - self.last_command_time >= self.command_cooldown:
                    # 添加到命令队列
                    try:
                        self.command_queue.put_nowait({
                            'command': command,
                            'type': keyword_type,
                            'timestamp': current_time
                        })
                        
                        self.last_command_time = current_time
                        self.stats['keywords_detected'] += 1
                        
                        logger.info(f"检测到关键词: {text} (置信度: {confidence:.2f})")
                        
                        # 触发事件
                        self._trigger_event('keyword_detected', {
                            'text': text,
                            'type': keyword_type,
                            'confidence': confidence
                        })
                        
                    except queue.Full:
                        logger.warning("命令队列已满")
                else:
                    logger.debug(f"命令冷却中: {text}")
            else:
                logger.debug(f"识别到非关键词: {text}")
            
            self.stats['commands_received'] += 1
            self.stats['last_activity'] = time.time()
            
        except Exception as e:
            logger.error(f"处理识别结果失败: {e}")
    
    def _check_keyword(self, text: str) -> tuple[bool, Optional[str]]:
        """检查文本是否包含关键词"""
        text_lower = text.lower()
        
        for keyword_type, keywords in self.keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return True, keyword_type
        
        return False, None
    
    def start_listening(self) -> bool:
        """开始语音监听"""
        if self.recognizer is None:
            logger.error("Vosk引擎未初始化，无法开始监听")
            return False
        
        if self.is_listening:
            logger.warning("已经在监听中")
            return True
        
        try:
            self.is_listening = True
            
            # 启动监听线程
            self.listening_thread = threading.Thread(
                target=self._listening_loop,
                daemon=True,
                name="VoiceListener"
            )
            self.listening_thread.start()
            
            # 启动音频流
            if self.stream:
                self.stream.start_stream()
            
            logger.info("语音监听已启动")
            return True
            
        except Exception as e:
            logger.error(f"启动语音监听失败: {e}")
            self.is_listening = False
            return False
    
    def stop_listening(self):
        """停止语音监听"""
        self.is_listening = False
        
        # 停止音频流
        if self.stream:
            try:
                self.stream.stop_stream()
                self.stream.close()
            except:
                pass
        
        # 等待线程结束
        if self.listening_thread and self.listening_thread.is_alive():
            self.listening_thread.join(timeout=2)
        
        # 释放音频资源
        if self.audio:
            try:
                self.audio.terminate()
            except:
                pass
        
        logger.info("语音监听已停止")
    
    def _listening_loop(self):
        """监听循环"""
        logger.info("语音监听线程启动")
        
        try:
            # 重置识别器状态
            if self.recognizer:
                self.recognizer.Reset()
            
            # 主循环
            while self.is_listening:
                # 处理待处理的数据（如果有）
                time.sleep(0.01)
                
                # 检查是否需要处理队列
                if not self.command_queue.empty():
                    # 这里可以添加额外的队列处理逻辑
                    pass
                
                # 检查长时间无活动
                if time.time() - self.stats['last_activity'] > 300:  # 5分钟
                    logger.debug("语音监听无活动")
                    self.stats['last_activity'] = time.time()
        
        except Exception as e:
            logger.error(f"语音监听循环出错: {e}")
        finally:
            logger.info("语音监听线程结束")
    
    def get_command(self, timeout: Optional[float] = None) -> Optional[Dict]:
        """
        获取命令
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            命令字典或None
        """
        try:
            if timeout:
                return self.command_queue.get(timeout=timeout)
            else:
                return self.command_queue.get_nowait()
        except queue.Empty:
            return None
        except Exception as e:
            logger.error(f"获取命令失败: {e}")
            return None
    
    def get_all_commands(self) -> List[Dict]:
        """获取所有待处理命令"""
        commands = []
        
        try:
            while not self.command_queue.empty():
                commands.append(self.command_queue.get_nowait())
        except queue.Empty:
            pass
        except Exception as e:
            logger.error(f"获取所有命令失败: {e}")
        
        return commands
    
    def add_keyword(self, keyword: str, keyword_type: str = 'secondary'):
        """
        添加关键词
        
        Args:
            keyword: 关键词
            keyword_type: 关键词类型 (primary, secondary, system)
        """
        if keyword_type not in self.keywords:
            logger.warning(f"未知的关键词类型: {keyword_type}")
            keyword_type = 'secondary'
        
        if keyword not in self.keywords[keyword_type]:
            self.keywords[keyword_type].append(keyword)
            logger.info(f"添加关键词: {keyword} (类型: {keyword_type})")
    
    def remove_keyword(self, keyword: str) -> bool:
        """
        移除关键词
        
        Args:
            keyword: 关键词
            
        Returns:
            是否成功
        """
        for keyword_type, keywords in self.keywords.items():
            if keyword in keywords:
                keywords.remove(keyword)
                logger.info(f"移除关键词: {keyword} (类型: {keyword_type})")
                return True
        
        logger.warning(f"关键词不存在: {keyword}")
        return False
    
    def get_keywords(self) -> Dict[str, List[str]]:
        """获取所有关键词"""
        return {k: v.copy() for k, v in self.keywords.items()}
    
    def register_event_handler(self, event_type: str, handler: Callable):
        """
        注册事件处理器
        
        Args:
            event_type: 事件类型
            handler: 处理函数
        """
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        
        self.event_handlers[event_type].append(handler)
        logger.debug(f"注册事件处理器: {event_type}")
    
    def _trigger_event(self, event_type: str, data: Dict):
        """触发事件"""
        if event_type in self.event_handlers:
            for handler in self.event_handlers[event_type]:
                try:
                    handler(data)
                except Exception as e:
                    logger.error(f"事件处理器出错 ({event_type}): {e}")
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        stats = self.stats.copy()
        stats.update({
            'is_listening': self.is_listening,
            'queue_size': self.command_queue.qsize(),
            'keywords_total': sum(len(v) for v in self.keywords.values())
        })
        return stats
    
    def save_state(self, path: str):
        """
        保存状态
        
        Args:
            path: 保存路径
        """
        try:
            state = {
                'keywords': self.keywords,
                'stats': self.stats,
                'config': self.config,
                'timestamp': time.time()
            }
            
            state_path = Path(path)
            state_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(state_path, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
            
            logger.info(f"语音监听器状态已保存到: {path}")
            
        except Exception as e:
            logger.error(f"保存状态失败: {e}")
    
    def load_state(self, path: str) -> bool:
        """
        加载状态
        
        Args:
            path: 状态文件路径
            
        Returns:
            是否成功
        """
        try:
            state_path = Path(path)
            if not state_path.exists():
                logger.warning(f"状态文件不存在: {path}")
                return False
            
            with open(state_path, 'r', encoding='utf-8') as f:
                state = json.load(f)
            
            # 加载关键词
            if 'keywords' in state:
                for key, value in state['keywords'].items():
                    if key in self.keywords:
                        self.keywords[key] = value
            
            # 加载统计
            if 'stats' in state:
                self.stats.update(state['stats'])
            
            logger.info(f"语音监听器状态已从 {path} 加载")
            return True
            
        except Exception as e:
            logger.error(f"加载状态失败: {e}")
            return False
    
    def __del__(self):
        """析构函数"""
        if self.is_listening:
            self.stop_listening()