# integration/enhanced_orchestrator.py
import os
import cv2
import numpy as np
import time
from datetime import datetime
import logging
from typing import Dict, List, Tuple, Optional

class EnhancedOrchestrator:
    """增强版协调器 - 多模态融合"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("增强版协调器初始化完成")
        
        # 初始化组件
        self.templates = []
        self.template_names = []
        self.template_features = []
        
        # 配置
        self.detector = cv2.ORB_create(nfeatures=1000)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        
        # 多模态融合权重
        self.visual_weight = 0.7
        self.audio_weight = 0.3
        
    def load_templates(self, templates_path: str):
        """加载商品模板"""
        self.logger.info(f"开始加载商品模板，路径: {templates_path}")
        
        if not os.path.exists(templates_path):
            self.logger.error(f"模板路径不存在: {templates_path}")
            return False
        
        # 获取所有图片文件
        image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']
        template_files = []
        
        for file in os.listdir(templates_path):
            if any(file.lower().endswith(ext) for ext in image_extensions):
                template_files.append(file)
        
        self.logger.info(f"找到 {len(template_files)} 个模板文件")
        
        # 加载每个模板
        loaded_count = 0
        for filename in template_files:
            filepath = os.path.join(templates_path, filename)
            img = cv2.imread(filepath)
            
            if img is not None:
                # 提取特征
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                keypoints, descriptors = self.detector.detectAndCompute(gray, None)
                
                if descriptors is not None:
                    self.templates.append(img)
                    self.template_names.append(filename)
                    self.template_features.append(descriptors)
                    loaded_count += 1
                    self.logger.debug(f"已加载模板: {filename}")
                else:
                    self.logger.warning(f"无法提取特征: {filename}")
            else:
                self.logger.warning(f"无法读取图像: {filename}")
        
        self.logger.info(f"成功加载 {loaded_count} 个商品模板")
        return loaded_count > 0
    
    def match_product(self, frame: np.ndarray) -> Dict:
        """匹配商品"""
        if not self.template_features:
            return {"status": "error", "message": "没有加载模板"}
        
        # 转换为灰度图
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 提取特征
        keypoints, descriptors = self.detector.detectAndCompute(gray, None)
        
        if descriptors is None:
            return {"status": "error", "message": "无法提取特征"}
        
        best_match = None
        best_score = 0
        best_idx = -1
        
        # 与每个模板匹配
        for idx, template_descriptors in enumerate(self.template_features):
            if template_descriptors is None:
                continue
                
            try:
                # 特征匹配
                matches = self.matcher.match(descriptors, template_descriptors)
                
                # 计算匹配分数
                if matches:
                    # 按距离排序
                    matches = sorted(matches, key=lambda x: x.distance)
                    
                    # 取前10个匹配计算平均距离
                    good_matches = matches[:min(10, len(matches))]
                    avg_distance = sum([m.distance for m in good_matches]) / len(good_matches)
                    
                    # 计算分数（距离越小分数越高）
                    score = max(0, 100 - avg_distance * 10)
                    
                    if score > best_score:
                        best_score = score
                        best_idx = idx
                        best_match = {
                            "matches": good_matches,
                            "distance": avg_distance
                        }
            except Exception as e:
                self.logger.error(f"匹配模板 {idx} 时出错: {e}")
                continue
        
        # 返回结果
        if best_idx >= 0 and best_score > 20:  # 阈值
            return {
                "status": "success",
                "product_name": self.template_names[best_idx],
                "confidence": min(100, best_score),
                "match_count": len(best_match["matches"]),
                "template_index": best_idx
            }
        else:
            return {
                "status": "no_match",
                "message": "未找到匹配的商品",
                "confidence": best_score
            }
    
    def process_frame(self, frame: np.ndarray, audio_data: Optional[List] = None) -> Dict:
        """处理帧数据（多模态融合）"""
        # 视觉处理
        visual_result = self.match_product(frame)
        
        # 创建综合结果
        result = {
            "visual": visual_result,
            "audio": audio_data if audio_data else [],
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "frame_shape": frame.shape
        }
        
        # 多模态融合逻辑
        if visual_result["status"] == "success":
            result["final_decision"] = {
                "product": visual_result["product_name"],
                "confidence": visual_result["confidence"],
                "source": "visual"
            }
        else:
            result["final_decision"] = {
                "product": "unknown",
                "confidence": 0,
                "source": "none"
            }
        
        return result
    
    def start_realtime(self, camera_index: int = 0):
        """开始实时处理"""
        self.logger.info(f"启动实时模式，摄像头: {camera_index}")
        
        # 打开摄像头
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            self.logger.error("无法打开摄像头")
            return False
        
        print("🎥 摄像头已打开，按 'q' 键退出")
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    self.logger.warning("无法读取帧")
                    continue
                
                # 处理帧
                result = self.process_frame(frame)
                
                # 显示结果
                if result["visual"]["status"] == "success":
                    product = result["visual"]["product_name"]
                    confidence = result["visual"]["confidence"]
                    
                    # 在帧上显示结果
                    cv2.putText(frame, f"商品: {product}", (20, 50),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.putText(frame, f"置信度: {confidence:.1f}%", (20, 100),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                
                # 显示帧
                cv2.imshow('增强版直播助手', frame)
                
                # 检查按键
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    # 保存截图
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"outputs/screenshots/screenshot_{timestamp}.jpg"
                    cv2.imwrite(filename, frame)
                    print(f"📸 截图已保存: {filename}")
        
        except KeyboardInterrupt:
            print("\n⏹️ 用户中断")
        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.logger.info("实时模式结束")
        
        return True