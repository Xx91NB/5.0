#!/usr/bin/env python3
"""
多模态匹配器 - 融合视觉和听觉特征进行匹配
"""
import numpy as np
import time
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import logging
import cv2

logger = logging.getLogger(__name__)

class MultiModalMatcher:
    """多模态匹配器"""
    
    def __init__(self, config: Optional[Dict] = None):
        """
        初始化多模态匹配器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 视觉匹配器
        self.visual_matcher = VisualFeatureMatcher(config)
        
        # 听觉匹配器
        self.audio_matcher = AudioFeatureMatcher(config)
        
        # 多模态模板库
        self.templates = {}
        self.template_features = {}
        
        # 融合模型
        self.fusion_model = FusionModel(config)
        
        # 性能统计
        self.stats = {
            'matches_performed': 0,
            'successful_matches': 0,
            'avg_processing_time': 0
        }
        
        logger.info("多模态匹配器初始化完成")
    
    def load_templates(self, templates_path: str) -> bool:
        """
        加载多模态模板
        
        Args:
            templates_path: 模板文件路径
            
        Returns:
            是否成功
        """
        try:
            path = Path(templates_path)
            if not path.exists():
                logger.error(f"模板文件不存在: {templates_path}")
                return False
            
            with open(path, 'r', encoding='utf-8') as f:
                templates_data = json.load(f)
            
            # 加载每个模板
            for template in templates_data:
                template_id = template.get('id', f"template_{len(self.templates)}")
                self.templates[template_id] = template
                
                # 提取特征
                if 'visual_features' in template:
                    self.template_features[template_id] = {
                        'visual': template['visual_features'],
                        'audio': template.get('audio_features', []),
                        'multi_modal': template.get('multi_modal_features', [])
                    }
            
            logger.info(f"加载了 {len(self.templates)} 个多模态模板")
            return True
            
        except Exception as e:
            logger.error(f"加载模板失败: {e}")
            return False
    
    def add_template(self, frame: np.ndarray, product_id: str, 
                    product_name: str, audio_text: str = ""):
        """
        添加新模板
        
        Args:
            frame: 图像帧
            product_id: 商品ID
            product_name: 商品名称
            audio_text: 音频文本
        """
        try:
            # 提取视觉特征
            visual_features = self.visual_matcher.extract_features(frame)
            
            # 提取音频特征（从文本）
            audio_features = self.audio_matcher.extract_from_text(audio_text)
            
            # 创建模板
            template_id = f"{product_id}_{int(time.time())}"
            
            template = {
                'id': template_id,
                'name': product_name,
                'product_id': product_id,
                'visual_features': visual_features,
                'audio_features': audio_features,
                'audio_text': audio_text,
                'created_at': time.time(),
                'source': 'manual'
            }
            
            # 添加到模板库
            self.templates[template_id] = template
            self.template_features[template_id] = {
                'visual': visual_features,
                'audio': audio_features,
                'multi_modal': []
            }
            
            logger.info(f"添加模板: {product_name} (ID: {template_id})")
            return template_id
            
        except Exception as e:
            logger.error(f"添加模板失败: {e}")
            return None
    
    def realtime_match(self, frame: np.ndarray, audio_data: bytes = None) -> Optional[Dict]:
        """
        实时匹配
        
        Args:
            frame: 视频帧
            audio_data: 音频数据（可选）
            
        Returns:
            匹配结果
        """
        start_time = time.time()
        
        try:
            # 1. 提取视觉特征
            visual_features = self.visual_matcher.extract_fast_features(frame)
            
            # 2. 提取音频特征（如果有音频数据）
            audio_features = None
            if audio_data:
                audio_features = self.audio_matcher.extract_features(audio_data)
            
            # 3. 匹配模板
            visual_matches = self._match_visual(visual_features)
            audio_matches = self._match_audio(audio_features) if audio_features else []
            
            # 4. 多模态融合
            fused_results = self.fusion_model.fuse_results(
                visual_matches, 
                audio_matches,
                self.templates
            )
            
            # 5. 选择最佳匹配
            best_match = None
            if fused_results:
                # 按置信度排序
                fused_results.sort(key=lambda x: x.get('fused_confidence', 0), reverse=True)
                best_match = fused_results[0]
                
                # 添加元数据
                best_match['processing_time'] = time.time() - start_time
                best_match['timestamp'] = time.time()
            
            # 更新统计
            processing_time = time.time() - start_time
            self.stats['matches_performed'] += 1
            if best_match:
                self.stats['successful_matches'] += 1
            
            self.stats['avg_processing_time'] = (
                self.stats['avg_processing_time'] * 0.9 + processing_time * 0.1
            )
            
            return best_match
            
        except Exception as e:
            logger.error(f"实时匹配失败: {e}")
            return None
    
    def match_visual_only(self, frame: np.ndarray) -> List[Dict]:
        """
        仅视觉匹配
        
        Args:
            frame: 视频帧
            
        Returns:
            匹配结果列表
        """
        try:
            visual_features = self.visual_matcher.extract_features(frame)
            matches = self._match_visual(visual_features)
            
            # 转换为标准格式
            results = []
            for match in matches:
                template_id = match.get('template_id')
                if template_id in self.templates:
                    template = self.templates[template_id]
                    
                    results.append({
                        'product_id': template.get('product_id', template_id),
                        'product_name': template.get('name', '未知'),
                        'visual_confidence': match.get('confidence', 0),
                        'audio_confidence': 0,
                        'fused_confidence': match.get('confidence', 0),
                        'match_type': 'visual_only',
                        'processing_time': match.get('processing_time', 0)
                    })
            
            return results
            
        except Exception as e:
            logger.error(f"视觉匹配失败: {e}")
            return []
    
    def _match_visual(self, features: Dict) -> List[Dict]:
        """匹配视觉特征"""
        matches = []
        
        for template_id, template_feat in self.template_features.items():
            if 'visual' in template_feat and template_feat['visual']:
                similarity = self._calculate_similarity(
                    features, 
                    template_feat['visual'],
                    'visual'
                )
                
                if similarity > self.config.get('min_confidence', 0.6):
                    matches.append({
                        'template_id': template_id,
                        'confidence': similarity,
                        'feature_type': 'visual',
                        'processing_time': 0
                    })
        
        # 按置信度排序
        matches.sort(key=lambda x: x['confidence'], reverse=True)
        return matches[:5]  # 返回前5个
    
    def _match_audio(self, features: Dict) -> List[Dict]:
        """匹配音频特征"""
        matches = []
        
        if not features:
            return matches
        
        for template_id, template_feat in self.template_features.items():
            if 'audio' in template_feat and template_feat['audio']:
                similarity = self._calculate_similarity(
                    features, 
                    template_feat['audio'],
                    'audio'
                )
                
                if similarity > self.config.get('min_confidence', 0.5):
                    matches.append({
                        'template_id': template_id,
                        'confidence': similarity,
                        'feature_type': 'audio',
                        'processing_time': 0
                    })
        
        matches.sort(key=lambda x: x['confidence'], reverse=True)
        return matches[:3]
    
    def _calculate_similarity(self, features1: Dict, features2: Dict, 
                            feature_type: str) -> float:
        """计算特征相似度"""
        if not features1 or not features2:
            return 0.0
        
        try:
            if feature_type == 'visual':
                # 视觉特征相似度计算
                # 这里可以使用余弦相似度、欧氏距离等
                if 'descriptors' in features1 and 'descriptors' in features2:
                    # 使用OpenCV进行特征匹配
                    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
                    matches = bf.match(
                        features1['descriptors'], 
                        features2['descriptors']
                    )
                    
                    if matches:
                        # 计算平均距离并转换为相似度
                        distances = [m.distance for m in matches]
                        avg_distance = np.mean(distances)
                        similarity = max(0, 1 - avg_distance / 100)
                        return similarity
            
            elif feature_type == 'audio':
                # 音频特征相似度计算
                # 这里可以使用文本相似度或声学特征相似度
                if 'text' in features1 and 'text' in features2:
                    text1 = features1['text'].lower()
                    text2 = features2['text'].lower()
                    
                    # 简单的文本相似度
                    words1 = set(text1.split())
                    words2 = set(text2.split())
                    
                    if words1 and words2:
                        intersection = len(words1.intersection(words2))
                        union = len(words1.union(words2))
                        return intersection / union if union > 0 else 0
        
        except Exception as e:
            logger.debug(f"相似度计算失败: {e}")
        
        return 0.0
    
    def get_template_count(self) -> int:
        """获取模板数量"""
        return len(self.templates)
    
    def get_template_names(self) -> List[str]:
        """获取模板名称列表"""
        return [t.get('name', '未知') for t in self.templates.values()]


class VisualFeatureMatcher:
    """视觉特征匹配器"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.detector = cv2.ORB_create(
            nfeatures=self.config.get('nfeatures', 1000),
            scaleFactor=self.config.get('scaleFactor', 1.2),
            nlevels=self.config.get('nlevels', 8)
        )
    
    def extract_features(self, image: np.ndarray) -> Dict:
        """提取视觉特征"""
        try:
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
            
            keypoints, descriptors = self.detector.detectAndCompute(gray, None)
            
            return {
                'keypoints': keypoints,
                'descriptors': descriptors,
                'keypoints_count': len(keypoints) if keypoints else 0
            }
            
        except Exception as e:
            logger.error(f"提取视觉特征失败: {e}")
            return {}
    
    def extract_fast_features(self, image: np.ndarray) -> Dict:
        """快速特征提取（用于实时）"""
        try:
            # 缩小图像以加速
            if image.shape[0] > 480 or image.shape[1] > 640:
                scale = min(480 / image.shape[0], 640 / image.shape[1])
                new_size = (int(image.shape[1] * scale), int(image.shape[0] * scale))
                image_resized = cv2.resize(image, new_size)
            else:
                image_resized = image
            
            return self.extract_features(image_resized)
            
        except Exception as e:
            logger.error(f"快速特征提取失败: {e}")
            return {}


class AudioFeatureMatcher:
    """音频特征匹配器"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
    
    def extract_features(self, audio_data: bytes) -> Dict:
        """从音频数据中提取特征"""
        try:
            # 这里可以使用Vosk进行语音识别
            # 简化版：返回空特征
            return {
                'audio_data': audio_data[:100] if audio_data else None,
                'length': len(audio_data) if audio_data else 0
            }
            
        except Exception as e:
            logger.error(f"提取音频特征失败: {e}")
            return {}
    
    def extract_from_text(self, text: str) -> Dict:
        """从文本中提取特征"""
        try:
            # 提取关键词
            keywords = self._extract_keywords(text)
            
            return {
                'text': text,
                'keywords': keywords,
                'length': len(text)
            }
            
        except Exception as e:
            logger.error(f"从文本提取特征失败: {e}")
            return {}
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词"""
        # 简单实现：按空格分割
        words = text.lower().split()
        
        # 过滤停用词
        stop_words = {'的', '了', '在', '是', '我', '有', '和', '就', 
                     '不', '人', '都', '一', '一个', '上', '也', '很', 
                     '到', '说', '要', '去', '你', '会', '着', '没有',
                     '看', '好', '自己', '这'}
        
        keywords = [w for w in words if w not in stop_words and len(w) > 1]
        return keywords[:10]  # 最多返回10个关键词


class FusionModel:
    """多模态融合模型"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        
        # 融合权重
        self.visual_weight = self.config.get('visual_weight', 0.6)
        self.audio_weight = self.config.get('audio_weight', 0.4)
    
    def fuse_results(self, visual_matches: List[Dict], audio_matches: List[Dict],
                    templates: Dict) -> List[Dict]:
        """
        融合视觉和听觉匹配结果
        
        Args:
            visual_matches: 视觉匹配结果
            audio_matches: 听觉匹配结果
            templates: 模板库
            
        Returns:
            融合后的结果
        """
        fused_results = []
        
        # 创建匹配结果字典
        visual_dict = {m['template_id']: m['confidence'] for m in visual_matches}
        audio_dict = {m['template_id']: m['confidence'] for m in audio_matches}
        
        # 所有候选模板
        all_template_ids = set(list(visual_dict.keys()) + list(audio_dict.keys()))
        
        for template_id in all_template_ids:
            template = templates.get(template_id)
            if not template:
                continue
            
            visual_conf = visual_dict.get(template_id, 0)
            audio_conf = audio_dict.get(template_id, 0)
            
            # 计算融合置信度
            if visual_conf > 0 and audio_conf > 0:
                # 两者都有匹配
                fused_conf = (visual_conf * self.visual_weight + 
                             audio_conf * self.audio_weight)
                alignment_score = min(visual_conf, audio_conf)
            elif visual_conf > 0:
                # 只有视觉匹配
                fused_conf = visual_conf * 0.8  # 降低权重
                alignment_score = 0
            elif audio_conf > 0:
                # 只有听觉匹配
                fused_conf = audio_conf * 0.7  # 降低权重
                alignment_score = 0
            else:
                continue
            
            # 创建融合结果
            fused_result = {
                'product_id': template.get('product_id', template_id),
                'product_name': template.get('name', '未知'),
                'template_id': template_id,
                'visual_confidence': visual_conf,
                'audio_confidence': audio_conf,
                'fused_confidence': fused_conf,
                'alignment_score': alignment_score,
                'match_type': 'multi_modal' if visual_conf > 0 and audio_conf > 0 else 'single_modal'
            }
            
            fused_results.append(fused_result)
        
        # 按融合置信度排序
        fused_results.sort(key=lambda x: x['fused_confidence'], reverse=True)
        
        return fused_results