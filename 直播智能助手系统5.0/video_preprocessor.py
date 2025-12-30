#!/usr/bin/env python3
"""
视频预处理器 - 从回放视频中学习商品特征
"""
import cv2
import numpy as np
import time
import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import logging

logger = logging.getLogger(__name__)

class VideoPreprocessor:
    """视频预处理器"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化视频预处理器
        
        Args:
            config_path: 配置文件路径
        """
        self.config = self._load_config(config_path)
        
        # 初始化组件
        self.frame_extractor = FrameExtractor(self.config)
        self.audio_extractor = AudioExtractor(self.config)
        self.feature_extractor = FeatureExtractor(self.config)
        
        logger.info("视频预处理器初始化完成")
    
    def _load_config(self, config_path: Optional[str]) -> Dict:
        """加载配置"""
        default_config = {
            'video_processing': {
                'keyframe_interval': 1.0,  # 关键帧间隔（秒）
                'min_scene_change': 0.3,   # 场景变化阈值
                'max_frames_per_video': 1000,
                'resolution': [640, 480]
            },
            'audio_processing': {
                'extract_audio': True,
                'sample_rate': 16000,
                'speech_recognition': True
            },
            'feature_extraction': {
                'visual': True,
                'audio': True,
                'text': True
            },
            'output': {
                'save_frames': True,
                'save_features': True,
                'output_dir': 'data/processed_videos'
            }
        }
        
        if config_path and Path(config_path).exists():
            try:
                import yaml
                with open(config_path, 'r', encoding='utf-8') as f:
                    user_config = yaml.safe_load(f)
                
                # 合并配置
                for key, value in user_config.items():
                    if key in default_config:
                        default_config[key].update(value)
                    else:
                        default_config[key] = value
                        
            except Exception as e:
                logger.warning(f"加载配置文件失败: {e}")
        
        return default_config
    
    def process_video(self, video_path: str, product_name: Optional[str] = None) -> Dict:
        """
        处理单个视频
        
        Args:
            video_path: 视频文件路径
            product_name: 商品名称（可选）
            
        Returns:
            处理结果
        """
        start_time = time.time()
        
        logger.info(f"开始处理视频: {video_path}")
        
        # 验证视频文件
        if not Path(video_path).exists():
            logger.error(f"视频文件不存在: {video_path}")
            return {}
        
        # 1. 提取关键帧
        frames_data = self.frame_extractor.extract_keyframes(video_path)
        
        if not frames_data or 'keyframes' not in frames_data:
            logger.error(f"无法从视频中提取关键帧: {video_path}")
            return {}
        
        # 2. 提取音频
        audio_data = {}
        if self.config['audio_processing']['extract_audio']:
            audio_data = self.audio_extractor.extract_audio(video_path)
        
        # 3. 语音识别（如果启用）
        voice_text = {}
        if (self.config['audio_processing']['speech_recognition'] and 
            audio_data.get('audio_file')):
            voice_text = self.audio_extractor.transcribe_audio(audio_data['audio_file'])
        
        # 4. 提取特征
        features = self.feature_extractor.extract_features(
            frames_data, 
            audio_data,
            voice_text
        )
        
        # 5. 对齐画面和语音
        alignment = self._align_frames_voice(frames_data, voice_text)
        
        # 6. 创建处理结果
        result = {
            'video_path': video_path,
            'product_name': product_name or Path(video_path).stem,
            'video_info': {
                'duration': frames_data.get('duration', 0),
                'fps': frames_data.get('fps', 0),
                'resolution': frames_data.get('resolution', [0, 0]),
                'total_frames': frames_data.get('total_frames', 0)
            },
            'keyframes': {
                'count': len(frames_data['keyframes']),
                'indices': [f['index'] for f in frames_data['keyframes']],
                'timestamps': [f['timestamp'] for f in frames_data['keyframes']]
            },
            'audio': {
                'has_audio': bool(audio_data),
                'duration': audio_data.get('duration', 0),
                'sample_rate': audio_data.get('sample_rate', 0)
            },
            'voice': {
                'has_text': bool(voice_text),
                'segments': voice_text.get('segments', []),
                'full_text': voice_text.get('text', '')
            },
            'features': features,
            'alignment': alignment,
            'processing_info': {
                'start_time': start_time,
                'end_time': time.time(),
                'processing_time': time.time() - start_time
            }
        }
        
        # 7. 保存结果
        self._save_processing_result(result)
        
        logger.info(f"视频处理完成: {video_path}")
        logger.info(f"  关键帧: {result['keyframes']['count']}")
        logger.info(f"  音频时长: {result['audio']['duration']:.1f}秒")
        logger.info(f"  语音文本: {len(result['voice']['full_text'])}字符")
        
        return result
    
    def batch_process_videos(self, video_dir: str) -> List[Dict]:
        """
        批量处理视频
        
        Args:
            video_dir: 视频目录路径
            
        Returns:
            处理结果列表
        """
        video_dir_path = Path(video_dir)
        if not video_dir_path.exists():
            logger.error(f"视频目录不存在: {video_dir}")
            return []
        
        # 查找视频文件
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv']
        video_files = []
        
        for ext in video_extensions:
            video_files.extend(video_dir_path.glob(f"*{ext}"))
            video_files.extend(video_dir_path.glob(f"*{ext.upper()}"))
        
        logger.info(f"找到 {len(video_files)} 个视频文件")
        
        results = []
        processed_count = 0
        
        for video_file in video_files:
            try:
                logger.info(f"处理 [{processed_count+1}/{len(video_files)}]: {video_file.name}")
                
                result = self.process_video(str(video_file))
                
                if result:
                    results.append(result)
                    processed_count += 1
                    
                    # 进度报告
                    logger.info(f"  ✅ 完成: {video_file.name}")
                else:
                    logger.warning(f"  ⚠️  跳过: {video_file.name} (处理失败)")
                    
            except Exception as e:
                logger.error(f"处理视频失败 {video_file}: {e}")
        
        # 生成批量处理报告
        batch_report = self._generate_batch_report(results)
        
        logger.info(f"批量处理完成! 成功处理 {processed_count}/{len(video_files)} 个视频")
        
        return results
    
    def create_multi_modal_template(self, video_path: str) -> Dict:
        """
        从视频创建多模态模板
        
        Args:
            video_path: 视频路径
            
        Returns:
            多模态模板
        """
        # 处理视频
        processing_result = self.process_video(video_path)
        
        if not processing_result:
            logger.error(f"无法从视频创建模板: {video_path}")
            return {}
        
        # 创建模板ID
        video_hash = hashlib.md5(video_path.encode()).hexdigest()[:8]
        template_id = f"template_{video_hash}_{int(time.time())}"
        
        # 构建多模态模板
        template = {
            'id': template_id,
            'name': processing_result['product_name'],
            'video_source': video_path,
            'video_info': processing_result['video_info'],
            
            # 视觉模板
            'visual_templates': [],
            # 听觉模板
            'audio_templates': [],
            # 多模态模板
            'multi_modal_templates': [],
            
            # 原始特征
            'features': processing_result['features'],
            'alignment': processing_result['alignment'],
            
            # 元数据
            'created_at': time.time(),
            'updated_at': time.time(),
            'version': '1.0'
        }
        
        # 提取视觉模板
        if 'visual' in processing_result['features']:
            for i, frame_feat in enumerate(processing_result['features']['visual']):
                if i < 10:  # 最多取10个关键帧
                    template['visual_templates'].append({
                        'id': f"{template_id}_visual_{i}",
                        'frame_index': frame_feat.get('frame_index', i),
                        'timestamp': frame_feat.get('timestamp', 0),
                        'feature_vector': frame_feat.get('feature', []),
                        'confidence': 1.0,
                        'type': 'keyframe'
                    })
        
        # 提取听觉模板
        if 'audio' in processing_result['features']:
            for i, audio_feat in enumerate(processing_result['features']['audio']):
                if i < 5:  # 最多取5个音频片段
                    template['audio_templates'].append({
                        'id': f"{template_id}_audio_{i}",
                        'text': audio_feat.get('text', ''),
                        'keywords': audio_feat.get('keywords', []),
                        'feature_vector': audio_feat.get('feature', []),
                        'start_time': audio_feat.get('start_time', 0),
                        'end_time': audio_feat.get('end_time', 0),
                        'confidence': 1.0,
                        'type': 'speech_segment'
                    })
        
        # 创建多模态模板（视觉+听觉对齐）
        template['multi_modal_templates'] = self._create_aligned_templates(
            template['visual_templates'],
            template['audio_templates'],
            processing_result['alignment']
        )
        
        # 保存模板
        self._save_template(template)
        
        logger.info(f"创建多模态模板: {template['name']} (ID: {template_id})")
        
        return template
    
    def _align_frames_voice(self, frames_data: Dict, voice_text: Dict) -> Dict:
        """对齐画面和语音"""
        alignment = {
            'aligned_segments': [],
            'alignment_score': 0,
            'method': 'temporal'
        }
        
        if not frames_data.get('keyframes') or not voice_text.get('segments'):
            return alignment
        
        keyframes = frames_data['keyframes']
        voice_segments = voice_text['segments']
        
        aligned_segments = []
        
        # 简单的时间戳对齐
        for segment in voice_segments:
            segment_start = segment.get('start', 0)
            segment_end = segment.get('end', 0)
            
            # 查找时间戳接近的关键帧
            matching_frames = []
            for frame in keyframes:
                frame_time = frame.get('timestamp', 0)
                
                if segment_start <= frame_time <= segment_end:
                    matching_frames.append({
                        'frame_index': frame.get('index'),
                        'timestamp': frame_time,
                        'time_diff': abs(frame_time - segment_start)
                    })
            
            if matching_frames:
                # 选择最接近的关键帧
                best_frame = min(matching_frames, key=lambda x: x['time_diff'])
                
                aligned_segments.append({
                    'voice_segment': segment,
                    'keyframe': best_frame,
                    'alignment_confidence': max(0, 1 - best_frame['time_diff'] / 2.0)
                })
        
        alignment['aligned_segments'] = aligned_segments
        
        if aligned_segments:
            alignment['alignment_score'] = np.mean([
                seg['alignment_confidence'] for seg in aligned_segments
            ])
        
        return alignment
    
    def _create_aligned_templates(self, visual_templates: List[Dict], 
                                audio_templates: List[Dict],
                                alignment: Dict) -> List[Dict]:
        """创建对齐的多模态模板"""
        multi_modal_templates = []
        
        aligned_segments = alignment.get('aligned_segments', [])
        
        for segment in aligned_segments:
            # 查找对应的视觉模板
            keyframe = segment.get('keyframe', {})
            frame_index = keyframe.get('frame_index')
            
            visual_template = None
            for vt in visual_templates:
                if vt.get('frame_index') == frame_index:
                    visual_template = vt
                    break
            
            # 查找对应的听觉模板
            voice_segment = segment.get('voice_segment', {})
            segment_text = voice_segment.get('text', '')
            
            audio_template = None
            for at in audio_templates:
                if at.get('text') == segment_text:
                    audio_template = at
                    break
            
            if visual_template and audio_template:
                # 创建多模态模板
                mm_id = f"{visual_template['id']}_{audio_template['id']}"
                
                multi_modal_templates.append({
                    'id': mm_id,
                    'visual_template_id': visual_template['id'],
                    'audio_template_id': audio_template['id'],
                    'visual_feature': visual_template['feature_vector'],
                    'audio_feature': audio_template['feature_vector'],
                    'alignment_confidence': segment.get('alignment_confidence', 0),
                    'timestamp': keyframe.get('timestamp', 0),
                    'type': 'aligned_multi_modal'
                })
        
        return multi_modal_templates
    
    def _save_processing_result(self, result: Dict):
        """保存处理结果"""
        try:
            output_dir = Path(self.config['output']['output_dir'])
            output_dir.mkdir(parents=True, exist_ok=True)
            
            video_name = Path(result['video_path']).stem
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            
            # 保存JSON结果
            result_file = output_dir / f"{video_name}_{timestamp}.json"
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            
            # 保存关键帧图像（如果启用）
            if self.config['output']['save_frames']:
                frames_dir = output_dir / video_name / "frames"
                frames_dir.mkdir(parents=True, exist_ok=True)
                
                for i, frame_data in enumerate(result.get('keyframes', {}).get('frames', [])):
                    frame = frame_data.get('frame')
                    if frame is not None:
                        frame_file = frames_dir / f"frame_{i:04d}.jpg"
                        cv2.imwrite(str(frame_file), frame)
            
            logger.debug(f"处理结果已保存: {result_file}")
            
        except Exception as e:
            logger.error(f"保存处理结果失败: {e}")
    
    def _save_template(self, template: Dict):
        """保存模板"""
        try:
            templates_dir = Path("data/multi_modal_templates")
            templates_dir.mkdir(parents=True, exist_ok=True)
            
            template_file = templates_dir / f"{template['id']}.json"
            
            with open(template_file, 'w', encoding='utf-8') as f:
                json.dump(template, f, indent=2, ensure_ascii=False)
            
            logger.debug(f"模板已保存: {template_file}")
            
        except Exception as e:
            logger.error(f"保存模板失败: {e}")
    
    def _generate_batch_report(self, results: List[Dict]) -> Dict:
        """生成批量处理报告"""
        if not results:
            return {}
        
        total_videos = len(results)
        total_frames = sum(r['keyframes']['count'] for r in results)
        total_audio = sum(1 for r in results if r['audio']['has_audio'])
        total_voice = sum(1 for r in results if r['voice']['has_text'])
        
        processing_times = [r['processing_info']['processing_time'] for r in results]
        avg_processing_time = np.mean(processing_times) if processing_times else 0
        
        product_names = [r['product_name'] for r in results]
        unique_products = len(set(product_names))
        
        report = {
            'batch_info': {
                'total_videos': total_videos,
                'unique_products': unique_products,
                'total_frames': total_frames,
                'videos_with_audio': total_audio,
                'videos_with_voice': total_voice,
                'avg_processing_time': avg_processing_time,
                'total_processing_time': sum(processing_times),
                'processing_date': time.strftime("%Y-%m-%d %H:%M:%S")
            },
            'video_list': [
                {
                    'video_path': r['video_path'],
                    'product_name': r['product_name'],
                    'frames': r['keyframes']['count'],
                    'has_audio': r['audio']['has_audio'],
                    'has_voice': r['voice']['has_text'],
                    'processing_time': r['processing_info']['processing_time']
                }
                for r in results
            ]
        }
        
        # 保存报告
        report_dir = Path(self.config['output']['output_dir']) / "reports"
        report_dir.mkdir(parents=True, exist_ok=True)
        
        report_file = report_dir / f"batch_report_{int(time.time())}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"批量处理报告已保存: {report_file}")
        
        return report


class FrameExtractor:
    """关键帧提取器"""
    
    def __init__(self, config: Dict):
        self.config = config['video_processing']
    
    def extract_keyframes(self, video_path: str) -> Dict:
        """提取关键帧"""
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            logger.error(f"无法打开视频: {video_path}")
            return {}
        
        # 获取视频信息
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps if fps > 0 else 0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        keyframe_interval = self.config.get('keyframe_interval', 1.0)
        frames_per_second = self.config.get('frames_per_second', 1)
        
        keyframes = []
        frame_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_time = frame_count / fps
            
            # 按时间间隔提取关键帧
            if frame_count % int(fps / frames_per_second) == 0:
                # 调整分辨率
                target_res = self.config.get('resolution', [640, 480])
                if frame.shape[1] > target_res[0] or frame.shape[0] > target_res[1]:
                    scale = min(target_res[0] / frame.shape[1], 
                              target_res[1] / frame.shape[0])
                    new_size = (int(frame.shape[1] * scale), 
                              int(frame.shape[0] * scale))
                    frame = cv2.resize(frame, new_size)
                
                keyframes.append({
                    'index': frame_count,
                    'timestamp': frame_time,
                    'frame': frame.copy(),
                    'width': frame.shape[1],
                    'height': frame.shape[0]
                })
            
            frame_count += 1
            
            # 限制最大帧数
            max_frames = self.config.get('max_frames_per_video', 1000)
            if frame_count >= max_frames:
                break
        
        cap.release()
        
        return {
            'keyframes': keyframes,
            'total_frames': frame_count,
            'duration': duration,
            'fps': fps,
            'resolution': [width, height],
            'video_path': video_path
        }


class AudioExtractor:
    """音频提取器"""
    
    def __init__(self, config: Dict):
        self.config = config['audio_processing']
    
    def extract_audio(self, video_path: str) -> Dict:
        """从视频中提取音频"""
        # 简化实现：返回基本信息
        # 实际实现可以使用moviepy或ffmpeg提取音频
        
        return {
            'video_path': video_path,
            'has_audio': True,
            'duration': 0,  # 需要实际计算
            'sample_rate': self.config.get('sample_rate', 16000)
        }
    
    def transcribe_audio(self, audio_file: str) -> Dict:
        """语音识别"""
        # 简化实现：返回空文本
        # 实际实现可以使用Vosk或其他语音识别引擎
        
        return {
            'audio_file': audio_file,
            'has_text': False,
            'text': '',
            'segments': []
        }


class FeatureExtractor:
    """特征提取器"""
    
    def __init__(self, config: Dict):
        self.config = config['feature_extraction']
    
    def extract_features(self, frames_data: Dict, audio_data: Dict, 
                        voice_text: Dict) -> Dict:
        """提取特征"""
        features = {}
        
        # 视觉特征
        if self.config.get('visual', True):
            features['visual'] = self._extract_visual_features(frames_data)
        
        # 音频特征
        if self.config.get('audio', True):
            features['audio'] = self._extract_audio_features(audio_data)
        
        # 文本特征
        if self.config.get('text', True):
            features['text'] = self._extract_text_features(voice_text)
        
        return features
    
    def _extract_visual_features(self, frames_data: Dict) -> List[Dict]:
        """提取视觉特征"""
        features = []
        
        if 'keyframes' not in frames_data:
            return features
        
        # 使用ORB提取特征
        orb = cv2.ORB_create(nfeatures=500)
        
        for i, frame_info in enumerate(frames_data['keyframes']):
            frame = frame_info.get('frame')
            if frame is None:
                continue
            
            # 转换为灰度图
            if len(frame.shape) == 3:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            else:
                gray = frame
            
            # 提取特征
            keypoints, descriptors = orb.detectAndCompute(gray, None)
            
            # 转换为可序列化的格式
            if descriptors is not None:
                descriptors_serializable = descriptors.tolist()
            else:
                descriptors_serializable = []
            
            features.append({
                'frame_index': frame_info.get('index', i),
                'timestamp': frame_info.get('timestamp', 0),
                'keypoints_count': len(keypoints) if keypoints else 0,
                'descriptors': descriptors_serializable,
                'feature_type': 'orb'
            })
        
        return features
    
    def _extract_audio_features(self, audio_data: Dict) -> List[Dict]:
        """提取音频特征"""
        # 简化实现：返回空特征
        return []
    
    def _extract_text_features(self, voice_text: Dict) -> List[Dict]:
        """提取文本特征"""
        features = []
        
        if not voice_text.get('has_text', False):
            return features
        
        text = voice_text.get('text', '')
        if not text:
            return features
        
        # 简单分词
        words = text.split()
        
        features.append({
            'text': text,
            'word_count': len(words),
            'char_count': len(text),
            'words': words[:50],  # 限制数量
            'feature_type': 'text_basic'
        })
        
        return features