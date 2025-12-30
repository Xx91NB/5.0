#!/usr/bin/env python3
"""
系统协调器 - 整合语音识别和商品识别
"""
import time
import threading
import queue
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)

@dataclass
class SystemEvent:
    """系统事件"""
    event_type: str
    timestamp: float
    data: Dict
    source: str

class SystemOrchestrator:
    """系统协调器"""
    
    def __init__(self, mode='both', config_path='config/default.yaml',
                 camera_id=0, debug=False, no_gui=False):
        """
        初始化系统协调器
        
        Args:
            mode: 运行模式
            config_path: 配置文件路径
            camera_id: 摄像头ID
            debug: 调试模式
            no_gui: 禁用GUI
        """
        self.mode = mode
        self.config_path = config_path
        self.camera_id = camera_id
        self.debug = debug
        self.no_gui = no_gui
        
        # 组件状态
        self.voice_enabled = mode in ['voice', 'both']
        self.product_enabled = mode in ['product', 'both', 'screen']
        self.screen_enabled = mode == 'screen'
        
        # 系统组件
        self.voice_listener = None
        self.product_detector = None
        self.camera = None
        self.screen_capture = None
        
        # 配置管理
        self.config = {}
        self.runtime_config = {}
        
        # 事件系统
        self.event_queue = queue.Queue(maxsize=100)
        self.event_handlers = {}
        self.is_running = False
        self.main_thread = None
        
        # 性能监控
        self.metrics = {
            'start_time': None,
            'frames_processed': 0,
            'voice_commands': 0,
            'products_detected': 0,
            'events_processed': 0,
            'errors': 0
        }
        
        # 命令处理器
        self.command_handlers = {}
        
        logger.info(f"系统协调器初始化 - 模式: {mode}")
    
    def initialize(self) -> bool:
        """初始化系统"""
        try:
            # 1. 加载配置
            if not self._load_config():
                logger.error("加载配置失败")
                return False
            
            # 2. 初始化组件
            components_initialized = True
            
            if self.voice_enabled:
                if not self._init_voice_recognition():
                    logger.warning("语音识别初始化失败")
                    if self.mode == 'voice':
                        return False
                    self.voice_enabled = False
            
            if self.product_enabled:
                if not self._init_product_recognition():
                    logger.warning("商品识别初始化失败")
                    if self.mode in ['product', 'both']:
                        return False
                    self.product_enabled = False
            
            if self.screen_enabled:
                if not self._init_screen_capture():
                    logger.warning("屏幕捕获初始化失败")
                    return False
            
            # 3. 注册事件处理器
            self._register_event_handlers()
            
            # 4. 注册命令处理器
            self._register_command_handlers()
            
            # 5. 启动事件处理线程
            self._start_event_processor()
            
            logger.info("系统初始化完成")
            return True
            
        except Exception as e:
            logger.error(f"系统初始化失败: {e}", exc_info=True)
            return False
    
    def _load_config(self) -> bool:
        """加载配置"""
        try:
            import yaml
            
            config_file = Path(self.config_path)
            if not config_file.exists():
                logger.warning(f"配置文件不存在: {self.config_path}，使用默认配置")
                return self._create_default_config()
            
            with open(config_file, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f)
            
            # 加载语音配置
            voice_config_file = Path("config/voice_config.ini")
            if voice_config_file.exists():
                self.config['voice'] = self._load_ini_config(voice_config_file)
            
            # 加载商品识别配置
            product_config_file = Path("config/product_config.ini")
            if product_config_file.exists():
                self.config['product'] = self._load_ini_config(product_config_file)
            
            logger.info("配置加载成功")
            return True
            
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
            return False
    
    def _load_ini_config(self, path: Path) -> Dict:
        """加载INI配置"""
        config = {}
        try:
            current_section = None
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    if line.startswith('[') and line.endswith(']'):
                        current_section = line[1:-1]
                        config[current_section] = {}
                    elif '=' in line and current_section:
                        key, value = line.split('=', 1)
                        config[current_section][key.strip()] = value.strip()
        
        except Exception as e:
            logger.warning(f"加载INI配置失败 {path}: {e}")
        
        return config
    
    def _create_default_config(self) -> bool:
        """创建默认配置"""
        try:
            import yaml
            
            default_config = {
                'system': {
                    'name': '直播智能助手系统',
                    'version': '5.0',
                    'mode': self.mode
                },
                'voice_recognition': {
                    'keywords': {
                        'primary': ['添加商品', '识别商品', '什么商品'],
                        'secondary': ['拍照', '截图', '上架'],
                        'system': ['停止', '退出', '帮助']
                    }
                },
                'product_recognition': {
                    'camera': {
                        'default_id': self.camera_id
                    }
                }
            }
            
            config_dir = Path("config")
            config_dir.mkdir(exist_ok=True)
            
            with open(config_dir / "default.yaml", 'w', encoding='utf-8') as f:
                yaml.dump(default_config, f, default_flow_style=False, allow_unicode=True)
            
            self.config = default_config
            logger.info("默认配置已创建")
            return True
            
        except Exception as e:
            logger.error(f"创建默认配置失败: {e}")
            return False
    
    def _init_voice_recognition(self) -> bool:
        """初始化语音识别"""
        try:
            from core.voice_recognition.listener import VoiceListener
            
            voice_config = self.config.get('voice_recognition', {})
            self.voice_listener = VoiceListener(voice_config)
            
            # 注册事件处理器
            self.voice_listener.register_event_handler(
                'keyword_detected',
                self._handle_voice_event
            )
            
            # 启动监听
            if not self.voice_listener.start_listening():
                logger.error("启动语音监听失败")
                return False
            
            logger.info("语音识别初始化成功")
            return True
            
        except ImportError as e:
            logger.error(f"导入语音识别模块失败: {e}")
            return False
        except Exception as e:
            logger.error(f"初始化语音识别失败: {e}")
            return False
    
    def _init_product_recognition(self) -> bool:
        """初始化商品识别"""
        try:
            from core.product_recognition.detector import ProductDetector
            
            product_config = self.config.get('product_recognition', {})
            self.product_detector = ProductDetector(product_config)
            
            # 加载模板
            template_dir = self.config.get('paths', {}).get('templates', {}).get('images', 'data/images_material')
            if Path(template_dir).exists():
                count = self.product_detector.load_templates(template_dir)
                logger.info(f"加载了 {count} 个商品模板")
            
            # 初始化摄像头
            if not self.screen_enabled:
                import cv2
                camera_config = product_config.get('camera', {})
                self.camera = cv2.VideoCapture(camera_config.get('default_id', 0))
                
                if not self.camera.isOpened():
                    logger.error("无法打开摄像头")
                    return False
                
                # 设置摄像头参数
                resolution = camera_config.get('resolution', [1280, 720])
                if len(resolution) >= 2:
                    self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, resolution[0])
                    self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, resolution[1])
            
            logger.info("商品识别初始化成功")
            return True
            
        except ImportError as e:
            logger.error(f"导入商品识别模块失败: {e}")
            return False
        except Exception as e:
            logger.error(f"初始化商品识别失败: {e}")
            return False
    
    def _init_screen_capture(self) -> bool:
        """初始化屏幕捕获"""
        try:
            # 这里可以集成屏幕捕获模块
            # 暂时使用pyautogui作为替代
            import pyautogui
            
            # 加载校准配置
            calibration_file = Path("config/calibration.yaml")
            if calibration_file.exists():
                import yaml
                with open(calibration_file, 'r', encoding='utf-8') as f:
                    calibration = yaml.safe_load(f)
                
                screen_region = calibration.get('screen', {}).get('region', {})
                self.screen_region = (
                    screen_region.get('x', 0),
                    screen_region.get('y', 0),
                    screen_region.get('width', 1920),
                    screen_region.get('height', 1080)
                )
            else:
                self.screen_region = (0, 0, 1920, 1080)
            
            logger.info("屏幕捕获初始化成功")
            return True
            
        except ImportError as e:
            logger.error(f"导入屏幕捕获模块失败: {e}")
            return False
        except Exception as e:
            logger.error(f"初始化屏幕捕获失败: {e}")
            return False
    
    def _register_event_handlers(self):
        """注册事件处理器"""
        # 语音事件
        self.register_event_handler('voice_command', self._handle_voice_command)
        self.register_event_handler('keyword_detected', self._handle_keyword_detected)
        
        # 商品识别事件
        self.register_event_handler('product_detected', self._handle_product_detected)
        self.register_event_handler('new_template_added', self._handle_new_template)
        
        # 系统事件
        self.register_event_handler('system_error', self._handle_system_error)
        self.register_event_handler('status_update', self._handle_status_update)
        
        logger.debug("事件处理器注册完成")
    
    def _register_command_handlers(self):
        """注册命令处理器"""
        self.register_command_handler('添加商品', self._handle_add_product)
        self.register_command_handler('识别商品', self._handle_identify_product)
        self.register_command_handler('什么商品', self._handle_identify_product)
        self.register_command_handler('拍照', self._handle_take_photo)
        self.register_command_handler('截图', self._handle_take_photo)
        self.register_command_handler('停止', self._handle_stop)
        self.register_command_handler('退出', self._handle_stop)
        self.register_command_handler('帮助', self._handle_help)
        
        logger.debug("命令处理器注册完成")
    
    def _handle_voice_event(self, event_data: Dict):
        """处理语音事件"""
        event = SystemEvent(
            event_type='keyword_detected',
            timestamp=time.time(),
            data=event_data,
            source='voice'
        )
        self._add_event(event)
    
    def _handle_voice_command(self, event: SystemEvent):
        """处理语音命令"""
        command_text = event.data.get('text', '')
        confidence = event.data.get('confidence', 0.0)
        
        logger.info(f"语音命令: {command_text} (置信度: {confidence:.2f})")
        self.metrics['voice_commands'] += 1
        
        # 查找对应的命令处理器
        for keyword, handler in self.command_handlers.items():
            if keyword in command_text:
                try:
                    result = handler(command_text)
                    logger.info(f"命令处理结果: {result}")
                except Exception as e:
                    logger.error(f"命令处理失败: {e}")
                break
    
    def _handle_keyword_detected(self, event: SystemEvent):
        """处理关键词检测"""
        # 这里可以添加额外的关键词处理逻辑
        pass
    
    def _handle_product_detected(self, event: SystemEvent):
        """处理商品检测"""
        matches = event.data.get('matches', [])
        if matches:
            best_match = matches[0]
            logger.info(f"检测到商品: {best_match['name']} (置信度: {best_match['confidence']:.2f})")
            self.metrics['products_detected'] += 1
    
    def _handle_new_template(self, event: SystemEvent):
        """处理新模板添加"""
        template_name = event.data.get('name', '')
        logger.info(f"新模板添加: {template_name}")
    
    def _handle_system_error(self, event: SystemEvent):
        """处理系统错误"""
        error_msg = event.data.get('error', '未知错误')
        logger.error(f"系统错误: {error_msg}")
        self.metrics['errors'] += 1
    
    def _handle_status_update(self, event: SystemEvent):
        """处理状态更新"""
        # 这里可以添加状态更新逻辑
        pass
    
    def _handle_add_product(self, command: str) -> Dict:
        """处理添加商品命令"""
        try:
            # 捕获当前帧
            frame = self._capture_frame()
            if frame is None:
                return {'status': 'error', 'message': '无法捕获图像'}
            
            # 生成商品名称
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            product_name = f"商品_{timestamp}"
            
            # 添加为模板
            if self.product_detector:
                success = self.product_detector.add_template(frame, product_name)
                if success:
                    # 触发事件
                    event = SystemEvent(
                        event_type='new_template_added',
                        timestamp=time.time(),
                        data={'name': product_name},
                        source='command'
                    )
                    self._add_event(event)
                    
                    return {'status': 'success', 'name': product_name}
                else:
                    return {'status': 'error', 'message': '添加模板失败'}
            
            return {'status': 'error', 'message': '商品识别器未初始化'}
            
        except Exception as e:
            logger.error(f"添加商品失败: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _handle_identify_product(self, command: str) -> Dict:
        """处理识别商品命令"""
        try:
            # 捕获当前帧
            frame = self._capture_frame()
            if frame is None:
                return {'status': 'error', 'message': '无法捕获图像'}
            
            # 识别商品
            if self.product_detector:
                result = self.product_detector.detect(frame)
                
                if result.get('success') and result.get('matches'):
                    matches = result['matches']
                    best_match = matches[0]
                    
                    return {
                        'status': 'success',
                        'product': best_match['name'],
                        'confidence': best_match['confidence'],
                        'matches': len(matches)
                    }
                else:
                    return {'status': 'no_match', 'message': '未识别到商品'}
            
            return {'status': 'error', 'message': '商品识别器未初始化'}
            
        except Exception as e:
            logger.error(f"识别商品失败: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _handle_take_photo(self, command: str) -> Dict:
        """处理拍照命令"""
        try:
            # 捕获当前帧
            frame = self._capture_frame()
            if frame is None:
                return {'status': 'error', 'message': '无法捕获图像'}
            
            # 保存截图
            import cv2
            from pathlib import Path
            
            screenshots_dir = Path("outputs/screenshots")
            screenshots_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = screenshots_dir / f"screenshot_{timestamp}.jpg"
            
            cv2.imwrite(str(filename), frame)
            
            return {'status': 'success', 'file': str(filename)}
            
        except Exception as e:
            logger.error(f"拍照失败: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _handle_stop(self, command: str) -> Dict:
        """处理停止命令"""
        self.is_running = False
        return {'status': 'success', 'message': '系统正在停止'}
    
    def _handle_help(self, command: str) -> Dict:
        """处理帮助命令"""
        commands = list(self.command_handlers.keys())
        return {
            'status': 'success',
            'commands': commands,
            'message': f"可用命令: {', '.join(commands)}"
        }
    
    def _capture_frame(self):
        """捕获帧"""
        try:
            if self.screen_enabled and self.screen_capture:
                # 屏幕捕获
                import pyautogui
                if hasattr(self, 'screen_region'):
                    return pyautogui.screenshot(region=self.screen_region)
                else:
                    return pyautogui.screenshot()
            elif self.camera:
                # 摄像头捕获
                import cv2
                ret, frame = self.camera.read()
                if ret:
                    return frame
            else:
                logger.warning("没有可用的捕获源")
                
        except Exception as e:
            logger.error(f"捕获帧失败: {e}")
        
        return None
    
    def _start_event_processor(self):
        """启动事件处理线程"""
        self.event_processor = threading.Thread(
            target=self._event_processing_loop,
            daemon=True,
            name="EventProcessor"
        )
        self.event_processor.start()
        logger.debug("事件处理器线程启动")
    
    def _event_processing_loop(self):
        """事件处理循环"""
        logger.info("事件处理循环启动")
        
        while self.is_running:
            try:
                # 获取事件（带超时）
                try:
                    event = self.event_queue.get(timeout=0.1)
                except queue.Empty:
                    continue
                
                # 处理事件
                self._process_event(event)
                self.metrics['events_processed'] += 1
                
                # 标记任务完成
                self.event_queue.task_done()
                
            except Exception as e:
                logger.error(f"事件处理出错: {e}")
                self.metrics['errors'] += 1
        
        logger.info("事件处理循环结束")
    
    def _process_event(self, event: SystemEvent):
        """处理单个事件"""
        try:
            # 调用事件处理器
            if event.event_type in self.event_handlers:
                for handler in self.event_handlers[event.event_type]:
                    handler(event)
            else:
                logger.debug(f"未注册的事件类型: {event.event_type}")
                
        except Exception as e:
            logger.error(f"处理事件失败 ({event.event_type}): {e}")
    
    def register_event_handler(self, event_type: str, handler: Callable):
        """注册事件处理器"""
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        
        self.event_handlers[event_type].append(handler)
    
    def register_command_handler(self, command: str, handler: Callable):
        """注册命令处理器"""
        self.command_handlers[command] = handler
    
    def _add_event(self, event: SystemEvent):
        """添加事件到队列"""
        try:
            self.event_queue.put_nowait(event)
        except queue.Full:
            logger.warning("事件队列已满，丢弃事件")
    
    def run(self, duration: Optional[int] = None):
        """运行系统"""
        self.is_running = True
        self.metrics['start_time'] = time.time()
        
        logger.info("系统开始运行")
        
        try:
            # 显示欢迎信息
            self._show_welcome_message()
            
            # 主循环
            start_time = time.time()
            
            while self.is_running:
                try:
                    # 处理商品识别
                    if self.product_enabled and not self.screen_enabled:
                        frame = self._capture_frame()
                        if frame is not None:
                            # 检测商品
                            result = self.product_detector.detect(frame)
                            self.metrics['frames_processed'] += 1
                            
                            if result.get('success') and result.get('matches'):
                                # 触发商品检测事件
                                event = SystemEvent(
                                    event_type='product_detected',
                                    timestamp=time.time(),
                                    data=result,
                                    source='product'
                                )
                                self._add_event(event)
                    
                    # 处理语音命令
                    if self.voice_enabled:
                        command_data = self.voice_listener.get_command(timeout=0.01)
                        if command_data:
                            # 触发语音命令事件
                            event = SystemEvent(
                                event_type='voice_command',
                                timestamp=time.time(),
                                data=command_data,
                                source='voice'
                            )
                            self._add_event(event)
                    
                    # 检查运行时长
                    if duration and (time.time() - start_time) > duration:
                        logger.info(f"达到运行时长: {duration}秒")
                        break
                    
                    # 短暂暂停，避免CPU占用过高
                    time.sleep(0.01)
                    
                except KeyboardInterrupt:
                    logger.info("用户中断系统运行")
                    break
                except Exception as e:
                    logger.error(f"主循环出错: {e}")
                    self.metrics['errors'] += 1
                    time.sleep(1)
        
        finally:
            # 清理资源
            self._cleanup()
            
            logger.info("系统运行结束")
    
    def _show_welcome_message(self):
        """显示欢迎信息"""
        print("\n" + "=" * 60)
        print("           直播智能助手系统 5.0")
        print("=" * 60)
        
        print(f"\n运行模式: {self.mode}")
        print(f"摄像头: {self.camera_id}")
        print(f"调试模式: {'开启' if self.debug else '关闭'}")
        
        print("\n🎤 语音命令:")
        print("  • 添加商品 - 保存当前画面为新商品")
        print("  • 识别商品 - 识别当前摄像头中的商品")
        print("  • 拍照 - 保存当前截图")
        print("  • 停止 - 退出系统")
        print("  • 帮助 - 显示帮助信息")
        
        print("\n⌨️  快捷键:")
        print("  • Q - 退出程序")
        print("  • S - 保存截图")
        print("  • L - 学习当前商品")
        print("  • P - 暂停/继续")
        
        print("\n" + "=" * 60)
        print("系统正在运行... (按Ctrl+C退出)")
        print("=" * 60)
    
    def _cleanup(self):
        """清理资源"""
        self.is_running = False
        
        # 停止语音监听
        if self.voice_listener:
            self.voice_listener.stop_listening()
        
        # 释放摄像头
        if self.camera:
            import cv2
            self.camera.release()
        
        # 等待事件处理器线程结束
        if hasattr(self, 'event_processor') and self.event_processor.is_alive():
            self.event_processor.join(timeout=2)
        
        logger.info("资源清理完成")
    
    def get_status(self) -> Dict:
        """获取系统状态"""
        status = {
            'mode': self.mode,
            'running': self.is_running,
            'voice_enabled': self.voice_enabled,
            'product_enabled': self.product_enabled,
            'screen_enabled': self.screen_enabled,
            'metrics': self.metrics.copy()
        }
        
        # 添加组件状态
        if self.voice_listener:
            status['voice_stats'] = self.voice_listener.get_stats()
        
        if self.product_detector:
            status['product_stats'] = self.product_detector.get_stats()
        
        # 计算运行时间
        if self.metrics['start_time']:
            status['uptime'] = time.time() - self.metrics['start_time']
        
        return status
    
    def get_report(self) -> Dict:
        """获取运行报告"""
        if not self.metrics['start_time']:
            return {}
        
        uptime = time.time() - self.metrics['start_time']
        
        report = {
            'run_time': {
                'total_seconds': uptime,
                'formatted': self._format_duration(uptime)
            },
            'performance': {
                'frames_processed': self.metrics['frames_processed'],
                'frames_per_second': self.metrics['frames_processed'] / uptime if uptime > 0 else 0,
                'voice_commands': self.metrics['voice_commands'],
                'products_detected': self.metrics['products_detected'],
                'events_processed': self.metrics['events_processed']
            },
            'errors': self.metrics['errors'],
            'mode': self.mode,
            'timestamp': time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        return report
    
    def _format_duration(self, seconds: float) -> str:
        """格式化持续时间"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        seconds = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}小时{minutes}分{seconds}秒"
        elif minutes > 0:
            return f"{minutes}分{seconds}秒"
        else:
            return f"{seconds}秒"