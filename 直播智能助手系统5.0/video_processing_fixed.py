# video_processing_fixed.py
"""
修复版视频处理系统
解决JSON序列化问题和音频提取问题
"""
import os
import sys
import cv2
import numpy as np
import json
import time
import logging
from datetime import datetime
from pathlib import Path
import shutil
import subprocess
from collections import defaultdict
import wave

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class NumpyEncoder(json.JSONEncoder):
    """自定义JSON编码器，处理NumPy类型"""
    def default(self, obj):
        if isinstance(obj, (np.integer, np.int32, np.int64)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float32, np.float64)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, np.bool_):
            return bool(obj)
        elif isinstance(obj, np.void):
            return None
        else:
            return super().default(obj)


class VideoProcessor:
    """视频处理器 - 提取视频帧和音频"""
    
    def __init__(self, video_path, output_dir):
        self.video_path = video_path
        self.output_dir = output_dir
        self.video_name = Path(video_path).stem
        self.cap = None
        self.video_info = {}
        
        # 创建输出目录
        self.frames_dir = os.path.join(output_dir, self.video_name, "frames")
        self.audio_dir = os.path.join(output_dir, self.video_name, "audio")
        self.analysis_dir = os.path.join(output_dir, self.video_name, "analysis")
        
        os.makedirs(self.frames_dir, exist_ok=True)
        os.makedirs(self.audio_dir, exist_ok=True)
        os.makedirs(self.analysis_dir, exist_ok=True)
    
    def get_video_info(self):
        """获取视频信息"""
        try:
            self.cap = cv2.VideoCapture(self.video_path)
            
            if not self.cap.isOpened():
                return None
            
            self.video_info = {
                "filename": os.path.basename(self.video_path),
                "video_name": self.video_name,
                "frame_count": int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                "fps": float(self.cap.get(cv2.CAP_PROP_FPS)),
                "width": int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                "duration": float(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) / 
                              self.cap.get(cv2.CAP_PROP_FPS)),
                "codec": str(int(self.cap.get(cv2.CAP_PROP_FOURCC))),
                "file_size": int(os.path.getsize(self.video_path))
            }
            
            return self.video_info
            
        except Exception as e:
            logger.error(f"获取视频信息失败: {e}")
            return None
    
    def extract_frames(self, interval=1.0):
        """提取视频帧（按时间间隔）"""
        if not self.cap:
            self.get_video_info()
        
        print(f"🎬 提取视频帧: {self.video_name}")
        print(f"  总帧数: {self.video_info['frame_count']}")
        print(f"  帧率: {self.video_info['fps']:.2f}")
        print(f"  时长: {self.video_info['duration']:.1f}秒")
        
        frame_interval = int(self.video_info['fps'] * interval)
        if frame_interval < 1:
            frame_interval = 1
        
        saved_frames = []
        
        try:
            frame_idx = 0
            saved_count = 0
            
            while True:
                ret, frame = self.cap.read()
                if not ret:
                    break
                
                # 按间隔保存帧
                if frame_idx % frame_interval == 0:
                    # 生成文件名
                    timestamp = frame_idx / self.video_info['fps']
                    frame_filename = f"frame_{saved_count:06d}_{timestamp:.1f}s.jpg"
                    frame_path = os.path.join(self.frames_dir, frame_filename)
                    
                    # 保存帧
                    cv2.imwrite(frame_path, frame)
                    
                    # 记录帧信息
                    frame_info = {
                        "index": saved_count,
                        "frame_number": frame_idx,
                        "timestamp": float(timestamp),
                        "filename": frame_filename,
                        "size": int(os.path.getsize(frame_path)),
                        "resolution": f"{frame.shape[1]}x{frame.shape[0]}"
                    }
                    saved_frames.append(frame_info)
                    saved_count += 1
                
                frame_idx += 1
                
                # 显示进度
                if frame_idx % 100 == 0:
                    progress = frame_idx / self.video_info['frame_count'] * 100
                    print(f"  进度: {progress:.1f}% ({frame_idx}/{self.video_info['frame_count']}帧)")
            
            print(f"✅ 提取完成: {saved_count}张图片")
            return saved_frames
            
        except Exception as e:
            logger.error(f"提取帧失败: {e}")
            return []
        finally:
            if self.cap:
                self.cap.release()
    
    def extract_audio_fallback(self):
        """使用MoviePy提取音频（备用方案）"""
        try:
            print("🎵 尝试使用MoviePy提取音频...")
            
            # 尝试导入moviepy
            try:
                from moviepy.editor import VideoFileClip
            except ImportError:
                print("❌ MoviePy未安装，无法提取音频")
                print("   安装命令: pip install moviepy")
                return None
            
            audio_output = os.path.join(self.audio_dir, "audio.wav")
            
            # 提取音频
            try:
                video = VideoFileClip(self.video_path)
                audio = video.audio
                audio.write_audiofile(audio_output, verbose=False, logger=None)
                audio.close()
                video.close()
                
                print(f"✅ 音频提取完成: {audio_output}")
                
                # 获取音频信息
                if os.path.exists(audio_output):
                    with wave.open(audio_output, 'rb') as wf:
                        audio_info = {
                            "filename": "audio.wav",
                            "channels": wf.getnchannels(),
                            "sample_width": wf.getsampwidth(),
                            "frame_rate": wf.getframerate(),
                            "frames": wf.getnframes(),
                            "duration": float(wf.getnframes() / wf.getframerate())
                        }
                        return audio_info
                return {"filename": "audio.wav", "note": "提取成功但无法读取详细信息"}
                
            except Exception as e:
                logger.error(f"MoviePy提取失败: {e}")
                return None
                
        except Exception as e:
            logger.error(f"音频提取异常: {e}")
            return None
    
    def extract_audio(self):
        """提取音频 - 使用多种方法"""
        # 方法1: 尝试ffmpeg
        try:
            # 检查ffmpeg是否可用
            try:
                subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
                has_ffmpeg = True
            except:
                has_ffmpeg = False
            
            if has_ffmpeg:
                return self._extract_audio_ffmpeg()
            else:
                print("⚠️  ffmpeg未安装，尝试其他方法...")
                return self.extract_audio_fallback()
                
        except Exception as e:
            logger.error(f"音频提取主流程失败: {e}")
            return self.extract_audio_fallback()
    
    def _extract_audio_ffmpeg(self):
        """使用ffmpeg提取音频"""
        audio_output = os.path.join(self.audio_dir, "audio.wav")
        
        # 提取音频命令
        cmd = [
            'ffmpeg', '-i', self.video_path,
            '-vn',  # 不处理视频
            '-acodec', 'pcm_s16le',  # PCM编码
            '-ar', '16000',  # 采样率16kHz
            '-ac', '1',  # 单声道
            audio_output,
            '-y',  # 覆盖已有文件
            '-loglevel', 'error'  # 减少日志输出
        ]
        
        print(f"🎵 使用ffmpeg提取音频...")
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"✅ 音频提取完成: {audio_output}")
                
                # 获取音频信息
                if os.path.exists(audio_output):
                    with wave.open(audio_output, 'rb') as wf:
                        audio_info = {
                            "filename": "audio.wav",
                            "channels": wf.getnchannels(),
                            "sample_width": wf.getsampwidth(),
                            "frame_rate": wf.getframerate(),
                            "frames": wf.getnframes(),
                            "duration": float(wf.getnframes() / wf.getframerate())
                        }
                        return audio_info
                return {"filename": "audio.wav"}
            else:
                print(f"❌ ffmpeg提取失败，尝试备用方法")
                return self.extract_audio_fallback()
                
        except Exception as e:
            logger.error(f"ffmpeg提取异常: {e}")
            return self.extract_audio_fallback()
    
    def analyze_audio_simple(self, audio_path):
        """简单音频分析（不依赖librosa）"""
        try:
            print(f"🔊 简单音频分析...")
            
            if not os.path.exists(audio_path):
                return {"error": "音频文件不存在"}
            
            # 使用wave获取基本信息
            with wave.open(audio_path, 'rb') as wf:
                channels = wf.getnchannels()
                sample_width = wf.getsampwidth()
                frame_rate = wf.getframerate()
                n_frames = wf.getnframes()
                duration = n_frames / frame_rate
            
            # 读取音频数据
            wf = wave.open(audio_path, 'rb')
            audio_data = wf.readframes(n_frames)
            wf.close()
            
            # 转换为numpy数组
            import struct
            if sample_width == 2:
                fmt = f'<{len(audio_data)//2}h'
                audio_array = np.array(struct.unpack(fmt, audio_data), dtype=np.float32) / 32768.0
            else:
                # 其他格式暂时简单处理
                audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
            
            # 简单特征计算
            features = {
                "duration": float(duration),
                "channels": channels,
                "sample_rate": frame_rate,
                "max_amplitude": float(np.max(np.abs(audio_array))),
                "mean_amplitude": float(np.mean(np.abs(audio_array))),
                "rms": float(np.sqrt(np.mean(audio_array**2))),
                "zero_crossing_rate": float(np.sum(np.diff(np.sign(audio_array)) != 0) / len(audio_array)),
                "note": "简单音频分析（如需更详细分析请安装librosa）"
            }
            
            print(f"✅ 音频分析完成")
            return features
            
        except Exception as e:
            logger.error(f"音频分析失败: {e}")
            return {"error": str(e)}
    
    def analyze_frames_simple(self, frames_info):
        """简单帧分析（避免复杂的特征提取）"""
        try:
            print(f"🖼️  简单分析视频帧...")
            
            if not frames_info:
                return {"sample_frames": []}
            
            # 随机选择一些帧进行分析（最多5个）
            sample_size = min(5, len(frames_info))
            if len(frames_info) > 0:
                import random
                sample_indices = random.sample(range(len(frames_info)), sample_size)
            else:
                return {"sample_frames": []}
            
            analysis_results = []
            
            for idx in sample_indices:
                frame_info = frames_info[idx]
                frame_path = os.path.join(self.frames_dir, frame_info["filename"])
                
                try:
                    frame = cv2.imread(frame_path)
                    if frame is None:
                        continue
                    
                    # 简单分析：只计算基本统计信息
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    
                    frame_analysis = {
                        "frame": frame_info["filename"],
                        "timestamp": float(frame_info["timestamp"]),
                        "width": frame.shape[1],
                        "height": frame.shape[0],
                        "avg_brightness": float(np.mean(gray)),
                        "brightness_std": float(np.std(gray)),
                        "file_size": frame_info["size"]
                    }
                    
                    analysis_results.append(frame_analysis)
                    
                except Exception as e:
                    logger.error(f"分析帧 {frame_info['filename']} 失败: {e}")
                    continue
            
            print(f"✅ 视频帧分析完成: {len(analysis_results)}个样本")
            return {"sample_frames": analysis_results}
            
        except Exception as e:
            logger.error(f"帧分析失败: {e}")
            return {"error": str(e)}
    
    def generate_documentation(self, frames_info, audio_info, frame_analysis, audio_analysis):
        """生成文档（修复JSON序列化问题）"""
        try:
            doc_path = os.path.join(self.output_dir, self.video_name, f"{self.video_name}_document.json")
            
            documentation = {
                "video_info": self.video_info,
                "processing_info": {
                    "processing_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "frames_extracted": len(frames_info),
                    "audio_extracted": audio_info is not None,
                    "analysis_performed": True
                },
                "frames": frames_info,
                "audio": audio_info,
                "frame_analysis": frame_analysis,
                "audio_analysis": audio_analysis,
                "directory_structure": {
                    "video_file": self.video_path,
                    "frames_directory": self.frames_dir,
                    "audio_directory": self.audio_dir,
                    "analysis_directory": self.analysis_dir,
                    "documentation_file": doc_path
                }
            }
            
            # 使用自定义编码器保存JSON
            with open(doc_path, 'w', encoding='utf-8') as f:
                json.dump(documentation, f, ensure_ascii=False, indent=2, cls=NumpyEncoder)
            
            print(f"📄 文档生成完成: {doc_path}")
            return doc_path
            
        except Exception as e:
            logger.error(f"生成文档失败: {e}")
            # 尝试更简单的保存方式
            try:
                self._save_simple_document(frames_info, audio_info)
                return os.path.join(self.output_dir, self.video_name, f"{self.video_name}_simple_document.json")
            except Exception as e2:
                logger.error(f"简单文档也保存失败: {e2}")
                return None
    
    def _save_simple_document(self, frames_info, audio_info):
        """保存简单文档（仅基本信息）"""
        simple_doc = {
            "video_name": self.video_name,
            "frames_count": len(frames_info),
            "has_audio": audio_info is not None,
            "frames": [
                {
                    "filename": f["filename"],
                    "timestamp": float(f["timestamp"]),
                    "size": f["size"]
                } for f in frames_info[:10]  # 只保存前10帧信息
            ]
        }
        
        doc_path = os.path.join(self.output_dir, self.video_name, f"{self.video_name}_simple_document.json")
        with open(doc_path, 'w', encoding='utf-8') as f:
            json.dump(simple_doc, f, ensure_ascii=False, indent=2)
        
        print(f"📄 简单文档生成完成: {doc_path}")
        return doc_path


class SimpleVideoProcessor:
    """简化版视频处理器 - 仅提取关键信息"""
    
    def __init__(self, video_path, output_dir):
        self.video_path = video_path
        self.output_dir = output_dir
        self.video_name = Path(video_path).stem
        
        # 创建输出目录
        self.frames_dir = os.path.join(output_dir, self.video_name, "key_frames")
        os.makedirs(self.frames_dir, exist_ok=True)
    
    def process(self):
        """处理视频"""
        print(f"\n🎬 简单处理视频: {self.video_name}")
        
        # 打开视频
        cap = cv2.VideoCapture(self.video_path)
        if not cap.isOpened():
            print(f"❌ 无法打开视频: {self.video_path}")
            return False
        
        # 获取视频信息
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps if fps > 0 else 0
        
        print(f"  时长: {duration:.1f}秒")
        print(f"  帧率: {fps:.1f}")
        print(f"  总帧数: {total_frames}")
        
        # 提取关键帧（每5秒一帧）
        saved_frames = []
        frame_interval = int(fps * 5)
        if frame_interval < 1:
            frame_interval = 1
        
        frame_idx = 0
        saved_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_idx % frame_interval == 0:
                # 保存关键帧
                filename = f"keyframe_{saved_count:04d}.jpg"
                filepath = os.path.join(self.frames_dir, filename)
                cv2.imwrite(filepath, frame)
                
                saved_frames.append({
                    "index": saved_count,
                    "frame_number": frame_idx,
                    "timestamp": frame_idx / fps,
                    "filename": filename,
                    "size": os.path.getsize(filepath)
                })
                saved_count += 1
            
            frame_idx += 1
            
            # 显示进度
            if frame_idx % 100 == 0:
                progress = frame_idx / total_frames * 100
                print(f"  进度: {progress:.1f}%", end='\r')
        
        cap.release()
        
        print(f"\n✅ 提取完成: {saved_count}个关键帧")
        
        # 生成简单报告
        self.generate_report(saved_frames, fps, total_frames, duration)
        
        return True
    
    def generate_report(self, frames_info, fps, total_frames, duration):
        """生成报告"""
        report = {
            "video_file": os.path.basename(self.video_path),
            "video_name": self.video_name,
            "duration": float(duration),
            "fps": float(fps),
            "total_frames": total_frames,
            "keyframes_extracted": len(frames_info),
            "extraction_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "keyframes": [
                {
                    "filename": f["filename"],
                    "timestamp": float(f["timestamp"]),
                    "frame_number": f["frame_number"]
                } for f in frames_info
            ]
        }
        
        report_path = os.path.join(self.output_dir, self.video_name, f"{self.video_name}_report.json")
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"📄 报告生成完成: {report_path}")
        return report_path


def install_dependencies():
    """安装必要的依赖"""
    print("🔧 安装依赖库...")
    
    dependencies = [
        "opencv-python",
        "numpy",
        "moviepy"  # 用于音频提取
    ]
    
    for dep in dependencies:
        try:
            if dep == "opencv-python":
                import cv2
                print(f"✅ OpenCV 已安装")
            elif dep == "numpy":
                import numpy
                print(f"✅ NumPy 已安装")
            elif dep == "moviepy":
                import moviepy
                print(f"✅ MoviePy 已安装")
        except ImportError:
            print(f"❌ {dep} 未安装，正在安装...")
            try:
                import pip
                pip.main(['install', dep])
            except:
                import subprocess
                subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
            print(f"✅ {dep} 安装完成")


def main():
    """主函数"""
    print("="*60)
    print("🎬 智能视频处理系统 (修复版)")
    print("="*60)
    
    # 安装依赖
    install_dependencies()
    print()
    
    # 检查视频目录
    videos_dir = "data/videos"
    output_dir = "outputs/video_learning_fixed"
    
    if not os.path.exists(videos_dir):
        print(f"❌ 视频目录不存在: {videos_dir}")
        os.makedirs(videos_dir, exist_ok=True)
        print(f"✅ 已创建视频目录，请将视频文件放入: {videos_dir}")
        return
    
    # 发现视频文件
    video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.m4v']
    video_files = []
    
    for root, dirs, files in os.walk(videos_dir):
        for file in files:
            if any(file.lower().endswith(ext) for ext in video_extensions):
                video_path = os.path.join(root, file)
                video_files.append(video_path)
    
    if not video_files:
        print("❌ 没有找到视频文件")
        return
    
    print(f"📋 找到 {len(video_files)} 个视频文件:")
    for i, video_path in enumerate(video_files, 1):
        print(f"  {i}. {Path(video_path).name}")
    
    print("\n🎯 选择处理模式:")
    print("  1. 标准处理（提取帧+音频+分析）")
    print("  2. 简单处理（仅提取关键帧）")
    print("  3. 批量处理所有视频")
    
    mode = input("\n请输入选项 (1-3): ").strip()
    
    if mode == '1':
        # 标准处理
        for video_path in video_files:
            print(f"\n{'='*60}")
            print(f"🎬 标准处理: {Path(video_path).name}")
            print(f"{'='*60}")
            
            processor = VideoProcessor(video_path, output_dir)
            
            # 获取视频信息
            video_info = processor.get_video_info()
            if not video_info:
                print(f"❌ 无法读取视频")
                continue
            
            # 提取视频帧
            frames_info = processor.extract_frames(interval=1.0)
            
            # 提取音频
            audio_info = processor.extract_audio()
            
            # 分析音频
            audio_analysis = {}
            if audio_info and 'filename' in audio_info:
                audio_path = os.path.join(processor.audio_dir, audio_info["filename"])
                if os.path.exists(audio_path):
                    audio_analysis = processor.analyze_audio_simple(audio_path)
            
            # 分析视频帧
            frame_analysis = processor.analyze_frames_simple(frames_info)
            
            # 生成文档
            processor.generate_documentation(frames_info, audio_info, frame_analysis, audio_analysis)
    
    elif mode == '2':
        # 简单处理
        for video_path in video_files:
            print(f"\n{'='*60}")
            print(f"🎬 简单处理: {Path(video_path).name}")
            print(f"{'='*60}")
            
            processor = SimpleVideoProcessor(video_path, output_dir)
            processor.process()
    
    elif mode == '3':
        # 批量处理
        print(f"\n🔄 批量处理所有 {len(video_files)} 个视频...")
        
        for i, video_path in enumerate(video_files, 1):
            print(f"\n[{i}/{len(video_files)}] 处理: {Path(video_path).name}")
            
            # 使用简单处理器
            processor = SimpleVideoProcessor(video_path, output_dir)
            processor.process()
    
    else:
        print("❌ 无效选项")
        return
    
    print(f"\n{'='*60}")
    print("🎉 视频处理完成!")
    print(f"📁 输出目录: {output_dir}")
    print("="*60)


if __name__ == "__main__":
    main()