# enhanced_fixed.py
"""
增强版直播智能助手系统 - 修复版
支持商品识别、语音命令和实时处理
"""
import os
import cv2
import numpy as np
import time
import logging
from datetime import datetime
import argparse
import sys

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ProductDetector:
    """商品检测器 - 基于ORB特征匹配"""
    
    def __init__(self, templates_dir="data/images_material"):
        self.templates_dir = templates_dir
        self.templates = []  # 存储模板图像
        self.template_names = []  # 存储模板名称
        self.template_features = []  # 存储特征描述符
        
        # 初始化ORB检测器（比SIFT更快，有专利限制）
        self.detector = cv2.ORB_create(nfeatures=1000)
        
        # 使用暴力匹配器
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        
        logger.info("商品检测器初始化完成")
    
    def load_templates(self):
        """加载商品模板"""
        logger.info(f"加载模板，路径: {self.templates_dir}")
        
        if not os.path.exists(self.templates_dir):
            logger.error(f"模板目录不存在: {self.templates_dir}")
            os.makedirs(self.templates_dir, exist_ok=True)
            print(f"📁 已创建模板目录: {self.templates_dir}")
            return False
        
        # 清空现有模板
        self.templates.clear()
        self.template_names.clear()
        self.template_features.clear()
        
        # 查找所有图片文件
        import glob
        image_extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.tiff']
        image_files = []
        
        for ext in image_extensions:
            image_files.extend(glob.glob(os.path.join(self.templates_dir, ext)))
        
        logger.info(f"找到 {len(image_files)} 个图片文件")
        
        if not image_files:
            print("⚠️  模板目录为空，将创建示例模板...")
            self._create_sample_templates()
            # 重新查找
            image_files = []
            for ext in image_extensions:
                image_files.extend(glob.glob(os.path.join(self.templates_dir, ext)))
        
        # 加载模板
        loaded_count = 0
        for image_path in image_files:
            filename = os.path.basename(image_path)
            
            # 读取图像
            img = cv2.imread(image_path)
            if img is None:
                logger.warning(f"无法读取图像: {filename}")
                continue
            
            # 转换为灰度图
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # 检测特征
            keypoints, descriptors = self.detector.detectAndCompute(gray, None)
            
            if descriptors is not None and len(descriptors) > 10:
                self.templates.append(img)
                self.template_names.append(filename)
                self.template_features.append(descriptors)
                loaded_count += 1
                logger.debug(f"加载模板: {filename}，特征数: {len(descriptors)}")
            else:
                logger.warning(f"无法提取足够特征: {filename}")
        
        logger.info(f"成功加载 {loaded_count} 个商品模板")
        
        if loaded_count > 0:
            print(f"✅ 加载了 {loaded_count} 个商品模板")
        else:
            print("⚠️  没有加载到任何商品模板")
        
        return loaded_count > 0
    
    def _create_sample_templates(self):
        """创建示例模板"""
        print("📸 创建示例商品模板...")
        
        # 创建简单的示例图片
        samples = [
            ("phone.jpg", "手机", [100, 150, 200]),
            ("cup.jpg", "水杯", [200, 100, 50]),
            ("book.jpg", "书本", [50, 200, 150]),
            ("headphone.jpg", "耳机", [200, 50, 200]),
            ("keyboard.jpg", "键盘", [150, 200, 100])
        ]
        
        for filename, text, color in samples:
            img = np.zeros((300, 400, 3), dtype=np.uint8)
            img[:] = color
            
            # 添加文字
            cv2.putText(img, text, (100, 150), 
                       cv2.FONT_HERSHEY_SIMPLEX, 2, 
                       (255, 255, 255), 3)
            
            filepath = os.path.join(self.templates_dir, filename)
            cv2.imwrite(filepath, img)
            print(f"  ✅ 创建: {filename}")
        
        print("✅ 示例模板创建完成")
    
    def detect_product(self, frame):
        """在帧中检测商品"""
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
        best_matches = []
        
        # 与每个模板匹配
        for idx, template_descriptors in enumerate(self.template_features):
            try:
                # 特征匹配
                matches = self.matcher.match(descriptors, template_descriptors)
                
                if matches and len(matches) > 5:
                    # 按距离排序（距离越小越相似）
                    matches = sorted(matches, key=lambda x: x.distance)
                    
                    # 取前10个匹配计算分数
                    good_matches = matches[:min(10, len(matches))]
                    
                    # 计算平均距离
                    avg_distance = np.mean([m.distance for m in good_matches])
                    
                    # 计算匹配分数（0-100），距离越小分数越高
                    score = max(0, 100 - avg_distance * 0.5)
                    
                    if score > best_match_score:
                        best_match_score = score
                        best_match_idx = idx
                        best_matches = good_matches
            except Exception as e:
                logger.error(f"匹配模板 {idx} 时出错: {e}")
                continue
        
        # 返回结果（置信度阈值设为25）
        if best_match_idx >= 0 and best_match_score > 25:
            product_name = self.template_names[best_match_idx]
            # 去掉扩展名
            if '.' in product_name:
                product_name = product_name.split('.')[0]
            return product_name, best_match_score
        else:
            return None, best_match_score


class EnhancedLiveAssistant:
    """增强版直播助手"""
    
    def __init__(self, camera_index=1):  # 默认使用摄像头1
        self.camera_index = camera_index
        self.detector = ProductDetector()
        self.running = False
        self.detection_count = 0
        self.last_detection_time = 0
        
        logger.info("增强版直播助手初始化完成")
    
    def initialize(self):
        """初始化系统"""
        print("🔄 初始化系统...")
        
        # 创建必要的目录
        os.makedirs("data/images_material", exist_ok=True)
        os.makedirs("outputs/screenshots", exist_ok=True)
        os.makedirs("outputs/products", exist_ok=True)
        
        # 加载商品模板
        print("📦 加载商品模板...")
        if not self.detector.load_templates():
            print("⚠️  没有商品模板，系统将以预览模式运行")
        
        return True
    
    def save_screenshot(self, frame, product_name=None):
        """保存截图"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if product_name:
            filename = f"outputs/screenshots/{product_name}_{timestamp}.jpg"
        else:
            filename = f"outputs/screenshots/screenshot_{timestamp}.jpg"
        
        cv2.imwrite(filename, frame)
        logger.info(f"截图已保存: {filename}")
        
        return filename
    
    def save_product_detection(self, frame, product_name, confidence):
        """保存商品检测结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"outputs/products/{product_name}_{timestamp}_{confidence:.0f}.jpg"
        
        # 在图像上添加标注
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
        """添加当前帧为新模板"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/images_material/template_{timestamp}.jpg"
        
        cv2.imwrite(filename, frame)
        print(f"📦 已添加新模板: {filename}")
        
        # 重新加载模板
        self.detector.load_templates()
        
        return filename
    
    def run_realtime(self):
        """运行实时模式"""
        print(f"🎥 打开摄像头 (索引: {self.camera_index})...")
        
        # 尝试打开摄像头
        cap = cv2.VideoCapture(self.camera_index)
        
        if not cap.isOpened():
            print(f"❌ 无法打开摄像头 {self.camera_index}")
            # 尝试其他摄像头
            for i in range(0, 5):
                if i == self.camera_index:
                    continue
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    self.camera_index = i
                    print(f"✅ 切换到摄像头 {i}")
                    break
        
        if not cap.isOpened():
            print("❌ 没有可用的摄像头")
            return False
        
        # 设置摄像头参数（可选）
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        print("✅ 摄像头已打开")
        print("\n" + "="*60)
        print("🎮 控制命令:")
        print("  • 按 'q' 或 ESC 键退出")
        print("  • 按 's' 键保存截图")
        print("  • 按 'd' 键手动识别商品")
        print("  • 按 'a' 键添加当前画面为商品模板")
        print("  • 按 'c' 键切换自动检测模式")
        print("="*60 + "\n")
        
        self.running = True
        auto_detect = True  # 自动检测开关
        last_auto_detect_time = 0
        auto_detect_interval = 2  # 自动检测间隔（秒）
        
        try:
            while self.running:
                # 读取帧
                ret, frame = cap.read()
                if not ret:
                    print("❌ 无法读取帧")
                    time.sleep(0.1)
                    continue
                
                current_time = time.time()
                
                # 自动检测（如果开启）
                detected_product = None
                confidence = 0
                
                if auto_detect and (current_time - last_auto_detect_time > auto_detect_interval):
                    detected_product, confidence = self.detector.detect_product(frame)
                    last_auto_detect_time = current_time
                    
                    if detected_product:
                        self.detection_count += 1
                        print(f"✅ 自动检测: {detected_product} ({confidence:.1f}%)")
                        
                        # 保存检测结果
                        self.save_product_detection(frame, detected_product, confidence)
                
                # 在帧上绘制信息
                display_frame = frame.copy()
                
                # 显示系统状态
                cv2.putText(display_frame, "增强版直播助手", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                
                # 显示模板数量
                template_count = len(self.detector.templates)
                cv2.putText(display_frame, f"模板: {template_count}", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                
                # 显示检测次数
                cv2.putText(display_frame, f"检测: {self.detection_count}", (10, 90),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                
                # 显示自动检测状态
                auto_status = "ON" if auto_detect else "OFF"
                auto_color = (0, 255, 0) if auto_detect else (0, 0, 255)
                cv2.putText(display_frame, f"自动检测: {auto_status}", (10, 120),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, auto_color, 2)
                
                # 如果检测到商品，显示结果
                if detected_product:
                    cv2.putText(display_frame, f"商品: {detected_product}", (10, 160),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                    cv2.putText(display_frame, f"置信度: {confidence:.1f}%", (10, 190),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    cv2.putText(display_frame, "未检测到商品", (10, 160),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
                
                # 显示帮助文本
                cv2.putText(display_frame, "按 'H' 显示帮助", (10, 240),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
                
                # 显示帧率
                fps = cap.get(cv2.CAP_PROP_FPS)
                if fps > 0:
                    cv2.putText(display_frame, f"FPS: {fps:.1f}", (10, 270),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
                
                # 显示窗口
                cv2.imshow('增强版直播助手 - 按 H 查看帮助', display_frame)
                
                # 处理按键
                key = cv2.waitKey(1) & 0xFF
                
                if key == 27 or key == ord('q'):  # ESC 或 Q 键退出
                    print("⏹️ 用户退出")
                    break
                elif key == ord('s'):  # 保存截图
                    filename = self.save_screenshot(frame, detected_product)
                    print(f"📸 截图已保存: {filename}")
                elif key == ord('d'):  # 手动检测
                    product_name, confidence = self.detector.detect_product(frame)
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
                    print("  • 按 'h' 键显示此帮助")
                    print("="*60 + "\n")
        
        except KeyboardInterrupt:
            print("\n⏹️ 用户中断")
        except Exception as e:
            logger.error(f"运行错误: {e}")
            print(f"❌ 运行错误: {e}")
        finally:
            cap.release()
            cv2.destroyAllWindows()
            print("✅ 实时模式结束")
        
        return True


def print_banner():
    """打印横幅"""
    banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║         🚀 增强版直播助手系统 v2.0                        ║
    ║      Enhanced Live Assistant System                      ║
    ╚══════════════════════════════════════════════════════════╝
    
    ✨ 核心功能：
    • 🎥 实时商品识别 (基于ORB特征匹配)
    • 📸 自动/手动截图保存
    • 🛍️  商品模板管理
    • 🧠 智能检测算法
    
    🎯 系统特点：
    • 自动检测摄像头
    • 支持多商品模板
    • 实时显示检测结果
    • 简单易用的界面
    
    """
    print(banner)


def main():
    """主函数"""
    print_banner()
    
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='增强版直播助手系统')
    parser.add_argument('--camera', type=int, default=1, help='摄像头索引 (默认: 1)')
    parser.add_argument('--templates', type=str, default='data/images_material', 
                       help='模板目录路径')
    args = parser.parse_args()
    
    print(f"📷 使用摄像头索引: {args.camera}")
    print(f"📁 模板目录: {args.templates}")
    print()
    
    # 创建助手实例
    assistant = EnhancedLiveAssistant(camera_index=args.camera)
    
    # 初始化系统
    if not assistant.initialize():
        print("❌ 系统初始化失败")
        return
    
    print("\n" + "="*60)
    print("🎬 开始实时商品识别")
    print("="*60 + "\n")
    
    # 运行实时模式
    assistant.run_realtime()
    
    print("\n" + "="*60)
    print("🏁 程序结束")
    print("📊 统计:")
    print(f"  • 检测次数: {assistant.detection_count}")
    print(f"  • 模板数量: {len(assistant.detector.templates)}")
    print("="*60)


if __name__ == "__main__":
    main()