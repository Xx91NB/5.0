#!/usr/bin/env python3
"""
增强版系统协调器 - 支持视频预学习 + 多模态实时匹配
"""
import sys
import os
import time
import json
import threading
import queue
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import cv2
import numpy as np

# 添加项目根目录
sys.path.insert(0, str(Path(__file__).parent.parent))

logger = logging.getLogger(__name__)

class EnhancedOrchestrator:
    """增强版系统协调器"""
    
    def __init__(self, config_path: str = "config/enhanced_config.yaml"):
        """
        初始化增强版协调器
        
        Args:
            config_path: 配置文件路径
        """
        self.config = self._load_config(config_path)
        self.config_path = config_path
        
        # 系统状态
        self.is_running = False
        self.is_learning = False
        self.current_mode = "realtime"
        
        # 组件
        self.multi_modal_matcher = None
        self.video_capture = None
        self.audio_capture = None
        self.output_manager = None
        
        # 数据缓存
        self.video_buffer = []
        self.audio_buffer = []
        self.detection_history = []
        
        # 统计信息
        self.stats = {
            'start_time': None,
            'frames_processed': 0,
            'detections_found': 0,
            'voice_commands': 0,
            'learning_samples': 0,
            'last_detection': None
        }
        
        # 线程
        self.processing_thread = None
        self.audio_thread = None
        self.event_queue = queue.Queue()
        
        # 输出文件
        self.detection_output_file = None
        
        logger.info("增强版协调器初始化完成")
    
    def _load_config(self, config_path: str) -> Dict:
        """加载配置"""
        try:
            import yaml
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # 加载默认值
            default_config = {
                'system': {'mode': 'realtime'},
                'video': {'camera_id': 0, 'resolution': [1280, 720]},
                'audio': {'device_id': 0, 'sample_rate': 16000},
                'matching': {'min_confidence': 0.7, 'fusion_weight': 0.6},
                'output': {'save_detections': True, 'format': 'txt'}
            }
            
            # 合并配置
            for key, value in default_config.items():
                if key not in config:
                    config[key] = value
            
            return config
            
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
            return {}
    
    def initialize(self) -> bool:
        """初始化系统组件"""
        try:
            # 1. 初始化多模态匹配器
            from multi_modal_matcher import MultiModalMatcher
            self.multi_modal_matcher = MultiModalMatcher(
                config=self.config.get('matching', {})
            )
            
            # 2. 初始化视频捕获
            video_config = self.config.get('video', {})
            self.video_capture = cv2.VideoCapture(video_config.get('camera_id', 0))
            
            # 设置分辨率
            resolution = video_config.get('resolution', [1280, 720])
            self.video_capture.set(cv2.CAP_PROP_FRAME_WIDTH, resolution[0])
            self.video_capture.set(cv2.CAP_PROP_FRAME_HEIGHT, resolution[1])
            
            if not self.video_capture.isOpened():
                logger.error("无法打开摄像头")
                return False
            
            # 3. 初始化音频捕获
            audio_config = self.config.get('audio', {})
            try:
                import pyaudio
                self.audio = pyaudio.PyAudio()
                self.audio_stream = self.audio.open(
                    format=pyaudio.paInt16,
                    channels=1,
                    rate=audio_config.get('sample_rate', 16000),
                    input=True,
                    input_device_index=audio_config.get('device_id', 0),
                    frames_per_buffer=1024
                )
            except ImportError:
                logger.warning("PyAudio未安装，音频功能将受限")
                self.audio_stream = None
            
            # 4. 初始化输出管理器
            self._init_output_manager()
            
            # 5. 启动处理线程
            self._start_processing_thread()
            
            logger.info("系统组件初始化完成")
            return True
            
        except Exception as e:
            logger.error(f"系统初始化失败: {e}")
            return False
    
    def _init_output_manager(self):
        """初始化输出管理器"""
        output_config = self.config.get('output', {})
        output_dir = Path(output_config.get('directory', 'outputs/enhanced'))
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建检测结果文件
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        self.detection_output_file = output_dir / f"detections_{timestamp}.txt"
        
        # 写入文件头
        with open(self.detection_output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("多模态商品检测结果\n")
            f.write(f"开始时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n\n")
    
    def load_templates(self, templates_path: str) -> bool:
        """加载多模态模板"""
        try:
            if self.multi_modal_matcher:
                return self.multi_modal_matcher.load_templates(templates_path)
            return False
        except Exception as e:
            logger.error(f"加载模板失败: {e}")
            return False
    
    def start_realtime_analysis(self, camera_id: int = None, 
                               audio_device: int = None,
                               output_dir: str = None):
        """开始实时分析"""
        # 更新配置
        if camera_id is not None:
            self.config['video']['camera_id'] = camera_id
        
        if audio_device is not None:
            self.config['audio']['device_id'] = audio_device
        
        if output_dir:
            self.config['output']['directory'] = output_dir
            self._init_output_manager()
        
        # 初始化系统
        if not self.initialize():
            logger.error("系统初始化失败，无法启动")
            return
        
        self.is_running = True
        self.stats['start_time'] = time.time()
        
        logger.info("实时分析已启动")
        
        # 显示实时界面（可选）
        if not self.config.get('system', {}).get('no_gui', False):
            self._start_gui()
    
    def _start_processing_thread(self):
        """启动处理线程"""
        self.processing_thread = threading.Thread(
            target=self._processing_loop,
            daemon=True,
            name="ProcessingThread"
        )
        self.processing_thread.start()
        
        logger.debug("处理线程已启动")
    
    def _processing_loop(self):
        """处理循环"""
        frame_interval = 1.0 / self.config.get('video', {}).get('fps', 30)
        last_process_time = 0
        
        while self.is_running:
            try:
                current_time = time.time()
                
                # 控制处理频率
                if current_time - last_process_time < frame_interval:
                    time.sleep(0.001)
                    continue
                
                # 1. 捕获视频帧
                frame = self._capture_frame()
                if frame is None:
                    time.sleep(0.1)
                    continue
                
                # 2. 捕获音频
                audio_data = self._capture_audio()
                
                # 3. 多模态匹配
                if self.multi_modal_matcher:
                    match_result = self.multi_modal_matcher.realtime_match(
                        frame, audio_data
                    )
                    
                    if match_result:
                        self._handle_detection(match_result, frame)
                
                # 4. 更新统计
                self.stats['frames_processed'] += 1
                last_process_time = current_time
                
                # 5. 处理事件队列
                self._process_events()
                
            except Exception as e:
                logger.error(f"处理循环出错: {e}")
                time.sleep(0.1)
    
    def _capture_frame(self) -> Optional[np.ndarray]:
        """捕获视频帧"""
        try:
            if self.video_capture:
                ret, frame = self.video_capture.read()
                if ret:
                    return frame
        except Exception as e:
            logger.error(f"捕获帧失败: {e}")
        return None
    
    def _capture_audio(self) -> Optional[bytes]:
        """捕获音频"""
        try:
            if self.audio_stream:
                data = self.audio_stream.read(1024, exception_on_overflow=False)
                return data
        except Exception as e:
            logger.debug(f"捕获音频失败: {e}")
        return None
    
    def _handle_detection(self, match_result: Dict, frame: np.ndarray):
        """处理检测结果"""
        try:
            # 更新统计
            self.stats['detections_found'] += 1
            self.stats['last_detection'] = {
                'product': match_result.get('product_name', '未知'),
                'confidence': match_result.get('fused_confidence', 0),
                'timestamp': time.time()
            }
            
            # 保存到历史
            self.detection_history.append({
                **match_result,
                'timestamp': time.time(),
                'frame_index': self.stats['frames_processed']
            })
            
            # 限制历史长度
            if len(self.detection_history) > 1000:
                self.detection_history = self.detection_history[-1000:]
            
            # 保存检测结果到文件
            self._save_detection_to_file(match_result)
            
            # 保存高置信度样本（学习模式）
            if self.is_learning and match_result.get('fused_confidence', 0) > 0.8:
                self._save_learning_sample(frame, match_result)
            
            # 触发事件
            self.event_queue.put({
                'type': 'product_detected',
                'data': match_result,
                'timestamp': time.time()
            })
            
        except Exception as e:
            logger.error(f"处理检测结果失败: {e}")
    
    def _save_detection_to_file(self, detection: Dict):
        """保存检测结果到文件"""
        try:
            if self.detection_output_file:
                timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
                
                with open(self.detection_output_file, 'a', encoding='utf-8') as f:
                    f.write(f"[{timestamp}] ")
                    f.write(f"商品: {detection.get('product_name', '未知')} | ")
                    f.write(f"置信度: {detection.get('fused_confidence', 0):.3f} | ")
                    f.write(f"视觉: {detection.get('visual_confidence', 0):.2f} | ")
                    f.write(f"听觉: {detection.get('audio_confidence', 0):.2f} | ")
                    f.write(f"匹配度: {detection.get('alignment_score', 0):.2f}\n")
                
                # 同时保存到CSV（如果启用）
                if self.config.get('output', {}).get('save_csv', True):
                    csv_file = self.detection_output_file.with_suffix('.csv')
                    file_exists = csv_file.exists()
                    
                    import csv
                    with open(csv_file, 'a', newline='', encoding='utf-8') as f:
                        writer = csv.writer(f)
                        if not file_exists:
                            writer.writerow([
                                'timestamp', 'product_id', 'product_name',
                                'fused_confidence', 'visual_confidence',
                                'audio_confidence', 'alignment_score'
                            ])
                        
                        writer.writerow([
                            timestamp,
                            detection.get('product_id', ''),
                            detection.get('product_name', ''),
                            f"{detection.get('fused_confidence', 0):.4f}",
                            f"{detection.get('visual_confidence', 0):.4f}",
                            f"{detection.get('audio_confidence', 0):.4f}",
                            f"{detection.get('alignment_score', 0):.4f}"
                        ])
        
        except Exception as e:
            logger.error(f"保存检测结果失败: {e}")
    
    def _save_learning_sample(self, frame: np.ndarray, detection: Dict):
        """保存学习样本"""
        try:
            output_dir = Path("data/learning_samples")
            output_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            product_name = detection.get('product_name', 'unknown').replace(' ', '_')
            
            # 保存图像
            image_file = output_dir / f"sample_{product_name}_{timestamp}.jpg"
            cv2.imwrite(str(image_file), frame)
            
            # 保存元数据
            meta_file = output_dir / f"sample_{product_name}_{timestamp}.json"
            with open(meta_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'product_name': detection.get('product_name'),
                    'product_id': detection.get('product_id'),
                    'fused_confidence': detection.get('fused_confidence'),
                    'visual_confidence': detection.get('visual_confidence'),
                    'audio_confidence': detection.get('audio_confidence'),
                    'timestamp': timestamp,
                    'image_file': str(image_file)
                }, f, indent=2, ensure_ascii=False)
            
            self.stats['learning_samples'] += 1
            logger.info(f"学习样本已保存: {product_name}")
            
        except Exception as e:
            logger.error(f"保存学习样本失败: {e}")
    
    def _process_events(self):
        """处理事件队列"""
        try:
            while not self.event_queue.empty():
                event = self.event_queue.get_nowait()
                
                if event['type'] == 'product_detected':
                    # 这里可以添加额外的处理逻辑
                    pass
                
                elif event['type'] == 'voice_command':
                    self._handle_voice_command(event['data'])
        
        except queue.Empty:
            pass
        except Exception as e:
            logger.error(f"处理事件失败: {e}")
    
    def _handle_voice_command(self, command: Dict):
        """处理语音命令"""
        try:
            text = command.get('text', '').lower()
            confidence = command.get('confidence', 0)
            
            if confidence < 0.5:
                return
            
            self.stats['voice_commands'] += 1
            
            if '添加商品' in text and self.is_learning:
                # 捕获当前帧并学习
                frame = self._capture_frame()
                if frame is not None:
                    self._learn_from_frame(frame, text)
            
            elif '识别商品' in text or '什么商品' in text:
                # 触发一次识别
                frame = self._capture_frame()
                if frame is not None and self.multi_modal_matcher:
                    self.multi_modal_matcher.match_visual_only(frame)
            
            elif '拍照' in text or '截图' in text:
                self.take_screenshot()
            
            elif '停止' in text or '退出' in text:
                self.stop()
            
            logger.info(f"语音命令: {text} (置信度: {confidence:.2f})")
        
        except Exception as e:
            logger.error(f"处理语音命令失败: {e}")
    
    def _learn_from_frame(self, frame: np.ndarray, description: str):
        """从帧中学习"""
        try:
            # 生成商品名称
            import hashlib
            frame_hash = hashlib.md5(frame.tobytes()).hexdigest()[:8]
            product_name = f"learned_{frame_hash}"
            
            # 添加到匹配器
            if self.multi_modal_matcher:
                self.multi_modal_matcher.add_template(
                    frame=frame,
                    product_id=product_name,
                    product_name=description,
                    audio_text=description
                )
            
            # 保存到文件
            output_dir = Path("data/learned_products")
            output_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            image_file = output_dir / f"{product_name}_{timestamp}.jpg"
            cv2.imwrite(str(image_file), frame)
            
            # 保存元数据
            meta_file = output_dir / f"{product_name}_{timestamp}.json"
            with open(meta_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'product_name': product_name,
                    'description': description,
                    'learned_at': timestamp,
                    'image_file': str(image_file)
                }, f, indent=2, ensure_ascii=False)
            
            logger.info(f"学习完成: {product_name} - {description}")
            
        except Exception as e:
            logger.error(f"学习失败: {e}")
    
    def take_screenshot(self):
        """截图"""
        try:
            frame = self._capture_frame()
            if frame is not None:
                output_dir = Path("outputs/screenshots")
                output_dir.mkdir(parents=True, exist_ok=True)
                
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                filename = output_dir / f"screenshot_{timestamp}.jpg"
                
                cv2.imwrite(str(filename), frame)
                logger.info(f"截图已保存: {filename}")
        
        except Exception as e:
            logger.error(f"截图失败: {e}")
    
    def enable_learning_mode(self, enabled: bool = True):
        """启用/禁用学习模式"""
        self.is_learning = enabled
        mode = "启用" if enabled else "禁用"
        logger.info(f"{mode}学习模式")
    
    def get_status(self) -> Dict:
        """获取系统状态"""
        uptime = time.time() - self.stats['start_time'] if self.stats['start_time'] else 0
        
        status = {
            'running': self.is_running,
            'learning': self.is_learning,
            'uptime': uptime,
            'frames_processed': self.stats['frames_processed'],
            'detections_found': self.stats['detections_found'],
            'voice_commands': self.stats['voice_commands'],
            'learning_samples': self.stats['learning_samples'],
            'last_detection': self.stats['last_detection'],
            'fps': self.stats['frames_processed'] / uptime if uptime > 0 else 0
        }
        
        return status
    
    def generate_report(self) -> Optional[Path]:
        """生成运行报告"""
        try:
            output_dir = Path(self.config.get('output', {}).get('directory', 'outputs/enhanced'))
            output_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            report_file = output_dir / f"report_{timestamp}.txt"
            
            status = self.get_status()
            
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write("=" * 60 + "\n")
                f.write("多模态系统运行报告\n")
                f.write(f"生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 60 + "\n\n")
                
                # 统计信息
                f.write("📊 统计信息:\n")
                f.write(f"   运行时长: {status['uptime']:.1f}秒\n")
                f.write(f"   处理帧数: {status['frames_processed']}\n")
                f.write(f"   检测次数: {status['detections_found']}\n")
                f.write(f"   语音命令: {status['voice_commands']}\n")
                f.write(f"   学习样本: {status['learning_samples']}\n")
                f.write(f"   平均FPS: {status['fps']:.1f}\n\n")
                
                # 检测历史（最近10次）
                if self.detection_history:
                    f.write("🎯 最近检测记录:\n")
                    recent_detections = self.detection_history[-10:]
                    for i, det in enumerate(recent_detections, 1):
                        time_str = time.strftime("%H:%M:%S", time.localtime(det['timestamp']))
                        f.write(f"   {i}. [{time_str}] {det.get('product_name', '未知')} "
                               f"(置信度: {det.get('fused_confidence', 0):.3f})\n")
                    f.write("\n")
                
                # 配置信息
                f.write("⚙️  系统配置:\n")
                f.write(f"   运行模式: {self.current_mode}\n")
                f.write(f"   学习模式: {'启用' if self.is_learning else '禁用'}\n")
                f.write(f"   配置文件: {self.config_path}\n")
                f.write(f"   输出目录: {output_dir}\n")
                
                f.write("\n" + "=" * 60 + "\n")
                f.write("报告结束\n")
                f.write("=" * 60 + "\n")
            
            logger.info(f"运行报告已生成: {report_file}")
            return report_file
            
        except Exception as e:
            logger.error(f"生成报告失败: {e}")
            return None
    
    def _start_gui(self):
        """启动GUI界面（可选）"""
        try:
            # 创建简单的OpenCV显示窗口
            import cv2
            
            window_name = "多模态直播助手"
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window_name, 1280, 720)
            
            # 在另一个线程中运行GUI
            def gui_loop():
                while self.is_running:
                    frame = self._capture_frame()
                    if frame is not None:
                        # 添加状态信息
                        status = self.get_status()
                        
                        # 绘制状态
                        cv2.putText(frame, f"FPS: {status['fps']:.1f}", 
                                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                                   0.7, (0, 255, 0), 2)
                        cv2.putText(frame, f"检测: {status['detections_found']}", 
                                   (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 
                                   0.7, (0, 255, 0), 2)
                        cv2.putText(frame, f"学习: {'开' if self.is_learning else '关'}", 
                                   (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 
                                   0.7, (0, 255, 0), 2)
                        
                        # 显示最后检测结果
                        if status['last_detection']:
                            det = status['last_detection']
                            cv2.putText(frame, f"商品: {det['product']}", 
                                       (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 
                                       0.7, (0, 255, 0), 2)
                            cv2.putText(frame, f"置信度: {det['confidence']:.2f}", 
                                       (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 
                                       0.7, (0, 255, 0), 2)
                        
                        # 显示帮助信息
                        cv2.putText(frame, "Q:退出 S:截图 L:学习模式 P:暂停", 
                                   (10, frame.shape[0] - 40), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                        
                        # 显示
                        cv2.imshow(window_name, frame)
                    
                    # 检查按键
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q'):
                        self.stop()
                    elif key == ord('s'):
                        self.take_screenshot()
                    elif key == ord('l'):
                        self.enable_learning_mode(not self.is_learning)
                    elif key == ord('p'):
                        # 暂停/继续
                        pass
                    
                    time.sleep(0.01)
                
                cv2.destroyAllWindows()
            
            gui_thread = threading.Thread(target=gui_loop, daemon=True)
            gui_thread.start()
            
        except Exception as e:
            logger.warning(f"GUI启动失败: {e}")
    
    def stop(self):
        """停止系统"""
        self.is_running = False
        
        # 等待线程结束
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=2)
        
        # 释放资源
        if self.video_capture:
            self.video_capture.release()
        
        if hasattr(self, 'audio_stream') and self.audio_stream:
            self.audio_stream.stop_stream()
            self.audio_stream.close()
        
        if hasattr(self, 'audio') and self.audio:
            self.audio.terminate()
        
        # 生成最终报告
        self.generate_report()
        
        logger.info("系统已停止")
    
    def __del__(self):
        """析构函数"""
        if self.is_running:
            self.stop()