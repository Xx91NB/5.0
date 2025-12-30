# new_enhanced_main.py
"""
增强版直播智能助手 - 简化但完整版本
"""
import os
import sys
import cv2
import numpy as np
import time
import logging
from datetime import datetime
import argparse

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class EnhancedProductDetector:
    """增强版商品检测器"""
    
    def __init__(self, templates_dir="data/images_material"):
        self.templates_dir = templates_dir
        self.templates = []  # 存储模板图像
        self.template_names = []  # 存储模板名称
        self.template_features = []  # 存储特征描述符
        
        # 初始化特征检测器
        self.detector = cv2.ORB_create(nfeatures=1000)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        
        logger.info("增强版商品检测器初始化完成")
    
    def load_templates(self):
        """加载商品模板"""
        logger.info(f"加载模板，路径: {self.templates_dir}")
        
        if not os.path.exists(self.templates_dir):
            logger.error(f"模板目录不存在: {self.templates_dir}")
            return False
        
        # 获取所有图片文件
        import glob
        image_extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp']
        image_files = []
        
        for ext in image_extensions:
            image_files.extend(glob.glob(os.path.join(self.templates_dir, ext)))
        
        logger.info(f"找到 {len(image_files)} 个图片文件")
        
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
            
            if descriptors is not None:
                self.templates.append(img)
                self.template_names.append(filename)
                self.template_features.append(descriptors)
                loaded_count += 1
                logger.debug(f"加载模板: {filename}，特征数: {len(descriptors)}")
            else:
                logger.warning(f"无法提取特征: {filename}")
        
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
        
        if descriptors is None:
            return None, 0
        
        best_match_idx = -1
        best_match_score = 0
        best_matches = []
        
        # 与每个模板匹配
        for idx, template_descriptors in enumerate(self.template_features):
            try:
                # 特征匹配
                matches = self.matcher.match(descriptors, template_descriptors)
                
                if matches:
                    # 按距离排序（距离越小越相似）
                    matches = sorted(matches, key=lambda x: x.distance)
                    
                    # 计算匹配分数
                    good_matches = matches[:min(20, len(matches))]
                    avg_distance = np.mean([m.distance for m in good_matches])
                    
                    # 归一化分数（0-100）
                    score = max(0, 100 - avg_distance)
                    
                    if score > best_match_score:
                        best_match_score = score
                        best_match_idx = idx
                        best_matches = good_matches
            except Exception as e:
                logger.error(f"匹配模板 {idx} 时出错: {e}")
                continue
        
        # 返回结果
        if best_match_idx >= 0 and best_match_score > 30:  # 匹配阈值
            return self.template_names[best_match_idx], best_match_score
        else:
            return None, best_match_score
    
    def draw_matches(self, frame, template_idx, matches):
        """绘制匹配结果"""
        if template_idx < 0 or template_idx >= len(self.templates):
            return frame
        
        # 绘制关键点
        gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        keypoints_frame, descriptors_frame = self.detector.detectAndCompute(gray_frame, None)
        
        # 绘制匹配
        template_img = self.templates[template_idx]
        gray_template = cv2.cvtColor(template_img, cv2.COLOR_BGR2GRAY)
        keypoints_template, descriptors_template = self.detector.detectAndCompute(gray_template, None)
        
        # 创建匹配图像
        match_img = cv2.drawMatches(
            frame, keypoints_frame,
            template_img, keypoints_template,
            matches[:10], None,
            flags=cv2.DrawMatchesFlags_NOT_DRAW_SINGLE_POINTS
        )
        
        return match_img


class VoiceCommandDetector:
    """语音命令检测器（简化版）"""
    
    def __init__(self):
        self.commands = {
            "识别商品": "detect_product",
            "拍照": "capture_screen",
            "停止": "stop",
            "添加商品": "add_product"
        }
        
        # 模拟语音输入（实际使用时需要连接语音识别）
        self.simulated_commands = []
        
        logger.info("语音命令检测器初始化完成")
    
    def check_command(self):
        """检查是否有语音命令（简化版返回模拟命令）"""
        # 实际实现应该连接语音识别引擎
        # 这里返回模拟命令或None
        if self.simulated_commands:
            return self.simulated_commands.pop(0)
        return None


class EnhancedOrchestrator:
    """增强版协调器"""
    
    def __init__(self):
        self.product_detector = EnhancedProductDetector()
        self.voice_detector = VoiceCommandDetector()
        
        # 状态
        self.running = False
        self.last_detection = None
        self.detection_count = 0
        
        logger.info("增强版协调器初始化完成")
    
    def initialize(self):
        """初始化系统"""
        print("🔄 初始化增强版系统...")
        
        # 加载商品模板
        if not self.product_detector.load_templates():
            print("⚠️  警告: 没有加载到商品模板，将仅显示摄像头画面")
        
        return True
    
    def process_frame(self, frame):
        """处理帧"""
        # 商品检测
        product_name, confidence = self.product_detector.detect_product(frame)
        
        # 检查语音命令
        command = self.voice_detector.check_command()
        
        # 处理命令
        if command == "识别商品":
            print("🎤 语音命令: 识别商品")
        
        return {
            'product_name': product_name,
            'confidence': confidence,
            'command': command,
            'timestamp': datetime.now()
        }
    
    def save_screenshot(self, frame, product_info=None):
        """保存截图"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 创建输出目录
        output_dir = "outputs/screenshots"
        os.makedirs(output_dir, exist_ok=True)
        
        # 生成文件名
        if product_info and product_info['product_name']:
            filename = f"{output_dir}/{product_info['product_name']}_{timestamp}.jpg"
        else:
            filename = f"{output_dir}/screenshot_{timestamp}.jpg"
        
        # 保存图像
        cv2.imwrite(filename, frame)
        logger.info(f"截图已保存: {filename}")
        
        return filename
    
    def run_realtime(self, camera_index=0):
        """运行实时模式"""
        print(f"🎥 打开摄像头 {camera_index}...")
        
        # 打开摄像头
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            logger.error(f"无法打开摄像头 {camera_index}")
            print(f"❌ 无法打开摄像头 {camera_index}，尝试其他摄像头...")
            
            # 尝试其他摄像头
            for i in range(1, 5):
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    camera_index = i
                    print(f"✅ 使用摄像头 {i}")
                    break
        
        if not cap.isOpened():
            logger.error("没有可用的摄像头")
            print("❌ 没有可用的摄像头")
            return False
        
        print("✅ 摄像头已打开")
        print("📢 控制命令:")
        print("  • 按 'q' 键退出")
        print("  • 按 's' 键保存截图")
        print("  • 按 'd' 键识别商品")
        print("  • 按 'a' 键添加当前帧为商品模板")
        
        self.running = True
        last_detect_time = 0
        detect_interval = 2  # 检测间隔（秒）
        
        try:
            while self.running:
                # 读取帧
                ret, frame = cap.read()
                if not ret:
                    logger.warning("无法读取帧")
                    time.sleep(0.1)
                    continue
                
                current_time = time.time()
                
                # 每2秒自动检测一次
                if current_time - last_detect_time > detect_interval:
                    product_name, confidence = self.product_detector.detect_product(frame)
                    last_detect_time = current_time
                    
                    if product_name:
                        self.detection_count += 1
                        print(f"✅ 检测到商品: {product_name} (置信度: {confidence:.1f}%)")
                        
                        # 在帧上显示结果
                        cv2.putText(frame, f"商品: {product_name}", (20, 50),
                                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                        cv2.putText(frame, f"置信度: {confidence:.1f}%", (20, 100),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    else:
                        # 显示无检测结果
                        cv2.putText(frame, "未检测到商品", (20, 50),
                                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                
                # 显示帧率
                fps = cap.get(cv2.CAP_PROP_FPS)
                if fps > 0:
                    cv2.putText(frame, f"FPS: {fps:.1f}", (20, 150),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # 显示已加载的模板数量
                template_count = len(self.product_detector.templates)
                cv2.putText(frame, f"模板数: {template_count}", (20, 180),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # 显示检测次数
                cv2.putText(frame, f"检测次数: {self.detection_count}", (20, 210),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # 显示窗口
                cv2.imshow('增强版直播助手', frame)
                
                # 处理按键
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord('q'):  # 退出
                    print("⏹️ 用户退出")
                    break
                elif key == ord('s'):  # 保存截图
                    self.save_screenshot(frame)
                    print("📸 截图已保存")
                elif key == ord('d'):  # 手动检测
                    product_name, confidence = self.product_detector.detect_product(frame)
                    if product_name:
                        print(f"🎯 手动检测: {product_name} (置信度: {confidence:.1f}%)")
                    else:
                        print("🔍 手动检测: 未检测到商品")
                elif key == ord('a'):  # 添加模板
                    # 保存当前帧为模板
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    template_dir = "data/images_material"
                    os.makedirs(template_dir, exist_ok=True)
                    
                    filename = f"template_{timestamp}.jpg"
                    filepath = os.path.join(template_dir, filename)
                    cv2.imwrite(filepath, frame)
                    
                    # 重新加载模板
                    self.product_detector.load_templates()
                    print(f"📦 已添加新模板: {filename}")
        
        except KeyboardInterrupt:
            print("\n⏹️ 用户中断")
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
    • 📊 实时数据显示
    
    🎯 使用说明：
    1. 确保摄像头已连接
    2. 将商品图片放入 data/images_material/ 目录
    3. 系统会自动识别摄像头中的商品
    
    """
    print(banner)


def main():
    """主函数"""
    print_banner()
    
    # 创建输出目录
    os.makedirs("data/images_material", exist_ok=True)
    os.makedirs("outputs/screenshots", exist_ok=True)
    os.makedirs("outputs/products", exist_ok=True)
    
    # 检查模板目录
    if not os.listdir("data/images_material"):
        print("⚠️  警告: 模板目录为空，创建示例模板...")
        
        # 创建示例模板
        import numpy as np
        samples = [
            ("phone.jpg", "手机", [100, 150, 200]),
            ("cup.jpg", "水杯", [200, 100, 50]),
            ("book.jpg", "书本", [50, 200, 150])
        ]
        
        for filename, text, color in samples:
            img = np.zeros((300, 400, 3), dtype=np.uint8)
            img[:] = color
            cv2.putText(img, text, (100, 150), 
                       cv2.FONT_HERSHEY_SIMPLEX, 2, 
                       (255, 255, 255), 3)
            filepath = os.path.join("data/images_material", filename)
            cv2.imwrite(filepath, img)
            print(f"✅ 创建示例模板: {filename}")
    
    # 初始化协调器
    orchestrator = EnhancedOrchestrator()
    
    # 初始化系统
    if not orchestrator.initialize():
        print("❌ 系统初始化失败")
        return
    
    print("\n" + "="*60)
    print("🎬 开始实时商品识别")
    print("="*60 + "\n")
    
    # 运行实时模式
    orchestrator.run_realtime(camera_index=0)
    
    print("\n" + "="*60)
    print("🏁 程序结束")
    print("="*60)


if __name__ == "__main__":
    main()