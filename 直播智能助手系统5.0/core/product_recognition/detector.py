#!/usr/bin/env python3
"""
商品检测器 - 核心检测功能
"""
import cv2
import numpy as np
import time
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import logging

logger = logging.getLogger(__name__)

class ProductDetector:
    """商品检测器"""
    
    def __init__(self, config: Optional[Dict] = None):
        """
        初始化商品检测器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 特征检测器
        self._init_detector()
        
        # 特征匹配器
        self._init_matcher()
        
        # 模板管理
        self.templates = {}
        self.template_info = {}
        
        # 性能统计
        self.stats = {
            'frames_processed': 0,
            'detections_found': 0,
            'avg_processing_time': 0,
            'last_detection_time': 0
        }
        
        logger.info("商品检测器初始化完成")
    
    def _init_detector(self):
        """初始化特征检测器"""
        detector_config = self.config.get('detector', {})
        method = detector_config.get('method', 'orb')
        
        try:
            if method == 'orb':
                self.detector = cv2.ORB_create(
                    nfeatures=detector_config.get('nfeatures', 1000),
                    scaleFactor=detector_config.get('scale_factor', 1.2),
                    nlevels=detector_config.get('nlevels', 8)
                )
            elif method == 'sift':
                self.detector = cv2.SIFT_create(
                    nfeatures=detector_config.get('nfeatures', 1000)
                )
            elif method == 'brisk':
                self.detector = cv2.BRISK_create()
            elif method == 'akaze':
                self.detector = cv2.AKAZE_create()
            else:
                logger.warning(f"未知的检测器方法: {method}，使用默认ORB")
                self.detector = cv2.ORB_create()
            
            logger.info(f"使用特征检测器: {method}")
            
        except Exception as e:
            logger.error(f"初始化检测器失败: {e}")
            self.detector = cv2.ORB_create()
    
    def _init_matcher(self):
        """初始化特征匹配器"""
        matcher_config = self.config.get('matcher', {})
        matcher_type = matcher_config.get('type', 'bf')
        
        try:
            if matcher_type == 'bf':
                # 暴力匹配器
                if self.detector.getDefaultName() in ['ORB', 'BRISK']:
                    norm_type = cv2.NORM_HAMMING
                else:
                    norm_type = cv2.NORM_L2
                
                cross_check = matcher_config.get('cross_check', True)
                self.matcher = cv2.BFMatcher(norm_type, crossCheck=cross_check)
                
            elif matcher_type == 'flann':
                # FLANN匹配器
                if self.detector.getDefaultName() in ['ORB', 'BRISK']:
                    # ORB/BRISK使用LSH
                    index_params = dict(algorithm=6,  # LSH
                                        table_number=6,
                                        key_size=12,
                                        multi_probe_level=1)
                else:
                    # SIFT/AKAZE使用KDTree
                    index_params = dict(algorithm=1, trees=5)
                
                search_params = dict(checks=50)
                self.matcher = cv2.FlannBasedMatcher(index_params, search_params)
            
            logger.info(f"使用特征匹配器: {matcher_type}")
            
        except Exception as e:
            logger.error(f"初始化匹配器失败: {e}")
            self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    
    def load_templates(self, template_dir: str) -> int:
        """
        从目录加载商品模板
        
        Args:
            template_dir: 模板目录路径
            
        Returns:
            加载的模板数量
        """
        template_path = Path(template_dir)
        if not template_path.exists():
            logger.error(f"模板目录不存在: {template_dir}")
            return 0
        
        count = 0
        template_config = self.config.get('templates', {})
        min_matches = template_config.get('min_matches', 10)
        
        # 支持的图像格式
        extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.webp']
        
        for ext in extensions:
            for img_file in template_path.glob(f"*{ext}"):
                try:
                    # 读取图像
                    img = cv2.imread(str(img_file), cv2.IMREAD_COLOR)
                    if img is None:
                        logger.warning(f"无法读取图像: {img_file}")
                        continue
                    
                    # 提取特征
                    kp, des = self.extract_features(img)
                    
                    if des is None or len(kp) < min_matches:
                        logger.warning(f"图像特征不足: {img_file} ({len(kp)}个特征点)")
                        continue
                    
                    # 保存模板
                    name = img_file.stem
                    self.templates[name] = {
                        'keypoints': kp,
                        'descriptors': des,
                        'image': img,
                        'file': str(img_file),
                        'features_count': len(kp),
                        'timestamp': time.time()
                    }
                    
                    count += 1
                    logger.info(f"加载模板: {name} - {len(kp)}个特征点")
                    
                except Exception as e:
                    logger.error(f"加载模板失败 {img_file}: {e}")
        
        # 加载模板信息
        info_file = template_path / "templates_info.json"
        if info_file.exists():
            try:
                with open(info_file, 'r', encoding='utf-8') as f:
                    self.template_info = json.load(f)
                logger.info(f"加载模板信息: {len(self.template_info)}条记录")
            except Exception as e:
                logger.error(f"加载模板信息失败: {e}")
        
        logger.info(f"共加载 {count} 个商品模板")
        return count
    
    def extract_features(self, image: np.ndarray) -> Tuple[Optional[List], Optional[np.ndarray]]:
        """
        提取图像特征
        
        Args:
            image: 输入图像
            
        Returns:
            (keypoints, descriptors)
        """
        try:
            # 转换为灰度图
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
            
            # 预处理
            processed = self._preprocess_image(gray)
            
            # 提取特征
            keypoints, descriptors = self.detector.detectAndCompute(processed, None)
            
            return keypoints, descriptors
            
        except Exception as e:
            logger.error(f"提取特征失败: {e}")
            return None, None
    
    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        预处理图像
        
        Args:
            image: 输入图像
            
        Returns:
            预处理后的图像
        """
        processing_config = self.config.get('processing', {})
        result = image.copy()
        
        try:
            # 调整大小
            if processing_config.get('resize'):
                target_size = processing_config['resize']
                if len(target_size) >= 2:
                    result = cv2.resize(result, (target_size[0], target_size[1]))
            
            # 去噪
            if processing_config.get('denoise', True):
                result = cv2.fastNlMeansDenoising(result, None, 10, 7, 21)
            
            # 增强对比度
            if processing_config.get('enhance_contrast', True):
                # 使用CLAHE
                clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
                result = clahe.apply(result)
            
            # 自适应阈值
            if processing_config.get('adaptive_threshold', False):
                result = cv2.adaptiveThreshold(result, 255, 
                                              cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                              cv2.THRESH_BINARY, 11, 2)
            
        except Exception as e:
            logger.warning(f"图像预处理失败: {e}")
        
        return result
    
    def detect(self, image: np.ndarray, min_confidence: float = 0.0) -> Dict:
        """
        检测图像中的商品
        
        Args:
            image: 输入图像
            min_confidence: 最小置信度阈值
            
        Returns:
            检测结果字典
        """
        start_time = time.time()
        
        try:
            # 提取特征
            kp, des = self.extract_features(image)
            
            if des is None or len(kp) == 0:
                return {
                    'success': False,
                    'matches': [],
                    'keypoints_count': 0,
                    'processing_time': time.time() - start_time,
                    'message': '未检测到特征点'
                }
            
            # 匹配模板
            matches_found = self._match_templates(des, min_confidence)
            
            # 更新统计
            self.stats['frames_processed'] += 1
            if matches_found:
                self.stats['detections_found'] += 1
                self.stats['last_detection_time'] = time.time()
            
            processing_time = time.time() - start_time
            self.stats['avg_processing_time'] = (
                self.stats['avg_processing_time'] * 0.9 + processing_time * 0.1
            )
            
            return {
                'success': True,
                'matches': matches_found,
                'keypoints_count': len(kp),
                'processing_time': processing_time,
                'template_count': len(self.templates)
            }
            
        except Exception as e:
            logger.error(f"商品检测失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'processing_time': time.time() - start_time
            }
    
    def _match_templates(self, descriptors: np.ndarray, min_confidence: float) -> List[Dict]:
        """
        匹配所有模板
        
        Args:
            descriptors: 查询描述符
            min_confidence: 最小置信度
            
        Returns:
            匹配结果列表
        """
        matches_found = []
        template_config = self.config.get('templates', {})
        min_matches = template_config.get('min_matches', 10)
        match_ratio = template_config.get('match_ratio', 0.75)
        
        for name, template in self.templates.items():
            try:
                # 匹配特征
                if self.matcher.__class__.__name__ == 'BFMatcher' and getattr(self.matcher, 'crossCheck', False):
                    # BFMatcher with crossCheck
                    matches = self.matcher.match(descriptors, template['descriptors'])
                else:
                    # FLANN or BF without crossCheck
                    matches = self.matcher.knnMatch(descriptors, template['descriptors'], k=2)
                    
                    # 应用比率测试
                    good_matches = []
                    for match_pair in matches:
                        if len(match_pair) >= 2:
                            m, n = match_pair
                            if m.distance < match_ratio * n.distance:
                                good_matches.append(m)
                    matches = good_matches
                
                # 计算匹配质量
                if len(matches) >= min_matches:
                    # 计算平均距离
                    distances = [m.distance for m in matches]
                    avg_distance = np.mean(distances)
                    
                    # 转换为置信度（0-1）
                    max_distance = 100 if self.detector.getDefaultName() in ['ORB', 'BRISK'] else 300
                    confidence = max(0, 1 - (avg_distance / max_distance))
                    
                    # 应用质量阈值
                    if confidence >= min_confidence:
                        matches_found.append({
                            'name': name,
                            'confidence': float(confidence),
                            'match_count': len(matches),
                            'avg_distance': float(avg_distance),
                            'features_count': template['features_count'],
                            'file': template['file'],
                            'keypoints': matches[:20]  # 保留前20个匹配点用于可视化
                        })
                        
            except Exception as e:
                logger.warning(f"匹配模板 {name} 失败: {e}")
        
        # 按置信度排序
        matches_found.sort(key=lambda x: x['confidence'], reverse=True)
        
        return matches_found
    
    def add_template(self, image: np.ndarray, name: str, metadata: Optional[Dict] = None) -> bool:
        """
        添加新商品模板
        
        Args:
            image: 模板图像
            name: 商品名称
            metadata: 元数据
            
        Returns:
            是否成功
        """
        try:
            # 提取特征
            kp, des = self.extract_features(image)
            
            if des is None or len(kp) == 0:
                logger.warning(f"无法为 {name} 提取特征")
                return False
            
            # 检查是否已存在
            if name in self.templates:
                logger.warning(f"模板 {name} 已存在，将被覆盖")
            
            # 保存模板
            timestamp = time.time()
            self.templates[name] = {
                'keypoints': kp,
                'descriptors': des,
                'image': image,
                'file': f"手动添加_{name}",
                'features_count': len(kp),
                'timestamp': timestamp,
                'metadata': metadata or {}
            }
            
            # 保存模板信息
            self.template_info[name] = {
                'name': name,
                'created_at': timestamp,
                'updated_at': timestamp,
                'features_count': len(kp),
                'metadata': metadata or {}
            }
            
            # 保存到文件
            template_dir = Path(self.config.get('paths', {}).get('templates', {}).get('images', 'data/images_material'))
            template_dir.mkdir(parents=True, exist_ok=True)
            
            # 保存图像
            timestamp_str = time.strftime("%Y%m%d_%H%M%S")
            filename = template_dir / f"{name}_{timestamp_str}.jpg"
            cv2.imwrite(str(filename), image)
            
            # 更新文件路径
            self.templates[name]['file'] = str(filename)
            
            # 保存模板信息到JSON
            info_file = template_dir / "templates_info.json"
            with open(info_file, 'w', encoding='utf-8') as f:
                json.dump(self.template_info, f, indent=2, ensure_ascii=False)
            
            logger.info(f"添加新模板: {name} - {len(kp)}个特征点")
            return True
            
        except Exception as e:
            logger.error(f"添加模板失败: {e}")
            return False
    
    def remove_template(self, name: str) -> bool:
        """
        移除商品模板
        
        Args:
            name: 模板名称
            
        Returns:
            是否成功
        """
        if name not in self.templates:
            logger.warning(f"模板 {name} 不存在")
            return False
        
        try:
            # 从内存中移除
            del self.templates[name]
            
            if name in self.template_info:
                del self.template_info[name]
            
            # 保存更新后的模板信息
            template_dir = Path(self.config.get('paths', {}).get('templates', {}).get('images', 'data/images_material'))
            info_file = template_dir / "templates_info.json"
            
            if info_file.exists():
                with open(info_file, 'w', encoding='utf-8') as f:
                    json.dump(self.template_info, f, indent=2, ensure_ascii=False)
            
            logger.info(f"移除模板: {name}")
            return True
            
        except Exception as e:
            logger.error(f"移除模板失败: {e}")
            return False
    
    def draw_detection(self, image: np.ndarray, matches: List[Dict]) -> np.ndarray:
        """
        在图像上绘制检测结果
        
        Args:
            image: 原始图像
            matches: 匹配结果
            
        Returns:
            绘制后的图像
        """
        result = image.copy()
        
        if not matches:
            # 没有匹配时显示状态
            h, w = image.shape[:2]
            cv2.putText(result, "未检测到商品", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            return result
        
        # 绘制最佳匹配
        best_match = matches[0]
        confidence = best_match['confidence']
        name = best_match['name']
        
        # 根据置信度选择颜色
        if confidence > 0.8:
            color = (0, 255, 0)  # 绿色
        elif confidence > 0.5:
            color = (0, 255, 255)  # 黄色
        else:
            color = (0, 0, 255)  # 红色
        
        # 绘制边框
        h, w = image.shape[:2]
        cv2.rectangle(result, (10, 10), (w - 10, h - 10), color, 2)
        
        # 绘制文本
        text = f"{name}: {confidence:.2f}"
        cv2.putText(result, text, (20, 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)
        
        # 绘制匹配点（如果有）
        if 'keypoints' in best_match and best_match['keypoints']:
            try:
                # 绘制匹配点
                for match in best_match['keypoints'][:10]:  # 只绘制前10个点
                    if hasattr(match, 'queryIdx'):
                        # 对于DMatch对象
                        query_idx = match.queryIdx
                        train_idx = match.trainIdx
                        
                        # 获取关键点位置
                        kp_query = self.current_keypoints[query_idx]
                        kp_train = self.templates[name]['keypoints'][train_idx]
                        
                        x1, y1 = int(kp_query.pt[0]), int(kp_query.pt[1])
                        x2, y2 = int(kp_train.pt[0]), int(kp_train.pt[1])
                        
                        # 绘制点
                        cv2.circle(result, (x1, y1), 5, (255, 0, 0), -1)
                        cv2.line(result, (x1, y1), (x2, y2), (0, 255, 0), 1)
            except Exception as e:
                logger.debug(f"绘制匹配点时出错: {e}")
        
        # 显示匹配数量
        match_text = f"匹配: {len(matches)}个商品"
        cv2.putText(result, match_text, (20, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        return result
    
    def get_template_count(self) -> int:
        """获取模板数量"""
        return len(self.templates)
    
    def get_template_names(self) -> List[str]:
        """获取所有模板名称"""
        return list(self.templates.keys())
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        return self.stats.copy()
    
    def save_state(self, path: str):
        """
        保存检测器状态
        
        Args:
            path: 保存路径
        """
        try:
            state = {
                'templates_count': len(self.templates),
                'template_info': self.template_info,
                'stats': self.stats,
                'config': self.config,
                'timestamp': time.time()
            }
            
            state_path = Path(path)
            state_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(state_path, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
            
            logger.info(f"检测器状态已保存到: {path}")
            
        except Exception as e:
            logger.error(f"保存状态失败: {e}")
    
    def load_state(self, path: str) -> bool:
        """
        加载检测器状态
        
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
            
            # 加载模板信息
            if 'template_info' in state:
                self.template_info = state['template_info']
            
            # 加载统计
            if 'stats' in state:
                self.stats.update(state['stats'])
            
            logger.info(f"检测器状态已从 {path} 加载")
            return True
            
        except Exception as e:
            logger.error(f"加载状态失败: {e}")
            return False