# desktop_assistant.py
"""
桌面直播助手系统 - 捕获桌面屏幕和音频
用于识别桌面播放的商品视频和语音命令
"""
import os
import sys
import cv2
import numpy as np
import time
import logging
from datetime import datetime
import threading
import queue
import argparse
from typing import Optional, Tuple

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ScreenCapturer:
    """屏幕捕获器 - 捕获桌面画面"""
    
    def __init__(self, region: Optional[Tuple[int, int, int, int]] = None):
        """
        初始化屏幕捕获器
        region: (left, top, width, height)，如果为None则捕获整个屏幕
        """
        self.region = region
        self.capture_method = None
        self._init_capturer()
        
    def _init_capturer(self):
        """初始化屏幕捕获方法"""
        try:
            # 尝试使用 mss（推荐，速度快）
            import mss
            self.capture_method = 'mss'
            self.sct = mss.mss()
            logger.info("使用 mss 进行屏幕捕获")
        except ImportError:
            try:
                # 尝试使用 pyautogui
                import pyautogui
                self.capture_method = 'pyautogui'
                logger.info("使用 pyautogui 进行屏幕捕获")
            except ImportError:
                # 最后使用 PIL
                try:
                    from PIL import ImageGrab
                    self.capture_method = 'pil'
                    logger.info("使用 PIL 进行屏幕捕获")
                except ImportError:
                    logger.error("没有找到屏幕捕获库，请安装：pip install mss pyautogui pillow")
                    raise
    
    def capture(self) -> Optional[np.ndarray]:
        """捕获屏幕"""
        try:
            if self.capture_method == 'mss':
                return self._capture_mss()
            elif self.capture_method == 'pyautogui':
                return self._capture_pyautogui()
            elif self.capture_method == 'pil':
                return self._capture_pil()
        except Exception as e:
            logger.error(f"屏幕捕获失败: {e}")
            return None
    
    def _capture_mss(self) -> np.ndarray:
        """使用 mss 捕获屏幕"""
        import mss.tools
        
        if self.region:
            monitor = {
                "left": self.region[0],
                "top": self.region[1],
                "width": self.region[2],
                "height": self.region[3]
            }
        else:
            # 获取主显示器
            monitor = self.sct.monitors[1]  # 0是所有显示器，1是主显示器
        
        screenshot = self.sct.grab(monitor)
        img = np.array(screenshot)
        
        # 将BGRA转换为BGR（去掉alpha通道）
        if img.shape[2] == 4:
            img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        
        return img
    
    def _capture_pyautogui(self) -> np.ndarray:
        """使用 pyautogui 捕获屏幕"""
        import pyautogui
        
        if self.region:
            screenshot = pyautogui.screenshot(region=self.region)
        else:
            screenshot = pyautogui.screenshot()
        
        img = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        return img
    
    def _capture_pil(self) -> np.ndarray:
        """使用 PIL 捕获屏幕"""
        from PIL import ImageGrab
        
        if self.region:
            screenshot = ImageGrab.grab(bbox=self.region)
        else:
            screenshot = ImageGrab.grab()
        
        img = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        return img


class AudioRecorder:
    """音频录制器 - 捕获系统音频或麦克风"""
    
    def __init__(self, sample_rate=16000, channels=1, device=None):
        """
        初始化音频录制器
        device: 音频设备索引，None为默认设备
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.device = device
        self.stream = None
        self.is_recording = False
        self.audio_queue = queue.Queue()
        
    def start_recording(self):
        """开始录制音频"""
        try:
            import pyaudio
            
            p = pyaudio.PyAudio()
            
            # 获取设备信息
            device_info = None
            if self.device is not None:
                try:
                    device_info = p.get_device_info_by_index(self.device)
                    print(f"使用音频设备: {device_info['name']}")
                except:
                    print(f"无法使用设备 {self.device}，使用默认设备")
            
            # 打开音频流
            self.stream = p.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=self.device,
                frames_per_buffer=1024,
                stream_callback=self._audio_callback
            )
            
            self.is_recording = True
            self.stream.start_stream()
            logger.info("音频录制已开始")
            
        except Exception as e:
            logger.error(f"音频录制初始化失败: {e}")
            print(f"❌ 音频录制失败: {e}")
            print("建议：检查音频设备或使用 --no-audio 参数")
    
    def _audio_callback(self, in_data, frame_count, time_info, status):
        """音频回调函数"""
        if self.is_recording:
            self.audio_queue.put(in_data)
        return (None, pyaudio.paContinue)
    
    def get_audio_chunk(self, timeout=0.1):
        """获取音频数据块"""
        try:
            return self.audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def stop_recording(self):
        """停止录制音频"""
        if self.stream:
            self.is_recording = False
            self.stream.stop_stream()
            self.stream.close()
            logger.info("音频录制已停止")


class VoiceCommandRecognizer:
    """语音命令识别器"""
    
    def __init__(self, model_path=None):
        """
        初始化语音识别器
        model_path: Vosk模型路径
        """
        self.model = None
        self.recognizer = None
        self.commands = {
            "识别商品": "detect_product",
            "拍照截图": "capture_screen",
            "停止": "stop",
            "添加模板": "add_template",
            "下一个": "next",
            "上一个": "previous"
        }
        
        if model_path and os.path.exists(model_path):
            self._init_vosk(model_path)
        else:
            logger.warning("未加载Vosk模型，语音识别不可用")
    
    def _init_vosk(self, model_path):
        """初始化Vosk模型"""
        try:
            import vosk
            from vosk import Model, KaldiRecognizer
            
            if not os.path.exists(model_path):
                logger.error(f"Vosk模型不存在: {model_path}")
                return
            
            self.model = Model(model_path)
            self.recognizer = KaldiRecognizer(self.model, 16000)
            logger.info(f"Vosk模型加载成功: {model_path}")
            
        except ImportError:
            logger.warning("未安装Vosk，语音识别不可用")
        except Exception as e:
            logger.error(f"Vosk初始化失败: {e}")
    
    def recognize(self, audio_data):
        """识别语音命令"""
        if not self.recognizer or audio_data is None:
            return None
        
        try:
            if self.recognizer.AcceptWaveform(audio_data):
                result = self.recognizer.Result()
                import json
                result_json = json.loads(result)
                text = result_json.get("text", "")
                
                if text:
                    logger.info(f"语音识别: {text}")
                    
                    # 查找匹配的命令
                    for cmd in self.commands:
                        if cmd in text:
                            return self.commands[cmd]
            
            return None
        except Exception as e:
            logger.error(f"语音识别失败: {e}")
            return None


class ProductDetector:
    """商品检测器 - 基于ORB特征匹配"""
    
    def __init__(self, templates_dir="data/images_material"):
        self.templates_dir = templates_dir
        self.templates = []
        self.template_names = []
        self.template_features = []
        
        # 初始化ORB检测器
        self.detector = cv2.ORB_create(nfeatures=1000)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        
        logger.info("商品检测器初始化完成")
    
    def load_templates(self):
        """加载商品模板"""
        if not os.path.exists(self.templates_dir):
            logger.error(f"模板目录不存在: {self.templates_dir}")
            os.makedirs(self.templates_dir, exist_ok=True)
            return False
        
        import glob
        
        # 查找所有图片文件
        image_extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp']
        image_files = []
        
        for ext in image_extensions:
            image_files.extend(glob.glob(os.path.join(self.templates_dir, ext)))
        
        logger.info(f"找到 {len(image_files)} 个图片文件")
        
        # 加载模板
        loaded_count = 0
        for image_path in image_files:
            filename = os.path.basename(image_path)
            
            img = cv2.imread(image_path)
            if img is None:
                continue
            
            # 提取特征
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            keypoints, descriptors = self.detector.detectAndCompute(gray, None)
            
            if descriptors is not None and len(descriptors) > 10:
                self.templates.append(img)
                self.template_names.append(filename)
                self.template_features.append(descriptors)
                loaded_count += 1
        
        logger.info(f"成功加载 {loaded_count} 个商品模板")
        return loaded_count > 0
    
    def detect_product(self, frame):
        """检测商品"""
        if not self.template_features:
            return None, 0
        
        # 转换为灰度图
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 提取特征
        keypoints, descriptors = self.detector.detectAndCompute(gray, None)
        
        if descriptors is None or len(descriptors) < 10:
            return None, 0
        
        best_match_idx = -1
        best_match_score = 0
        
        # 与每个模板匹配
        for idx, template_descriptors in enumerate(self.template_features):
            try:
                matches = self.matcher.match(descriptors, template_descriptors)
                
                if matches and len(matches) > 5:
                    matches = sorted(matches, key=lambda x: x.distance)
                    good_matches = matches[:min(10, len(matches))]
                    
                    avg_distance = np.mean([m.distance for m in good_matches])
                    score = max(0, 100 - avg_distance * 0.5)
                    
                    if score > best_match_score:
                        best_match_score = score
                        best_match_idx = idx
            except Exception as e:
                logger.error(f"匹配模板 {idx} 时出错: {e}")
                continue
        
        # 返回结果
        if best_match_idx >= 0 and best_match_score > 25:
            product_name = self.template_names[best_match_idx]
            if '.' in product_name:
                product_name = product_name.split('.')[0]
            return product_name, best_match_score
        else:
            return None, best_match_score


class DesktopAssistant:
    """桌面助手主类"""
    
    def __init__(self, screen_region=None, use_audio=True, audio_device=None):
        self.screen_capturer = ScreenCapturer(screen_region)
        self.use_audio = use_audio
        
        if use_audio:
            self.audio_recorder = AudioRecorder(device=audio_device)
            self.voice_recognizer = VoiceCommandRecognizer(
                model_path="data/voice_models/vosk-model-small-cn-0.22"
            )
        else:
            self.audio_recorder = None
            self.voice_recognizer = None
        
        self.product_detector = ProductDetector()
        self.running = False
        self.detection_count = 0
        
    def initialize(self):
        """初始化系统"""
        print("🔄 初始化桌面助手系统...")
        
        # 创建必要的目录
        os.makedirs("data/images_material", exist_ok=True)
        os.makedirs("outputs/screenshots", exist_ok=True)
        os.makedirs("outputs/products", exist_ok=True)
        
        # 加载商品模板
        print("📦 加载商品模板...")
        if not self.product_detector.load_templates():
            print("⚠️  没有商品模板，系统将以预览模式运行")
            print("   请将商品图片放入 data/images_material/ 目录")
        
        # 开始音频录制
        if self.use_audio and self.audio_recorder:
            print("🎤 初始化音频录制...")
            self.audio_recorder.start_recording()
        
        return True
    
    def save_screenshot(self, frame, product_name=None):
        """保存截图"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if product_name:
            filename = f"outputs/screenshots/{product_name}_{timestamp}.jpg"
        else:
            filename = f"outputs/screenshots/desktop_{timestamp}.jpg"
        
        cv2.imwrite(filename, frame)
        logger.info(f"截图已保存: {filename}")
        return filename
    
    def save_product_detection(self, frame, product_name, confidence):
        """保存商品检测结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"outputs/products/{product_name}_{timestamp}_{confidence:.0f}.jpg"
        
        # 添加标注
        annotated = frame.copy()
        cv2.putText(annotated, f"商品: {product_name}", (20, 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(annotated, f"置信度: {confidence:.1f}%", (20, 80),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(annotated, f"时间: {timestamp}", (20, 120),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 1)
        
        cv2.imwrite(filename, annotated)
        logger.info(f"商品检测结果已保存: {filename}")
        return filename
    
    def add_current_as_template(self, frame):
        """添加当前画面为模板"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/images_material/desktop_template_{timestamp}.jpg"
        
        cv2.imwrite(filename, frame)
        print(f"📦 已添加新模板: {filename}")
        
        # 重新加载模板
        self.product_detector.load_templates()
        return filename
    
    def run(self):
        """运行桌面助手"""
        print("🖥️  开始捕获桌面...")
        print("\n" + "="*60)
        print("🎮 控制命令:")
        print("  • 按 'q' 或 ESC 键退出")
        print("  • 按 's' 键保存截图")
        print("  • 按 'd' 键手动识别商品")
        print("  • 按 'a' 键添加当前画面为商品模板")
        print("  • 按 'c' 键切换自动检测模式")
        print("  • 语音命令: '识别商品', '拍照截图', '停止', '添加模板'")
        print("="*60 + "\n")
        
        self.running = True
        auto_detect = True
        last_auto_detect_time = 0
        auto_detect_interval = 3  # 自动检测间隔（秒）
        
        try:
            while self.running:
                # 捕获桌面
                frame = self.screen_capturer.capture()
                if frame is None:
                    print("❌ 无法捕获桌面")
                    time.sleep(0.1)
                    continue
                
                current_time = time.time()
                
                # 处理音频（如果有）
                voice_command = None
                if self.use_audio and self.audio_recorder:
                    audio_data = self.audio_recorder.get_audio_chunk(timeout=0.01)
                    if audio_data and self.voice_recognizer:
                        voice_command = self.voice_recognizer.recognize(audio_data)
                
                # 处理语音命令
                if voice_command:
                    print(f"🎤 语音命令: {voice_command}")
                    
                    if voice_command == "detect_product":
                        product_name, confidence = self.product_detector.detect_product(frame)
                        if product_name:
                            print(f"✅ 语音触发检测: {product_name} ({confidence:.1f}%)")
                            self.save_product_detection(frame, product_name, confidence)
                    
                    elif voice_command == "capture_screen":
                        self.save_screenshot(frame)
                        print("📸 语音触发截图")
                    
                    elif voice_command == "stop":
                        print("🛑 语音触发停止")
                        break
                    
                    elif voice_command == "add_template":
                        self.add_current_as_template(frame)
                
                # 自动检测
                detected_product = None
                confidence = 0
                
                if auto_detect and (current_time - last_auto_detect_time > auto_detect_interval):
                    detected_product, confidence = self.product_detector.detect_product(frame)
                    last_auto_detect_time = current_time
                    
                    if detected_product:
                        self.detection_count += 1
                        print(f"✅ 自动检测: {detected_product} ({confidence:.1f}%)")
                        self.save_product_detection(frame, detected_product, confidence)
                
                # 在画面上显示信息
                display_frame = frame.copy()
                
                # 显示系统状态
                cv2.putText(display_frame, "桌面直播助手", (20, 40),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                
                # 显示模板数量
                template_count = len(self.product_detector.templates)
                cv2.putText(display_frame, f"模板: {template_count}", (20, 80),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                
                # 显示检测次数
                cv2.putText(display_frame, f"检测: {self.detection_count}", (20, 110),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                
                # 显示自动检测状态
                auto_status = "ON" if auto_detect else "OFF"
                auto_color = (0, 255, 0) if auto_detect else (0, 0, 255)
                cv2.putText(display_frame, f"自动检测: {auto_status}", (20, 140),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, auto_color, 2)
                
                # 显示音频状态
                audio_status = "ON" if self.use_audio else "OFF"
                audio_color = (0, 255, 0) if self.use_audio else (0, 0, 255)
                cv2.putText(display_frame, f"音频: {audio_status}", (20, 170),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, audio_color, 2)
                
                # 如果检测到商品，显示结果
                if detected_product:
                    cv2.putText(display_frame, f"商品: {detected_product}", (20, 210),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.putText(display_frame, f"置信度: {confidence:.1f}%", (20, 250),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                else:
                    cv2.putText(display_frame, "未检测到商品", (20, 210),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                
                # 显示帮助
                cv2.putText(display_frame, "按 'H' 显示帮助", (20, 290),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
                
                # 显示分辨率
                height, width = frame.shape[:2]
                cv2.putText(display_frame, f"分辨率: {width}x{height}", (20, 320),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
                
                # 显示窗口
                cv2.imshow('桌面直播助手 - 按 H 查看帮助', display_frame)
                
                # 处理按键
                key = cv2.waitKey(1) & 0xFF
                
                if key == 27 or key == ord('q'):  # ESC 或 Q
                    print("⏹️ 用户退出")
                    break
                elif key == ord('s'):  # 保存截图
                    filename = self.save_screenshot(frame, detected_product)
                    print(f"📸 截图已保存: {filename}")
                elif key == ord('d'):  # 手动检测
                    product_name, confidence = self.product_detector.detect_product(frame)
                    if product_name:
                        print(f"🎯 手动检测: {product_name} ({confidence:.1f}%)")
                        self.save_product_detection(frame, product_name, confidence)
                    else:
                        print("🔍 手动检测: 未检测到商品")
                elif key == ord('a'):  # 添加模板
                    filename = self.add_current_as_template(frame)
                    print(f"📦 已添加新模板: {filename}")
                elif key == ord('c'):  # 切换自动检测
                    auto_detect = not auto_detect
                    status = "开启" if auto_detect else "关闭"
                    print(f"🔄 自动检测: {status}")
                elif key == ord('h'):  # 显示帮助
                    print("\n" + "="*60)
                    print("🎮 控制命令:")
                    print("  • 按 'q' 或 ESC 键退出")
                    print("  • 按 's' 键保存截图")
                    print("  • 按 'd' 键手动识别商品")
                    print("  • 按 'a' 键添加当前画面为商品模板")
                    print("  • 按 'c' 键切换自动检测模式")
                    print("  • 语音命令: '识别商品', '拍照截图', '停止', '添加模板'")
                    print("="*60 + "\n")
        
        except KeyboardInterrupt:
            print("\n⏹️ 用户中断")
        except Exception as e:
            logger.error(f"运行错误: {e}")
            print(f"❌ 运行错误: {e}")
        finally:
            self.running = False
            if self.use_audio and self.audio_recorder:
                self.audio_recorder.stop_recording()
            cv2.destroyAllWindows()
            print("✅ 桌面助手结束")


def print_banner():
    """打印横幅"""
    banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║         🚀 桌面直播助手系统 v3.0                          ║
    ║      Desktop Live Assistant System                      ║
    ╚══════════════════════════════════════════════════════════╝
    
    ✨ 核心功能：
    • 🖥️  桌面屏幕捕获（识别播放的商品视频）
    • 🎤 音频捕获与语音命令识别
    • 🛍️  商品模板管理与识别
    • 📸 自动/手动截图保存
    
    🎯 使用场景：
    • 识别桌面播放的商品介绍视频
    • 通过语音控制商品识别
    • 自动保存商品截图和检测结果
    
    """
    print(banner)


def list_audio_devices():
    """列出音频设备"""
    try:
        import pyaudio
        p = pyaudio.PyAudio()
        
        print("🎧 可用音频设备:")
        for i in range(p.get_device_count()):
            info = p.get_device_info_by_index(i)
            print(f"  [{i}] {info['name']} (输入: {info['maxInputChannels']} 通道)")
        
        p.terminate()
    except Exception as e:
        print(f"无法获取音频设备列表: {e}")


def main():
    """主函数"""
    print_banner()
    
    parser = argparse.ArgumentParser(description='桌面直播助手系统')
    parser.add_argument('--region', type=str, help='捕获区域: left,top,width,height')
    parser.add_argument('--no-audio', action='store_true', help='禁用音频')
    parser.add_argument('--audio-device', type=int, help='音频设备索引')
    parser.add_argument('--list-audio', action='store_true', help='列出音频设备')
    args = parser.parse_args()
    
    if args.list_audio:
        list_audio_devices()
        return
    
    # 解析捕获区域
    screen_region = None
    if args.region:
        try:
            left, top, width, height = map(int, args.region.split(','))
            screen_region = (left, top, width, height)
            print(f"🖥️  捕获区域: {screen_region}")
        except:
            print("❌ 区域格式错误，请使用: left,top,width,height")
            return
    
    print(f"🎤 音频: {'禁用' if args.no_audio else '启用'}")
    if args.audio_device is not None:
        print(f"🎧 音频设备: {args.audio_device}")
    
    # 安装必要的库
    print("\n🔧 检查依赖库...")
    try:
        import mss
        print("✅ mss 已安装")
    except ImportError:
        print("❌ mss 未安装，尝试安装...")
        os.system("pip install mss")
    
    if not args.no_audio:
        try:
            import pyaudio
            print("✅ pyaudio 已安装")
        except ImportError:
            print("❌ pyaudio 未安装，尝试安装...")
            os.system("pip install pyaudio")
    
    print()
    
    # 创建助手实例
    assistant = DesktopAssistant(
        screen_region=screen_region,
        use_audio=not args.no_audio,
        audio_device=args.audio_device
    )
    
    # 初始化系统
    if not assistant.initialize():
        print("❌ 系统初始化失败")
        return
    
    print("\n" + "="*60)
    print("🎬 开始桌面捕获与商品识别")
    print("="*60 + "\n")
    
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