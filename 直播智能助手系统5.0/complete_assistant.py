# complete_assistant.py
"""
完整版直播智能助手 - 集成语音识别和区域选择
"""
import os
import sys
import cv2
import numpy as np
import json
import time
import logging
import threading
import queue
import wave
import struct
from datetime import datetime
from pathlib import Path
import argparse

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ChineseTextRenderer:
    """中文文本渲染器 - 解决OpenCV中文乱码问题"""
    
    @staticmethod
    def put_text(img, text, position, font_size=20, color=(255, 255, 255)):
        """在图像上绘制中文文本"""
        try:
            from PIL import Image, ImageDraw, ImageFont
            
            # 转换为PIL图像
            if img.shape[2] == 3:
                pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            else:
                pil_img = Image.fromarray(img)
            
            draw = ImageDraw.Draw(pil_img)
            
            # 尝试加载中文字体
            font = None
            font_paths = [
                "C:/Windows/Fonts/simhei.ttf",
                "C:/Windows/Fonts/msyh.ttc",
                "C:/Windows/Fonts/simsun.ttc",
                "/System/Library/Fonts/PingFang.ttc",
                "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"
            ]
            
            for font_path in font_paths:
                if os.path.exists(font_path):
                    try:
                        font = ImageFont.truetype(font_path, font_size)
                        break
                    except:
                        continue
            
            if font is None:
                # 使用PIL默认字体
                font = ImageFont.load_default()
            
            # 绘制文本
            draw.text(position, text, font=font, fill=color)
            
            # 转换回OpenCV格式
            return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            
        except Exception as e:
            # 如果PIL不可用，使用OpenCV绘制英文
            logger.warning(f"中文渲染失败，使用英文: {e}")
            cv2.putText(img, text, position, cv2.FONT_HERSHEY_SIMPLEX, 
                       font_size/25, color, 2)
            return img

class VoiceRecognitionManager:
    """语音识别管理器"""
    
    def __init__(self, model_path="data/voice_models/vosk-model-small-cn-0.22"):
        self.model_path = model_path
        self.command_queue = queue.Queue()
        self.is_listening = False
        self.recognizer = None
        self.audio_stream = None
        self.audio_interface = None
        
        # 语音命令映射
        self.commands = {
            "识别商品": "detect_product",
            "开始识别": "start_detection", 
            "停止识别": "stop_detection",
            "拍照截图": "capture_screenshot",
            "保存截图": "capture_screenshot",
            "添加模板": "add_template",
            "停止": "stop",
            "退出": "stop",
            "重新选择区域": "reselect_region",
            "切换模式": "toggle_mode",
            "显示帮助": "show_help"
        }
        
    def initialize(self):
        """初始化语音识别"""
        try:
            # 检查模型路径
            if not os.path.exists(self.model_path):
                logger.error(f"语音模型不存在: {self.model_path}")
                print(f"❌ 语音模型不存在，请下载到: {self.model_path}")
                print("下载地址: https://alphacephei.com/vosk/models")
                print("下载文件: vosk-model-small-cn-0.22.zip")
                return False
            
            # 导入Vosk
            try:
                from vosk import Model, KaldiRecognizer
            except ImportError:
                print("❌ 请安装Vosk: pip install vosk")
                return False
            
            # 导入音频库
            try:
                import pyaudio
            except ImportError:
                print("❌ 请安装PyAudio: pip install pyaudio")
                return False
            
            # 加载模型
            model = Model(self.model_path)
            self.recognizer = KaldiRecognizer(model, 16000)
            
            # 初始化音频输入
            self.audio_interface = pyaudio.PyAudio()
            
            print("✅ 语音识别初始化成功")
            return True
            
        except Exception as e:
            logger.error(f"语音识别初始化失败: {e}")
            print(f"❌ 语音识别初始化失败: {e}")
            return False
    
    def start_listening(self):
        """开始语音监听"""
        if not self.recognizer or not self.audio_interface:
            return False
        
        try:
            # 打开音频流
            self.audio_stream = self.audio_interface.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=4096,
                stream_callback=self._audio_callback
            )
            
            self.is_listening = True
            self.audio_stream.start_stream()
            
            print("🎤 语音监听已启动")
            print("📢 支持的语音命令:")
            for cmd in self.commands.keys():
                print(f"  • {cmd}")
            
            return True
            
        except Exception as e:
            logger.error(f"启动语音监听失败: {e}")
            return False
    
    def _audio_callback(self, in_data, frame_count, time_info, status):
        """音频回调函数"""
        if self.is_listening and self.recognizer:
            if self.recognizer.AcceptWaveform(in_data):
                result = self.recognizer.Result()
                try:
                    text = json.loads(result).get("text", "")
                    if text:
                        logger.info(f"语音识别: {text}")
                        self._process_speech(text)
                except:
                    pass
        return (None, pyaudio.paContinue)
    
    def _process_speech(self, text):
        """处理语音文本"""
        for speech_cmd, action in self.commands.items():
            if speech_cmd in text:
                logger.info(f"识别到命令: {speech_cmd} -> {action}")
                self.command_queue.put(action)
                return True
        return False
    
    def get_command(self, block=False, timeout=0.1):
        """获取语音命令"""
        try:
            if block:
                return self.command_queue.get(timeout=timeout)
            else:
                return self.command_queue.get_nowait()
        except queue.Empty:
            return None
    
    def stop_listening(self):
        """停止语音监听"""
        self.is_listening = False
        if self.audio_stream:
            self.audio_stream.stop_stream()
            self.audio_stream.close()
        if self.audio_interface:
            self.audio_interface.terminate()
        print("⏸️  语音监听已停止")
    
    def cleanup(self):
        """清理资源"""
        self.stop_listening()

class ProductDetector:
    """商品检测器"""
    
    def __init__(self, templates_dir="data/images_material"):
        self.templates_dir = templates_dir
        self.templates = []
        self.template_names = []
        self.template_features = []
        
        # 使用ORB检测器
        self.detector = cv2.ORB_create(nfeatures=1000)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    
    def load_templates(self):
        """加载商品模板"""
        print(f"📦 加载商品模板: {self.templates_dir}")
        
        if not os.path.exists(self.templates_dir):
            os.makedirs(self.templates_dir, exist_ok=True)
            print(f"📁 创建模板目录: {self.templates_dir}")
            return False
        
        import glob
        image_files = glob.glob(os.path.join(self.templates_dir, "*.jpg")) + \
                     glob.glob(os.path.join(self.templates_dir, "*.png")) + \
                     glob.glob(os.path.join(self.templates_dir, "*.jpeg"))
        
        if not image_files:
            print("⚠️  模板目录为空，请添加商品图片")
            print("   或将商品放在摄像头前按'A'键添加模板")
            return False
        
        loaded_count = 0
        for img_path in image_files:
            filename = Path(img_path).stem
            img = cv2.imread(img_path)
            
            if img is not None:
                # 提取特征
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                keypoints, descriptors = self.detector.detectAndCompute(gray, None)
                
                if descriptors is not None:
                    self.templates.append(img)
                    self.template_names.append(filename)
                    self.template_features.append(descriptors)
                    loaded_count += 1
        
        print(f"✅ 成功加载 {loaded_count} 个商品模板")
        return loaded_count > 0
    
    def detect(self, frame):
        """检测商品"""
        if not self.template_features:
            return None, 0
        
        # 转换为灰度图
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 提取特征
        keypoints, descriptors = self.detector.detectAndCompute(gray, None)
        
        if descriptors is None:
            return None, 0
        
        best_match_idx = -1
        best_match_score = 0
        
        # 与每个模板匹配
        for idx, template_desc in enumerate(self.template_features):
            try:
                matches = self.matcher.match(descriptors, template_desc)
                
                if matches:
                    matches = sorted(matches, key=lambda x: x.distance)
                    good_matches = matches[:min(10, len(matches))]
                    
                    # 计算匹配分数
                    avg_distance = np.mean([m.distance for m in good_matches])
                    score = max(0, 100 - avg_distance)
                    
                    if score > best_match_score:
                        best_match_score = score
                        best_match_idx = idx
            except Exception as e:
                logger.error(f"匹配失败: {e}")
                continue
        
        # 返回结果
        if best_match_idx >= 0 and best_match_score > 30:
            return self.template_names[best_match_idx], best_match_score
        else:
            return None, best_match_score

class RegionSelector:
    """区域选择器"""
    
    def __init__(self):
        self.drawing = False
        self.start_x = self.start_y = -1
        self.end_x = self.end_y = -1
        self.region = None
    
    def select_from_screen(self):
        """从屏幕选择区域"""
        print("🖱️  请选择识别区域...")
        
        # 捕获屏幕
        try:
            import mss
            with mss.mss() as sct:
                monitor = sct.monitors[1]
                screenshot = sct.grab(monitor)
                screen = np.array(screenshot)
                
                if screen.shape[2] == 4:
                    screen = cv2.cvtColor(screen, cv2.COLOR_BGRA2BGR)
        except:
            # 备用方法
            try:
                import pyautogui
                screenshot = pyautogui.screenshot()
                screen = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            except:
                from PIL import ImageGrab
                screenshot = ImageGrab.grab()
                screen = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        
        # 设置鼠标回调
        cv2.namedWindow("选择识别区域 (按ENTER确认，ESC取消)")
        cv2.setMouseCallback("选择识别区域 (按ENTER确认，ESC取消)", self._mouse_callback)
        
        print("说明:")
        print("  1. 鼠标拖拽选择区域")
        print("  2. 按 ENTER 键确认")
        print("  3. 按 ESC 键取消")
        
        while True:
            display = screen.copy()
            
            # 绘制选择框
            if self.drawing:
                cv2.rectangle(display, (self.start_x, self.start_y), 
                            (self.end_x, self.end_y), (0, 255, 0), 2)
            elif self.region:
                x, y, w, h = self.region
                cv2.rectangle(display, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(display, f"区域: {w}x{h}", (x, y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # 显示说明
            cv2.putText(display, "拖拽选择区域，按ENTER确认", (20, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            
            cv2.imshow("选择识别区域 (按ENTER确认，ESC取消)", display)
            key = cv2.waitKey(1) & 0xFF
            
            if key == 13:  # ENTER
                if self.region:
                    print(f"✅ 选择区域: {self.region}")
                    break
                else:
                    print("⚠️  请先选择区域")
            elif key == 27:  # ESC
                print("⏹️  取消选择")
                self.region = None
                break
        
        cv2.destroyAllWindows()
        return self.region
    
    def _mouse_callback(self, event, x, y, flags, param):
        """鼠标回调"""
        if event == cv2.EVENT_LBUTTONDOWN:
            self.drawing = True
            self.start_x, self.start_y = x, y
            self.end_x, self.end_y = x, y
        elif event == cv2.EVENT_MOUSEMOVE:
            if self.drawing:
                self.end_x, self.end_y = x, y
        elif event == cv2.EVENT_LBUTTONUP:
            self.drawing = False
            self.end_x, self.end_y = x, y
            
            # 确保是有效矩形
            x1, y1 = min(self.start_x, self.end_x), min(self.start_y, self.end_y)
            x2, y2 = max(self.start_x, self.end_x), max(self.start_y, self.end_y)
            
            if abs(x2 - x1) > 10 and abs(y2 - y1) > 10:
                self.region = (x1, y1, x2 - x1, y2 - y1)

class ScreenCapturer:
    """屏幕捕获器"""
    
    def __init__(self):
        self.capturer = None
        self._init_capturer()
    
    def _init_capturer(self):
        """初始化捕获器"""
        try:
            import mss
            self.capturer = "mss"
            self.sct = mss.mss()
        except ImportError:
            try:
                import pyautogui
                self.capturer = "pyautogui"
            except ImportError:
                from PIL import ImageGrab
                self.capturer = "pil"
    
    def capture(self, region=None):
        """捕获屏幕或区域"""
        try:
            if self.capturer == "mss":
                with self.sct as sct:
                    if region:
                        monitor = {
                            "left": region[0],
                            "top": region[1],
                            "width": region[2],
                            "height": region[3]
                        }
                    else:
                        monitor = sct.monitors[1]
                    
                    screenshot = sct.grab(monitor)
                    img = np.array(screenshot)
                    
                    if img.shape[2] == 4:
                        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                    
                    return img
            
            elif self.capturer == "pyautogui":
                import pyautogui
                if region:
                    screenshot = pyautogui.screenshot(region=region)
                else:
                    screenshot = pyautogui.screenshot()
                
                return cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            
            else:
                from PIL import ImageGrab
                if region:
                    screenshot = ImageGrab.grab(bbox=region)
                else:
                    screenshot = ImageGrab.grab()
                
                return cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
                
        except Exception as e:
            logger.error(f"屏幕捕获失败: {e}")
            return None

class CompleteAssistant:
    """完整助手"""
    
    def __init__(self, use_voice=True):
        self.voice_manager = VoiceRecognitionManager() if use_voice else None
        self.product_detector = ProductDetector()
        self.region_selector = RegionSelector()
        self.screen_capturer = ScreenCapturer()
        self.text_renderer = ChineseTextRenderer()
        
        self.current_region = None
        self.running = False
        self.auto_detect = True
        self.detection_count = 0
        
        # 创建输出目录
        os.makedirs("data/images_material", exist_ok=True)
        os.makedirs("outputs/screenshots", exist_ok=True)
        os.makedirs("outputs/products", exist_ok=True)
        os.makedirs("data/voice_models", exist_ok=True)
    
    def initialize(self):
        """初始化系统"""
        print("🔄 初始化系统...")
        
        # 初始化语音识别
        if self.voice_manager:
            print("🎤 初始化语音识别...")
            if not self.voice_manager.initialize():
                print("⚠️  语音识别初始化失败，将仅使用键盘控制")
                self.voice_manager = None
        
        # 加载商品模板
        print("📦 加载商品模板...")
        self.product_detector.load_templates()
        
        # 选择识别区域
        print("🖱️  选择识别区域...")
        self.current_region = self.region_selector.select_from_screen()
        
        if not self.current_region:
            print("⚠️  未选择区域，使用全屏")
            screen = self.screen_capturer.capture()
            if screen is not None:
                self.current_region = (0, 0, screen.shape[1], screen.shape[0])
        
        # 启动语音监听
        if self.voice_manager:
            self.voice_manager.start_listening()
        
        print("✅ 系统初始化完成")
        return True
    
    def run(self):
        """运行主循环"""
        print("\n" + "="*60)
        print("🎮 控制说明:")
        print("  • 键盘控制:")
        print("    Q/ESC - 退出程序")
        print("    S - 保存截图")
        print("    D - 手动识别商品")
        print("    A - 添加当前画面为模板")
        print("    C - 切换自动识别模式")
        print("    R - 重新选择区域")
        print("    H - 显示帮助")
        
        if self.voice_manager:
            print("  • 语音命令:")
            for cmd in self.voice_manager.commands.keys():
                print(f"    {cmd}")
        
        print("="*60 + "\n")
        print("🎬 开始运行...")
        
        self.running = True
        last_auto_detect_time = 0
        
        try:
            while self.running:
                # 捕获当前区域
                frame = self.screen_capturer.capture(self.current_region)
                if frame is None:
                    time.sleep(0.1)
                    continue
                
                current_time = time.time()
                
                # 处理语音命令
                if self.voice_manager:
                    voice_command = self.voice_manager.get_command()
                    if voice_command:
                        print(f"🎤 语音命令: {voice_command}")
                        self._handle_voice_command(voice_command, frame)
                
                # 自动检测
                detected_product = None
                confidence = 0
                
                if self.auto_detect and (current_time - last_auto_detect_time > 2):
                    detected_product, confidence = self.product_detector.detect(frame)
                    last_auto_detect_time = current_time
                    
                    if detected_product:
                        self.detection_count += 1
                        print(f"✅ 自动检测: {detected_product} ({confidence:.1f}%)")
                        self._save_product_detection(frame, detected_product, confidence)
                
                # 创建显示画面
                display_frame = self._create_display_frame(frame, detected_product, confidence)
                
                # 显示窗口
                cv2.imshow('完整直播助手 - 带语音识别', display_frame)
                
                # 处理键盘输入
                key = cv2.waitKey(1) & 0xFF
                
                if key == 27 or key == ord('q'):
                    print("⏹️ 退出程序")
                    break
                elif key == ord('s'):
                    self._save_screenshot(frame, detected_product)
                elif key == ord('d'):
                    self._manual_detect(frame)
                elif key == ord('a'):
                    self._add_template(frame)
                elif key == ord('c'):
                    self.auto_detect = not self.auto_detect
                    status = "开启" if self.auto_detect else "关闭"
                    print(f"🔄 自动识别: {status}")
                elif key == ord('r'):
                    self._reselect_region()
                elif key == ord('h'):
                    self._show_help()
        
        except KeyboardInterrupt:
            print("\n⏹️ 用户中断")
        except Exception as e:
            logger.error(f"运行错误: {e}")
            print(f"❌ 运行错误: {e}")
        finally:
            self.running = False
            if self.voice_manager:
                self.voice_manager.cleanup()
            cv2.destroyAllWindows()
            print("✅ 程序结束")
    
    def _handle_voice_command(self, command, frame):
        """处理语音命令"""
        if command == "detect_product":
            self._manual_detect(frame)
        elif command == "start_detection":
            self.auto_detect = True
            print("🎤 语音命令: 开始自动识别")
        elif command == "stop_detection":
            self.auto_detect = False
            print("🎤 语音命令: 停止自动识别")
        elif command == "capture_screenshot":
            self._save_screenshot(frame, None)
        elif command == "add_template":
            self._add_template(frame)
        elif command == "stop":
            print("🎤 语音命令: 停止程序")
            self.running = False
        elif command == "reselect_region":
            self._reselect_region()
        elif command == "toggle_mode":
            self.auto_detect = not self.auto_detect
            status = "开启" if self.auto_detect else "关闭"
            print(f"🎤 语音命令: 切换模式 -> {status}")
        elif command == "show_help":
            self._show_help()
    
    def _manual_detect(self, frame):
        """手动检测"""
        product_name, confidence = self.product_detector.detect(frame)
        if product_name:
            print(f"🎯 手动检测: {product_name} ({confidence:.1f}%)")
            self._save_product_detection(frame, product_name, confidence)
        else:
            print("🔍 手动检测: 未检测到商品")
    
    def _add_template(self, frame):
        """添加模板"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/images_material/template_{timestamp}.jpg"
        cv2.imwrite(filename, frame)
        print(f"📦 已添加新模板: {filename}")
        
        # 重新加载模板
        self.product_detector.load_templates()
    
    def _save_screenshot(self, frame, product_name=None):
        """保存截图"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if product_name:
            filename = f"outputs/screenshots/{product_name}_{timestamp}.jpg"
        else:
            filename = f"outputs/screenshots/screenshot_{timestamp}.jpg"
        
        cv2.imwrite(filename, frame)
        print(f"📸 截图已保存: {filename}")
    
    def _save_product_detection(self, frame, product_name, confidence):
        """保存商品检测结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"outputs/products/{product_name}_{timestamp}_{confidence:.0f}.jpg"
        
        # 添加标注
        annotated = frame.copy()
        annotated = self.text_renderer.put_text(annotated, f"商品: {product_name}", 
                                              (20, 40), 24, (0, 255, 0))
        annotated = self.text_renderer.put_text(annotated, f"置信度: {confidence:.1f}%", 
                                              (20, 80), 20, (0, 255, 0))
        
        cv2.imwrite(filename, annotated)
        print(f"💾 检测结果已保存: {filename}")
    
    def _reselect_region(self):
        """重新选择区域"""
        print("🔄 重新选择区域...")
        cv2.destroyAllWindows()
        self.current_region = self.region_selector.select_from_screen()
    
    def _show_help(self):
        """显示帮助"""
        print("\n" + "="*60)
        print("📖 帮助信息")
        print("="*60)
        print("键盘控制:")
        print("  Q/ESC - 退出程序")
        print("  S - 保存截图")
        print("  D - 手动识别商品")
        print("  A - 添加当前画面为模板")
        print("  C - 切换自动识别模式")
        print("  R - 重新选择区域")
        print("  H - 显示帮助")
        
        if self.voice_manager:
            print("\n语音命令:")
            for cmd in self.voice_manager.commands.keys():
                print(f"  {cmd}")
        print("="*60)
    
    def _create_display_frame(self, frame, product_name, confidence):
        """创建显示画面"""
        display = frame.copy()
        height, width = frame.shape[:2]
        
        # 使用中文渲染器
        display = self.text_renderer.put_text(display, "完整直播助手", 
                                            (10, 30), 24, (0, 255, 0))
        
        # 显示区域信息
        display = self.text_renderer.put_text(display, f"区域: {width}x{height}", 
                                            (10, 70), 18, (255, 255, 0))
        
        # 显示模板数量
        template_count = len(self.product_detector.templates)
        display = self.text_renderer.put_text(display, f"模板: {template_count}", 
                                            (10, 100), 18, (255, 255, 0))
        
        # 显示检测次数
        display = self.text_renderer.put_text(display, f"检测: {self.detection_count}", 
                                            (10, 130), 18, (255, 255, 0))
        
        # 显示自动识别状态
        auto_status = "开启" if self.auto_detect else "关闭"
        auto_color = (0, 255, 0) if self.auto_detect else (0, 0, 255)
        display = self.text_renderer.put_text(display, f"自动识别: {auto_status}", 
                                            (10, 160), 18, auto_color)
        
        # 显示语音状态
        voice_status = "可用" if self.voice_manager else "不可用"
        voice_color = (0, 255, 0) if self.voice_manager else (255, 0, 0)
        display = self.text_renderer.put_text(display, f"语音识别: {voice_status}", 
                                            (10, 190), 18, voice_color)
        
        # 显示检测结果
        if product_name:
            display = self.text_renderer.put_text(display, f"检测到: {product_name}", 
                                                (10, 230), 24, (0, 255, 0))
            display = self.text_renderer.put_text(display, f"置信度: {confidence:.1f}%", 
                                                (10, 270), 20, (0, 255, 0))
        else:
            display = self.text_renderer.put_text(display, "未检测到商品", 
                                                (10, 230), 24, (0, 0, 255))
        
        # 显示帮助提示
        display = self.text_renderer.put_text(display, "按 H 显示帮助", 
                                            (10, 310), 16, (200, 200, 200))
        
        return display


def check_dependencies():
    """检查依赖"""
    print("🔧 检查依赖库...")
    
    required = [
        ("opencv-python", "cv2"),
        ("numpy", "numpy"),
        ("pillow", "PIL")
    ]
    
    optional = [
        ("vosk", "vosk", "语音识别"),
        ("pyaudio", "pyaudio", "音频输入"),
        ("mss", "mss", "屏幕捕获"),
        ("pyautogui", "pyautogui", "屏幕捕获备用")
    ]
    
    missing_required = []
    for pkg, import_name in required:
        try:
            __import__(import_name)
            print(f"✅ {pkg} 已安装")
        except ImportError:
            print(f"❌ {pkg} 未安装")
            missing_required.append(pkg)
    
    print("\n📦 可选依赖:")
    for pkg, import_name, desc in optional:
        try:
            __import__(import_name)
            print(f"  ✅ {desc} ({pkg})")
        except ImportError:
            print(f"  ⚠️  {desc} ({pkg}) - 可选")
    
    if missing_required:
        print(f"\n❌ 缺少必要依赖: {', '.join(missing_required)}")
        print(f"安装命令: pip install {' '.join(missing_required)}")
        return False
    
    return True


def download_voice_model_simple():
    """简单语音模型下载指导"""
    model_dir = "data/voice_models"
    model_path = os.path.join(model_dir, "vosk-model-small-cn-0.22")
    
    if os.path.exists(model_path):
        print(f"✅ 语音模型已存在: {model_path}")
        return True
    
    print("\n🗣️  语音模型下载指导:")
    print("="*50)
    print("1. 访问: https://alphacephei.com/vosk/models")
    print("2. 下载: vosk-model-small-cn-0.22.zip")
    print(f"3. 解压到: {model_dir}")
    print("4. 确保目录结构: data/voice_models/vosk-model-small-cn-0.22/")
    print("="*50)
    
    os.makedirs(model_dir, exist_ok=True)
    
    # 检查是否有zip文件
    import glob
    zip_files = glob.glob(os.path.join(model_dir, "*.zip"))
    
    if zip_files:
        print(f"\n📦 找到压缩文件，尝试解压...")
        import zipfile
        
        for zip_file in zip_files:
            if "vosk-model" in zip_file.lower():
                try:
                    with zipfile.ZipFile(zip_file, 'r') as zip_ref:
                        zip_ref.extractall(model_dir)
                    
                    print(f"✅ 解压完成: {zip_file}")
                    
                    # 重命名目录
                    extracted_dirs = [d for d in os.listdir(model_dir) 
                                    if os.path.isdir(os.path.join(model_dir, d)) 
                                    and "vosk-model" in d.lower()]
                    
                    if extracted_dirs:
                        actual_dir = os.path.join(model_dir, extracted_dirs[0])
                        if actual_dir != model_path:
                            if os.path.exists(model_path):
                                import shutil
                                shutil.rmtree(model_path)
                            os.rename(actual_dir, model_path)
                    
                    # 删除zip文件
                    os.remove(zip_file)
                    print("🗑️  已删除压缩文件")
                    
                    return True
                    
                except Exception as e:
                    print(f"❌ 解压失败: {e}")
    
    return False


def main():
    """主函数"""
    print("="*60)
    print("🚀 完整版直播智能助手")
    print("="*60)
    
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='完整版直播助手')
    parser.add_argument('--no-voice', action='store_true', help='禁用语音识别')
    parser.add_argument('--install-deps', action='store_true', help='安装依赖')
    args = parser.parse_args()
    
    # 安装依赖
    if args.install_deps:
        print("📦 安装依赖...")
        os.system("pip install opencv-python numpy pillow")
        os.system("pip install vosk pyaudio mss pyautogui")
    
    # 检查依赖
    if not check_dependencies():
        return
    
    # 检查语音模型
    if not args.no_voice:
        print("\n🔍 检查语音模型...")
        if not download_voice_model_simple():
            print("\n⚠️  语音模型不存在")
            choice = input("是否继续运行? (y/n): ").lower()
            if choice != 'y':
                return
            args.no_voice = True
    
    print()
    
    # 创建助手
    assistant = CompleteAssistant(use_voice=not args.no_voice)
    
    # 初始化
    if not assistant.initialize():
        print("❌ 初始化失败")
        return
    
    print("\n" + "="*60)
    print("🎬 开始运行")
    print("="*60)
    
    # 运行
    assistant.run()
    
    print("\n" + "="*60)
    print("🏁 程序结束")
    print(f"📊 统计:")
    print(f"  • 检测次数: {assistant.detection_count}")
    print(f"  • 模板数量: {len(assistant.product_detector.templates)}")
    print("="*60)


if __name__ == "__main__":
    main()