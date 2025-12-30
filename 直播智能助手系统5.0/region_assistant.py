# region_assistant.py
"""
交互式区域选择助手
用鼠标框选屏幕区域，仅识别选定区域内的内容
"""
import os
import cv2
import numpy as np
import time
import logging
import json
from datetime import datetime
import argparse
from pathlib import Path

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RegionSelector:
    """区域选择器 - 交互式选择屏幕区域"""
    
    def __init__(self):
        self.drawing = False
        self.start_x, self.start_y = -1, -1
        self.end_x, self.end_y = -1, -1
        self.current_x, self.current_y = -1, -1
        self.selected_region = None
        self.window_name = "选择识别区域 (按ESC取消，按ENTER确认)"
        
    def mouse_callback(self, event, x, y, flags, param):
        """鼠标回调函数"""
        if event == cv2.EVENT_LBUTTONDOWN:
            self.drawing = True
            self.start_x, self.start_y = x, y
            self.end_x, self.end_y = x, y
            
        elif event == cv2.EVENT_MOUSEMOVE:
            self.current_x, self.current_y = x, y
            if self.drawing:
                self.end_x, self.end_y = x, y
                
        elif event == cv2.EVENT_LBUTTONUP:
            self.drawing = False
            self.end_x, self.end_y = x, y
            
            # 确保坐标是有效的矩形
            x1, y1 = min(self.start_x, self.end_x), min(self.start_y, self.end_y)
            x2, y2 = max(self.start_x, self.end_x), max(self.start_y, self.end_y)
            
            # 确保矩形大小合理
            if abs(x2 - x1) > 10 and abs(y2 - y1) > 10:
                self.selected_region = (x1, y1, x2 - x1, y2 - y1)
    
    def select_region_from_screen(self, screen_img):
        """从屏幕截图选择区域"""
        # 创建窗口和鼠标回调
        cv2.namedWindow(self.window_name)
        cv2.setMouseCallback(self.window_name, self.mouse_callback)
        
        # 创建一个副本用于绘制
        display_img = screen_img.copy()
        
        print("\n" + "="*60)
        print("🖱️  区域选择说明:")
        print("  1. 用鼠标左键拖拽选择区域")
        print("  2. 按 ENTER 键确认选择")
        print("  3. 按 ESC 键取消选择（使用上次保存的区域）")
        print("  4. 按 'r' 键重新选择")
        print("="*60 + "\n")
        
        while True:
            # 创建显示图像
            temp_img = display_img.copy()
            
            # 绘制当前选择的区域
            if self.drawing:
                cv2.rectangle(temp_img, (self.start_x, self.start_y), 
                            (self.current_x, self.current_y), (0, 255, 0), 2)
            elif self.selected_region:
                x, y, w, h = self.selected_region
                cv2.rectangle(temp_img, (x, y), (x + w, y + h), (0, 255, 0), 2)
                
                # 显示区域信息
                info = f"区域: {w}x{h}"
                cv2.putText(temp_img, info, (x, y - 10), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # 显示帮助文本
            cv2.putText(temp_img, "鼠标拖拽选择区域", (20, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            cv2.putText(temp_img, "ENTER: 确认 | ESC: 取消 | R: 重选", (20, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 255), 2)
            
            # 显示
            cv2.imshow(self.window_name, temp_img)
            
            # 处理按键
            key = cv2.waitKey(1) & 0xFF
            
            if key == 13:  # ENTER 键确认
                if self.selected_region:
                    print(f"✅ 选择区域: {self.selected_region}")
                    break
                else:
                    print("⚠️  请先选择区域")
                    
            elif key == 27:  # ESC 键取消
                print("⏹️  取消选择")
                self.selected_region = None
                break
                
            elif key == ord('r'):  # 重新选择
                self.drawing = False
                self.start_x, self.start_y = -1, -1
                self.end_x, self.end_y = -1, -1
                self.selected_region = None
                print("🔄 重新选择区域")
        
        cv2.destroyWindow(self.window_name)
        return self.selected_region
    
    def capture_screen(self):
        """捕获整个屏幕"""
        try:
            # 尝试使用 mss（推荐）
            import mss
            with mss.mss() as sct:
                # 获取主显示器
                monitor = sct.monitors[1]
                screenshot = sct.grab(monitor)
                img = np.array(screenshot)
                
                # 转换颜色空间
                if img.shape[2] == 4:
                    img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                
                return img, monitor
        except ImportError:
            # 备用：使用 pyautogui
            try:
                import pyautogui
                screenshot = pyautogui.screenshot()
                img = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
                return img, None
            except ImportError:
                # 最后使用 PIL
                from PIL import ImageGrab
                screenshot = ImageGrab.grab()
                img = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
                return img, None
    
    def capture_region(self, region):
        """捕获指定区域"""
        try:
            import mss
            with mss.mss() as sct:
                # 创建监控区域字典
                monitor = {
                    "left": region[0],
                    "top": region[1],
                    "width": region[2],
                    "height": region[3]
                }
                screenshot = sct.grab(monitor)
                img = np.array(screenshot)
                
                if img.shape[2] == 4:
                    img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                
                return img
        except Exception as e:
            logger.error(f"区域捕获失败: {e}")
            
            # 备用方法：先捕获全屏，然后裁剪
            full_img, _ = self.capture_screen()
            x, y, w, h = region
            img = full_img[y:y+h, x:x+w]
            return img


class ProductDetector:
    """商品检测器"""
    
    def __init__(self, templates_dir="data/images_material"):
        self.templates_dir = templates_dir
        self.templates = []
        self.template_names = []
        self.template_features = []
        
        # 初始化特征检测器
        self.detector = cv2.ORB_create(nfeatures=1000)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        
        logger.info("商品检测器初始化完成")
    
    def load_templates(self):
        """加载商品模板"""
        if not os.path.exists(self.templates_dir):
            logger.error(f"模板目录不存在: {self.templates_dir}")
            return False
        
        import glob
        
        # 查找图片文件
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
            
            if img is not None:
                # 提取特征
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                keypoints, descriptors = self.detector.detectAndCompute(gray, None)
                
                if descriptors is not None:
                    self.templates.append(img)
                    self.template_names.append(filename)
                    self.template_features.append(descriptors)
                    loaded_count += 1
        
        logger.info(f"成功加载 {loaded_count} 个商品模板")
        return loaded_count > 0
    
    def detect_product(self, frame):
        """检测商品"""
        if not self.template_features:
            return None, 0, []
        
        # 转换为灰度图
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 提取特征
        keypoints, descriptors = self.detector.detectAndCompute(gray, None)
        
        if descriptors is None:
            return None, 0, []
        
        best_match_idx = -1
        best_match_score = 0
        best_matches = []
        
        # 与每个模板匹配
        for idx, template_descriptors in enumerate(self.template_features):
            try:
                matches = self.matcher.match(descriptors, template_descriptors)
                
                if matches and len(matches) > 5:
                    matches = sorted(matches, key=lambda x: x.distance)
                    good_matches = matches[:min(20, len(matches))]
                    
                    avg_distance = np.mean([m.distance for m in good_matches])
                    score = max(0, 100 - avg_distance)
                    
                    if score > best_match_score:
                        best_match_score = score
                        best_match_idx = idx
                        best_matches = good_matches
            except Exception as e:
                logger.error(f"匹配失败: {e}")
                continue
        
        # 返回结果
        if best_match_idx >= 0 and best_match_score > 25:
            product_name = self.template_names[best_match_idx]
            # 去掉扩展名
            if '.' in product_name:
                product_name = product_name.split('.')[0]
            return product_name, best_match_score, best_matches
        else:
            return None, best_match_score, []


class RegionManager:
    """区域管理器 - 保存和加载区域设置"""
    
    def __init__(self, config_file="config/regions.json"):
        self.config_file = config_file
        self.regions = {}
        
        # 确保配置目录存在
        os.makedirs(os.path.dirname(config_file), exist_ok=True)
        
        # 加载保存的区域
        self.load_regions()
    
    def load_regions(self):
        """加载保存的区域"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.regions = json.load(f)
                logger.info(f"加载了 {len(self.regions)} 个保存的区域")
            except Exception as e:
                logger.error(f"加载区域配置失败: {e}")
                self.regions = {}
        else:
            self.regions = {}
    
    def save_regions(self):
        """保存区域到文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.regions, f, ensure_ascii=False, indent=2)
            logger.info(f"保存了 {len(self.regions)} 个区域")
        except Exception as e:
            logger.error(f"保存区域配置失败: {e}")
    
    def add_region(self, name, region):
        """添加区域"""
        self.regions[name] = {
            "x": int(region[0]),
            "y": int(region[1]),
            "width": int(region[2]),
            "height": int(region[3]),
            "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        self.save_regions()
    
    def get_region(self, name):
        """获取区域"""
        if name in self.regions:
            region = self.regions[name]
            return (region["x"], region["y"], region["width"], region["height"])
        return None
    
    def list_regions(self):
        """列出所有区域"""
        return list(self.regions.keys())


class InteractiveAssistant:
    """交互式助手主类"""
    
    def __init__(self):
        self.region_selector = RegionSelector()
        self.product_detector = ProductDetector()
        self.region_manager = RegionManager()
        self.current_region = None
        self.running = False
        
        # 创建输出目录
        os.makedirs("outputs/screenshots", exist_ok=True)
        os.makedirs("outputs/products", exist_ok=True)
        os.makedirs("data/images_material", exist_ok=True)
    
    def initialize(self):
        """初始化系统"""
        print("🔄 初始化交互式助手...")
        
        # 加载商品模板
        print("📦 加载商品模板...")
        if not self.product_detector.load_templates():
            print("⚠️  没有商品模板，请将商品图片放入 data/images_material/")
            print("    或将商品放在选定区域后按 'a' 键添加为新模板")
        
        # 尝试加载上次保存的区域
        saved_regions = self.region_manager.list_regions()
        if saved_regions:
            print(f"📁 找到 {len(saved_regions)} 个保存的区域:")
            for i, name in enumerate(saved_regions, 1):
                print(f"  {i}. {name}")
            
            use_saved = input("\n使用保存的区域？(y/n): ").lower()
            if use_saved == 'y':
                if len(saved_regions) == 1:
                    region_name = saved_regions[0]
                else:
                    region_name = input(f"输入区域名称 ({', '.join(saved_regions)}): ")
                
                self.current_region = self.region_manager.get_region(region_name)
                if self.current_region:
                    print(f"✅ 使用区域: {region_name} - {self.current_region}")
                    return True
        
        # 需要选择新区域
        return self.select_new_region()
    
    def select_new_region(self):
        """选择新区域"""
        print("📷 捕获屏幕以选择区域...")
        
        # 捕获屏幕
        screen_img, _ = self.region_selector.capture_screen()
        if screen_img is None:
            print("❌ 无法捕获屏幕")
            return False
        
        print(f"🖥️  屏幕尺寸: {screen_img.shape[1]}x{screen_img.shape[0]}")
        
        # 选择区域
        region = self.region_selector.select_region_from_screen(screen_img)
        
        if region:
            self.current_region = region
            print(f"✅ 选择区域: {region}")
            
            # 保存区域
            save_region = input("保存此区域？(y/n): ").lower()
            if save_region == 'y':
                region_name = input("输入区域名称: ").strip()
                if region_name:
                    self.region_manager.add_region(region_name, region)
                    print(f"💾 已保存区域: {region_name}")
            
            return True
        else:
            print("⚠️  未选择区域，将使用全屏")
            self.current_region = (0, 0, screen_img.shape[1], screen_img.shape[0])
            return True
    
    def capture_current_region(self):
        """捕获当前区域"""
        if self.current_region:
            return self.region_selector.capture_region(self.current_region)
        else:
            return None
    
    def save_screenshot(self, frame, product_name=None):
        """保存截图"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if product_name:
            filename = f"outputs/screenshots/{product_name}_{timestamp}.jpg"
        else:
            filename = f"outputs/screenshots/region_{timestamp}.jpg"
        
        cv2.imwrite(filename, frame)
        logger.info(f"截图已保存: {filename}")
        return filename
    
    def save_product_detection(self, frame, product_name, confidence):
        """保存商品检测结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"outputs/products/{product_name}_{timestamp}_{confidence:.0f}.jpg"
        
        # 添加标注
        annotated = frame.copy()
        cv2.putText(annotated, f"商品: {product_name}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(annotated, f"置信度: {confidence:.1f}%", (10, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(annotated, f"时间: {timestamp}", (10, 110),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
        
        cv2.imwrite(filename, annotated)
        logger.info(f"商品检测结果已保存: {filename}")
        return filename
    
    def add_current_as_template(self, frame):
        """添加当前画面为模板"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/images_material/template_{timestamp}.jpg"
        
        cv2.imwrite(filename, frame)
        print(f"📦 已添加新模板: {filename}")
        
        # 重新加载模板
        self.product_detector.load_templates()
        return filename
    
    def show_region_info(self, frame):
        """在图像上显示区域信息"""
        info_frame = frame.copy()
        height, width = frame.shape[:2]
        
        # 显示区域大小
        cv2.putText(info_frame, f"区域: {width}x{height}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        # 显示模板数量
        template_count = len(self.product_detector.templates)
        cv2.putText(info_frame, f"模板: {template_count}", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        return info_frame
    
    def run(self):
        """运行主循环"""
        print("\n" + "="*60)
        print("🎮 控制命令:")
        print("  • 按 'q' 或 ESC 键退出")
        print("  • 按 's' 键保存当前区域截图")
        print("  • 按 'd' 键手动识别商品")
        print("  • 按 'a' 键添加当前区域为商品模板")
        print("  • 按 'c' 键切换自动检测模式")
        print("  • 按 'r' 键重新选择区域")
        print("  • 按 'h' 键显示帮助")
        print("="*60 + "\n")
        
        self.running = True
        auto_detect = True
        last_auto_detect_time = 0
        auto_detect_interval = 2  # 自动检测间隔（秒）
        detection_count = 0
        
        try:
            while self.running:
                # 捕获当前区域
                frame = self.capture_current_region()
                if frame is None:
                    print("❌ 无法捕获区域")
                    time.sleep(0.5)
                    continue
                
                current_time = time.time()
                
                # 自动检测
                detected_product = None
                confidence = 0
                matches = []
                
                if auto_detect and (current_time - last_auto_detect_time > auto_detect_interval):
                    detected_product, confidence, matches = self.product_detector.detect_product(frame)
                    last_auto_detect_time = current_time
                    
                    if detected_product:
                        detection_count += 1
                        print(f"✅ 自动检测: {detected_product} ({confidence:.1f}%)")
                        self.save_product_detection(frame, detected_product, confidence)
                
                # 显示图像和信息
                display_frame = self.show_region_info(frame)
                
                # 显示自动检测状态
                auto_status = "开启" if auto_detect else "关闭"
                auto_color = (0, 255, 0) if auto_detect else (0, 0, 255)
                cv2.putText(display_frame, f"自动检测: {auto_status}", (10, 90),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, auto_color, 2)
                
                # 显示检测次数
                cv2.putText(display_frame, f"检测次数: {detection_count}", (10, 120),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                
                # 如果检测到商品，显示结果
                if detected_product:
                    cv2.putText(display_frame, f"商品: {detected_product}", (10, 160),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.putText(display_frame, f"置信度: {confidence:.1f}%", (10, 200),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                    
                    # 显示匹配点数量
                    cv2.putText(display_frame, f"匹配点: {len(matches)}", (10, 240),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                else:
                    cv2.putText(display_frame, "未检测到商品", (10, 160),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                
                # 显示帮助
                cv2.putText(display_frame, "按 H 显示帮助", (10, 280),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
                
                # 显示窗口
                cv2.imshow('交互式区域助手', display_frame)
                
                # 处理按键
                key = cv2.waitKey(1) & 0xFF
                
                if key == 27 or key == ord('q'):  # ESC 或 Q 键退出
                    print("⏹️ 用户退出")
                    break
                elif key == ord('s'):  # 保存截图
                    filename = self.save_screenshot(frame, detected_product)
                    print(f"📸 截图已保存: {filename}")
                elif key == ord('d'):  # 手动检测
                    product_name, confidence, matches = self.product_detector.detect_product(frame)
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
                elif key == ord('r'):  # 重新选择区域
                    print("🔄 重新选择区域...")
                    cv2.destroyAllWindows()
                    self.select_new_region()
                elif key == ord('h'):  # 显示帮助
                    print("\n" + "="*60)
                    print("🎮 控制命令:")
                    print("  • 按 'q' 或 ESC 键退出")
                    print("  • 按 's' 键保存当前区域截图")
                    print("  • 按 'd' 键手动识别商品")
                    print("  • 按 'a' 键添加当前区域为商品模板")
                    print("  • 按 'c' 键切换自动检测模式")
                    print("  • 按 'r' 键重新选择区域")
                    print("  • 按 'h' 键显示帮助")
                    print("="*60 + "\n")
        
        except KeyboardInterrupt:
            print("\n⏹️ 用户中断")
        except Exception as e:
            logger.error(f"运行错误: {e}")
            print(f"❌ 运行错误: {e}")
        finally:
            self.running = False
            cv2.destroyAllWindows()
            print("✅ 程序结束")


def print_banner():
    """打印横幅"""
    banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║         🚀 交互式区域选择助手 v1.0                        ║
    ║      Interactive Region Selection Assistant              ║
    ╚══════════════════════════════════════════════════════════╝
    
    ✨ 核心功能：
    • 🖱️  鼠标拖拽选择屏幕识别区域
    • 💾 保存和加载常用区域设置
    • 🛍️  区域内容商品识别
    • 📸 自动/手动截图保存
    
    🎯 使用流程：
    1. 启动程序，用鼠标选择识别区域
    2. 区域内容会实时显示
    3. 系统会自动识别区域内的商品
    4. 可随时调整区域或添加新模板
    
    """
    print(banner)


def main():
    """主函数"""
    print_banner()
    
    # 检查依赖
    try:
        import mss
        print("✅ mss 已安装")
    except ImportError:
        print("❌ mss 未安装，正在安装...")
        os.system("pip install mss")
    
    # 创建助手实例
    assistant = InteractiveAssistant()
    
    # 初始化系统
    if not assistant.initialize():
        print("❌ 初始化失败")
        return
    
    print("\n" + "="*60)
    print("🎬 开始区域识别")
    print("="*60 + "\n")
    
    # 运行主循环
    assistant.run()
    
    print("\n" + "="*60)
    print("🏁 程序结束")
    print("📊 统计:")
    print(f"  • 模板数量: {len(assistant.product_detector.templates)}")
    print("="*60)


if __name__ == "__main__":
    main()