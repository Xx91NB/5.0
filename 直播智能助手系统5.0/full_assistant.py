# full_assistant.py
"""
完整版直播助手 - 带语音识别和中文显示
支持区域选择、商品识别、语音控制
"""
import os
import sys
import cv2
import numpy as np
import time
import json
import threading
import queue
import logging
from datetime import datetime
from pathlib import Path

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 添加中文支持
def put_chinese_text(img, text, position, font_size=20, color=(255, 255, 255)):
    """在图像上绘制中文文本"""
    try:
        from PIL import Image, ImageDraw, ImageFont
        
        # 将OpenCV图像转换为PIL图像
        pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_img)
        
        # 尝试加载中文字体
        try:
            # 尝试常见的中文字体路径
            font_paths = [
                "C:/Windows/Fonts/simhei.ttf",  # Windows 黑体
                "C:/Windows/Fonts/msyh.ttc",    # Windows 微软雅黑
                "C:/Windows/Fonts/simsun.ttc",  # Windows 宋体
                "/System/Library/Fonts/PingFang.ttc",  # Mac
                "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"  # Linux
            ]
            
            font = None
            for font_path in font_paths:
                if os.path.exists(font_path):
                    font = ImageFont.truetype(font_path, font_size)
                    break
            
            if font is None:
                # 如果没有找到中文字体，使用默认字体
                font = ImageFont.load_default()
                logger.warning("未找到中文字体，使用默认字体")
        except:
            font = ImageFont.load_default()
        
        # 绘制文本
        draw.text(position, text, font=font, fill=color)
        
        # 转换回OpenCV图像
        return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    
    except ImportError:
        # 如果PIL不可用，使用OpenCV的英文显示
        cv2.putText(img, text, position, cv2.FONT_HERSHEY_SIMPLEX, 
                   font_size/30, color, 2)
        return img
    except Exception as e:
        logger.error(f"绘制中文失败: {e}")
        cv2.putText(img, text, position, cv2.FONT_HERSHEY_SIMPLEX, 
                   font_size/30, color, 2)
        return img


class VoiceRecognizer:
    """语音识别器 - 使用Vosk离线识别"""
    
    def __init__(self, model_path="data/voice_models/vosk-model-small-cn-0.22"):
        self.model_path = model_path
        self.command_queue = queue.Queue()
        self.is_listening = False
        self.recognizer = None
        self.stream = None
        self.audio = None
        
        # 语音命令映射
        self.commands = {
            "识别商品": "detect_product",
            "开始识别": "start_detection",
            "停止识别": "stop_detection",
            "拍照截图": "capture_screen",
            "保存截图": "capture_screen",
            "添加模板": "add_template",
            "停止": "stop",
            "退出": "quit",
            "重新选择区域": "reselect_region",
            "切换模式": "toggle_mode"
        }
    
    def init_model(self):
        """初始化语音识别模型"""
        try:
            # 检查模型路径
            if not os.path.exists(self.model_path):
                logger.error(f"语音模型不存在: {self.model_path}")
                
                # 尝试下载模型
                print("🗣️  语音模型不存在，请下载中文语音模型:")
                print("下载地址: https://alphacephei.com/vosk/models")
                print("选择: vosk-model-small-cn-0.22.zip")
                print("解压到: data/voice_models/vosk-model-small-cn-0.22")
                return False
            
            # 导入Vosk
            try:
                from vosk import Model, KaldiRecognizer
                import pyaudio
            except ImportError:
                print("❌ 请先安装语音识别依赖:")
                print("pip install vosk pyaudio")
                return False
            
            # 加载模型
            model = Model(self.model_path)
            self.recognizer = KaldiRecognizer(model, 16000)
            
            # 初始化音频输入
            self.audio = pyaudio.PyAudio()
            self.stream = self.audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=8192,
                stream_callback=self._audio_callback
            )
            
            print("✅ 语音识别模型加载成功")
            return True
            
        except Exception as e:
            logger.error(f"语音识别初始化失败: {e}")
            print(f"❌ 语音识别初始化失败: {e}")
            return False
    
    def _audio_callback(self, in_data, frame_count, time_info, status):
        """音频回调函数"""
        if self.is_listening and self.recognizer:
            if self.recognizer.AcceptWaveform(in_data):
                result = self.recognizer.Result()
                try:
                    import json
                    text = json.loads(result).get("text", "")
                    if text:
                        print(f"🗣️  识别到语音: {text}")
                        self._process_speech(text)
                except:
                    pass
        return (None, pyaudio.paContinue)
    
    def _process_speech(self, text):
        """处理语音文本"""
        # 查找匹配的命令
        for speech_cmd, action in self.commands.items():
            if speech_cmd in text:
                self.command_queue.put(action)
                print(f"✅ 执行语音命令: {speech_cmd}")
                return
    
    def start_listening(self):
        """开始语音监听"""
        if self.recognizer and self.stream:
            self.is_listening = True
            self.stream.start_stream()
            print("🎤 开始语音监听...")
            print("支持的语音命令:")
            for cmd in self.commands.keys():
                print(f"  • {cmd}")
    
    def stop_listening(self):
        """停止语音监听"""
        self.is_listening = False
        if self.stream:
            self.stream.stop_stream()
        print("⏸️  停止语音监听")
    
    def get_command(self):
        """获取语音命令"""
        try:
            return self.command_queue.get_nowait()
        except queue.Empty:
            return None
    
    def cleanup(self):
        """清理资源"""
        self.stop_listening()
        if self.stream:
            self.stream.close()
        if self.audio:
            self.audio.terminate()


class ScreenCapturer:
    """屏幕捕获器"""
    
    def __init__(self):
        self.capture_method = None
        self._init_capturer()
    
    def _init_capturer(self):
        """初始化捕获器"""
        try:
            import mss
            self.capture_method = 'mss'
            self.sct = mss.mss()
        except ImportError:
            try:
                import pyautogui
                self.capture_method = 'pyautogui'
            except ImportError:
                from PIL import ImageGrab
                self.capture_method = 'pil'
    
    def capture_full_screen(self):
        """捕获全屏"""
        try:
            if self.capture_method == 'mss':
                with self.sct as sct:
                    monitor = sct.monitors[1]
                    screenshot = sct.grab(monitor)
                    img = np.array(screenshot)
                    if img.shape[2] == 4:
                        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                    return img
            elif self.capture_method == 'pyautogui':
                import pyautogui
                screenshot = pyautogui.screenshot()
                return cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            else:
                from PIL import ImageGrab
                screenshot = ImageGrab.grab()
                return cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        except Exception as e:
            logger.error(f"屏幕捕获失败: {e}")
            return None
    
    def capture_region(self, region):
        """捕获指定区域"""
        x, y, w, h = region
        try:
            if self.capture_method == 'mss':
                with self.sct as sct:
                    monitor = {"left": x, "top": y, "width": w, "height": h}
                    screenshot = sct.grab(monitor)
                    img = np.array(screenshot)
                    if img.shape[2] == 4:
                        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                    return img
            else:
                # 备用方法：先截全屏再裁剪
                full_img = self.capture_full_screen()
                return full_img[y:y+h, x:x+w]
        except Exception as e:
            logger.error(f"区域捕获失败: {e}")
            return None


class ProductDetector:
    """商品检测器"""
    
    def __init__(self, templates_dir="data/images_material"):
        self.templates_dir = templates_dir
        self.templates = []
        self.template_names = []
        self.template_features = []
        
        # 使用SIFT或ORB
        try:
            self.detector = cv2.SIFT_create()
            self.matcher = cv2.BFMatcher(cv2.NORM_L2, crossCheck=True)
            logger.info("使用SIFT检测器")
        except:
            self.detector = cv2.ORB_create(nfeatures=1000)
            self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            logger.info("使用ORB检测器")
    
    def load_templates(self):
        """加载模板"""
        if not os.path.exists(self.templates_dir):
            os.makedirs(self.templates_dir, exist_ok=True)
            return False
        
        import glob
        image_files = []
        for ext in ['*.jpg', '*.jpeg', '*.png', '*.bmp']:
            image_files.extend(glob.glob(os.path.join(self.templates_dir, ext)))
        
        if not image_files:
            print("📁 模板目录为空，请添加商品图片")
            return False
        
        loaded_count = 0
        for img_path in image_files:
            filename = os.path.basename(img_path)
            img = cv2.imread(img_path)
            if img is not None:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                keypoints, descriptors = self.detector.detectAndCompute(gray, None)
                
                if descriptors is not None:
                    self.templates.append(img)
                    self.template_names.append(filename)
                    self.template_features.append(descriptors)
                    loaded_count += 1
        
        print(f"✅ 加载了 {loaded_count} 个商品模板")
        return loaded_count > 0
    
    def detect_product(self, frame):
        """检测商品"""
        if not self.template_features:
            return None, 0
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        keypoints, descriptors = self.detector.detectAndCompute(gray, None)
        
        if descriptors is None:
            return None, 0
        
        best_score = 0
        best_idx = -1
        
        for idx, template_desc in enumerate(self.template_features):
            try:
                matches = self.matcher.match(descriptors, template_desc)
                if matches:
                    matches = sorted(matches, key=lambda x: x.distance)
                    good_matches = matches[:min(20, len(matches))]
                    avg_distance = np.mean([m.distance for m in good_matches])
                    score = max(0, 100 - avg_distance * 0.5)
                    
                    if score > best_score:
                        best_score = score
                        best_idx = idx
            except:
                continue
        
        if best_idx >= 0 and best_score > 30:
            product_name = self.template_names[best_idx]
            if '.' in product_name:
                product_name = product_name.split('.')[0]
            return product_name, best_score
        return None, best_score


class InteractiveRegionSelector:
    """交互式区域选择器"""
    
    def __init__(self):
        self.drawing = False
        self.start_x = self.start_y = -1
        self.end_x = self.end_y = -1
        self.region = None
    
    def mouse_callback(self, event, x, y, flags, param):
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
            
            x1, y1 = min(self.start_x, self.end_x), min(self.start_y, self.end_y)
            x2, y2 = max(self.start_x, self.end_x), max(self.start_y, self.end_y)
            
            if abs(x2 - x1) > 10 and abs(y2 - y1) > 10:
                self.region = (x1, y1, x2 - x1, y2 - y1)
    
    def select_region(self):
        """选择区域"""
        capturer = ScreenCapturer()
        screen = capturer.capture_full_screen()
        
        if screen is None:
            print("❌ 无法捕获屏幕")
            return None
        
        cv2.namedWindow("选择识别区域", cv2.WINDOW_NORMAL)
        cv2.setMouseCallback("选择识别区域", self.mouse_callback)
        
        print("\n" + "="*60)
        print("🖱️  区域选择说明:")
        print("  1. 用鼠标左键拖拽选择区域")
        print("  2. 按 ENTER 键确认")
        print("  3. 按 ESC 键取消")
        print("="*60)
        
        while True:
            display = screen.copy()
            
            # 绘制当前选择
            if self.drawing:
                cv2.rectangle(display, (self.start_x, self.start_y), 
                            (self.end_x, self.end_y), (0, 255, 0), 2)
            elif self.region:
                x, y, w, h = self.region
                cv2.rectangle(display, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            # 添加说明文字
            display = put_chinese_text(display, "拖拽选择区域，按ENTER确认", (50, 50), 24, (255, 255, 255))
            
            cv2.imshow("选择识别区域", display)
            key = cv2.waitKey(1) & 0xFF
            
            if key == 13:  # ENTER
                if self.region:
                    break
            elif key == 27:  # ESC
                self.region = None
                break
        
        cv2.destroyAllWindows()
        return self.region


class FullAssistant:
    """完整助手"""
    
    def __init__(self):
        self.screen_capturer = ScreenCapturer()
        self.product_detector = ProductDetector()
        self.voice_recognizer = VoiceRecognizer()
        self.region_selector = InteractiveRegionSelector()
        
        self.current_region = None
        self.running = False
        self.auto_detect = True
        self.detection_count = 0
        
        # 创建目录
        os.makedirs("data/images_material", exist_ok=True)
        os.makedirs("outputs/screenshots", exist_ok=True)
        os.makedirs("outputs/products", exist_ok=True)
        os.makedirs("data/voice_models", exist_ok=True)
    
    def initialize(self):
        """初始化系统"""
        print("🔄 初始化系统...")
        
        # 加载商品模板
        print("📦 加载商品模板...")
        self.product_detector.load_templates()
        
        # 初始化语音识别
        print("🎤 初始化语音识别...")
        if self.voice_recognizer.init_model():
            self.voice_recognizer.start_listening()
        else:
            print("⚠️  语音识别不可用，将仅使用键盘控制")
        
        # 选择区域
        print("🖱️  选择识别区域...")
        self.current_region = self.region_selector.select_region()
        
        if not self.current_region:
            print("⚠️  未选择区域，将使用全屏")
            screen = self.screen_capturer.capture_full_screen()
            if screen is not None:
                self.current_region = (0, 0, screen.shape[1], screen.shape[0])
        
        return self.current_region is not None
    
    def run(self):
        """运行主循环"""
        print("\n" + "="*60)
        print("🎮 控制命令:")
        print("  • 键盘:")
        print("    Q/ESC - 退出")
        print("    S - 保存截图")
        print("    D - 手动识别")
        print("    A - 添加模板")
        print("    C - 切换自动检测")
        print("    R - 重新选择区域")
        print("  • 语音:")
        print("    识别商品/开始识别/停止识别")
        print("    拍照截图/保存截图")
        print("    添加模板/停止/退出")
        print("="*60)
        
        self.running = True
        last_detect_time = 0
        
        try:
            while self.running:
                # 捕获当前区域
                frame = self.screen_capturer.capture_region(self.current_region)
                if frame is None:
                    time.sleep(0.1)
                    continue
                
                current_time = time.time()
                
                # 处理语音命令
                voice_cmd = self.voice_recognizer.get_command()
                if voice_cmd:
                    self._handle_voice_command(voice_cmd, frame)
                
                # 自动检测
                detected_product = None
                confidence = 0
                
                if self.auto_detect and (current_time - last_detect_time > 2):
                    detected_product, confidence = self.product_detector.detect_product(frame)
                    last_detect_time = current_time
                    
                    if detected_product:
                        self.detection_count += 1
                        print(f"✅ 自动检测: {detected_product} ({confidence:.1f}%)")
                        self._save_product_detection(frame, detected_product, confidence)
                
                # 显示图像
                display_frame = self._create_display_frame(frame, detected_product, confidence)
                
                # 显示窗口
                cv2.imshow('完整直播助手 - 带语音识别', display_frame)
                
                # 处理键盘
                key = cv2.waitKey(1) & 0xFF
                if key == 27 or key == ord('q'):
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
                    print(f"🔄 自动检测: {status}")
                elif key == ord('r'):
                    self._reselect_region()
        
        except KeyboardInterrupt:
            print("\n⏹️ 用户中断")
        finally:
            self.voice_recognizer.cleanup()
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
        elif command == "capture_screen":
            self._save_screenshot(frame, None)
        elif command == "add_template":
            self._add_template(frame)
        elif command == "stop" or command == "quit":
            print("🎤 语音命令: 退出程序")
            self.running = False
        elif command == "reselect_region":
            self._reselect_region()
    
    def _manual_detect(self, frame):
        """手动检测"""
        product_name, confidence = self.product_detector.detect_product(frame)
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
        """保存检测结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"outputs/products/{product_name}_{timestamp}_{confidence:.0f}.jpg"
        
        annotated = frame.copy()
        annotated = put_chinese_text(annotated, f"商品: {product_name}", (20, 40), 24, (0, 255, 0))
        annotated = put_chinese_text(annotated, f"置信度: {confidence:.1f}%", (20, 80), 20, (0, 255, 0))
        
        cv2.imwrite(filename, annotated)
        print(f"💾 检测结果已保存: {filename}")
    
    def _reselect_region(self):
        """重新选择区域"""
        print("🔄 重新选择区域...")
        cv2.destroyAllWindows()
        self.current_region = self.region_selector.select_region()
    
    def _create_display_frame(self, frame, product_name, confidence):
        """创建显示帧"""
        display = frame.copy()
        height, width = frame.shape[:2]
        
        # 显示区域信息
        display = put_chinese_text(display, f"区域大小: {width}x{height}", (10, 30), 20, (255, 255, 0))
        
        # 显示模板数量
        template_count = len(self.product_detector.templates)
        display = put_chinese_text(display, f"商品模板: {template_count}", (10, 60), 20, (255, 255, 0))
        
        # 显示检测次数
        display = put_chinese_text(display, f"检测次数: {self.detection_count}", (10, 90), 20, (255, 255, 0))
        
        # 显示自动检测状态
        auto_status = "开启" if self.auto_detect else "关闭"
        auto_color = (0, 255, 0) if self.auto_detect else (0, 0, 255)
        display = put_chinese_text(display, f"自动检测: {auto_status}", (10, 120), 20, auto_color)
        
        # 显示语音状态
        voice_status = "可用" if self.voice_recognizer.recognizer else "不可用"
        voice_color = (0, 255, 0) if self.voice_recognizer.recognizer else (255, 0, 0)
        display = put_chinese_text(display, f"语音识别: {voice_status}", (10, 150), 20, voice_color)
        
        # 显示检测结果
        if product_name:
            display = put_chinese_text(display, f"检测到: {product_name}", (10, 190), 24, (0, 255, 0))
            display = put_chinese_text(display, f"置信度: {confidence:.1f}%", (10, 230), 22, (0, 255, 0))
        else:
            display = put_chinese_text(display, "未检测到商品", (10, 190), 24, (0, 0, 255))
        
        # 显示帮助
        display = put_chinese_text(display, "按 H 显示帮助", (10, 270), 18, (200, 200, 200))
        
        return display


def print_banner():
    """打印横幅"""
    banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║         🚀 完整直播助手系统 v4.0                          ║
    ║      Complete Live Assistant System                      ║
    ╚══════════════════════════════════════════════════════════╝
    
    ✨ 核心功能：
    • 🖱️  鼠标交互选择识别区域
    • 🎤 离线语音识别控制
    • 🛍️  商品识别与模板管理
    • 📸 自动截图保存
    • 🇨🇳 完整中文支持
    
    🎯 使用前准备：
    1. 语音模型: data/voice_models/vosk-model-small-cn-0.22
    2. 商品图片: data/images_material/
    3. 中文字体: 系统自动检测
    
    """
    print(banner)


def main():
    """主函数"""
    print_banner()
    
    # 检查依赖
    print("🔧 检查依赖库...")
    try:
        import mss
        print("✅ mss 已安装")
    except ImportError:
        print("❌ mss 未安装，正在安装...")
        os.system("pip install mss")
    
    try:
        from PIL import Image
        print("✅ Pillow 已安装")
    except ImportError:
        print("❌ Pillow 未安装，正在安装...")
        os.system("pip install pillow")
    
    # 检查语音模型
    model_path = "data/voice_models/vosk-model-small-cn-0.22"
    if not os.path.exists(model_path):
        print("\n⚠️  语音模型未找到:")
        print(f"请下载中文语音模型到: {model_path}")
        print("下载地址: https://alphacephei.com/vosk/models")
        print("选择: vosk-model-small-cn-0.22.zip")
        print("\n是否继续运行？(y/n): ", end="")
        if input().lower() != 'y':
            return
    
    # 创建助手
    assistant = FullAssistant()
    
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
    print("📊 统计:")
    print(f"  • 检测次数: {assistant.detection_count}")
    print(f"  • 模板数量: {len(assistant.product_detector.templates)}")
    print("="*60)


if __name__ == "__main__":
    main()