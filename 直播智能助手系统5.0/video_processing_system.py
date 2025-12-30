# video_processing_system.py
"""
智能视频处理系统
自动处理视频文件，分离音视频，生成学习文档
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
import audioop

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class VideoProcessor:
    """视频处理器 - 提取视频帧和音频"""
    
    def __init__(self, video_path, output_dir):
        self.video_path = video_path
        self.output_dir = output_dir
        self.video_name = Path(video_path).stem
        self.cap = None
        self.frame_count = 0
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
                "fps": self.cap.get(cv2.CAP_PROP_FPS),
                "width": int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                "duration": int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) / 
                              self.cap.get(cv2.CAP_PROP_FPS)),
                "codec": int(self.cap.get(cv2.CAP_PROP_FOURCC)),
                "file_size": os.path.getsize(self.video_path)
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
        print(f"  时长: {self.video_info['duration']}秒")
        
        frame_interval = int(self.video_info['fps'] * interval)  # 每秒提取的帧数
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
                        "timestamp": timestamp,
                        "filename": frame_filename,
                        "size": os.path.getsize(frame_path),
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
    
    def extract_audio(self):
        """提取音频"""
        try:
            # 使用ffmpeg提取音频
            audio_output = os.path.join(self.audio_dir, "audio.wav")
            
            # 检查ffmpeg是否可用
            try:
                subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
                has_ffmpeg = True
            except:
                has_ffmpeg = False
                print("⚠️  ffmpeg未安装，无法提取音频")
                return None
            
            # 提取音频命令
            cmd = [
                'ffmpeg', '-i', self.video_path,
                '-vn',  # 不处理视频
                '-acodec', 'pcm_s16le',  # PCM编码
                '-ar', '16000',  # 采样率16kHz
                '-ac', '1',  # 单声道
                audio_output,
                '-y'  # 覆盖已有文件
            ]
            
            print(f"🎵 提取音频...")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"✅ 音频提取完成: {audio_output}")
                
                # 获取音频信息
                try:
                    with wave.open(audio_output, 'rb') as wf:
                        audio_info = {
                            "filename": "audio.wav",
                            "channels": wf.getnchannels(),
                            "sample_width": wf.getsampwidth(),
                            "frame_rate": wf.getframerate(),
                            "frames": wf.getnframes(),
                            "duration": wf.getnframes() / wf.getframerate()
                        }
                        return audio_info
                except Exception as e:
                    logger.error(f"获取音频信息失败: {e}")
                    return {"filename": "audio.wav"}
            else:
                logger.error(f"音频提取失败: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"提取音频异常: {e}")
            return None
    
    def analyze_audio(self, audio_path):
        """分析音频特征"""
        try:
            import librosa
            import numpy as np
            
            print(f"🔊 分析音频特征...")
            
            # 加载音频
            y, sr = librosa.load(audio_path, sr=16000)
            
            # 提取特征
            features = {
                "duration": librosa.get_duration(y=y, sr=sr),
                "tempo": float(librosa.beat.tempo(y=y, sr=sr)[0]),
                "zero_crossing_rate": float(np.mean(librosa.feature.zero_crossing_rate(y))),
                "spectral_centroid": float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr))),
                "spectral_bandwidth": float(np.mean(librosa.feature.spectral_bandwidth(y=y, sr=sr))),
                "rms_energy": float(np.mean(librosa.feature.rms(y=y))),
            }
            
            # 检测静音段
            intervals = librosa.effects.split(y, top_db=30)
            features["silent_intervals"] = len(intervals)
            features["audio_segments"] = []
            
            for i, (start, end) in enumerate(intervals):
                segment = {
                    "segment": i + 1,
                    "start_time": start / sr,
                    "end_time": end / sr,
                    "duration": (end - start) / sr
                }
                features["audio_segments"].append(segment)
            
            print(f"✅ 音频分析完成")
            return features
            
        except ImportError:
            print("⚠️  librosa未安装，跳过音频分析")
            return {"note": "需要安装librosa进行音频分析"}
        except Exception as e:
            logger.error(f"音频分析失败: {e}")
            return {"error": str(e)}
    
    def analyze_frames(self, frames_info):
        """分析视频帧"""
        try:
            print(f"🖼️  分析视频帧...")
            
            # 随机选择一些帧进行分析
            sample_size = min(10, len(frames_info))
            if len(frames_info) > 0:
                sample_indices = np.linspace(0, len(frames_info)-1, sample_size, dtype=int)
            else:
                return {}
            
            analysis_results = []
            
            for idx in sample_indices:
                frame_info = frames_info[idx]
                frame_path = os.path.join(self.frames_dir, frame_info["filename"])
                
                try:
                    frame = cv2.imread(frame_path)
                    if frame is None:
                        continue
                    
                    # 转换为HSV色彩空间分析颜色
                    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
                    
                    # 计算直方图
                    hist_h = cv2.calcHist([hsv], [0], None, [180], [0, 180])
                    hist_s = cv2.calcHist([hsv], [1], None, [256], [0, 256])
                    hist_v = cv2.calcHist([hsv], [2], None, [256], [0, 256])
                    
                    # 计算平均颜色
                    avg_color_per_row = np.average(frame, axis=0)
                    avg_color = np.average(avg_color_per_row, axis=0)
                    
                    # 检测边缘
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    edges = cv2.Canny(gray, 50, 150)
                    edge_ratio = np.sum(edges > 0) / (frame.shape[0] * frame.shape[1])
                    
                    frame_analysis = {
                        "frame": frame_info["filename"],
                        "timestamp": frame_info["timestamp"],
                        "resolution": frame.shape[1], "height": frame.shape[0],
                        "avg_color": avg_color.tolist(),
                        "brightness": np.mean(hist_v),
                        "saturation": np.mean(hist_s),
                        "edge_density": float(edge_ratio),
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
        """生成文档"""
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
            
            # 保存文档
            with open(doc_path, 'w', encoding='utf-8') as f:
                json.dump(documentation, f, ensure_ascii=False, indent=2)
            
            print(f"📄 文档生成完成: {doc_path}")
            return doc_path
            
        except Exception as e:
            logger.error(f"生成文档失败: {e}")
            return None


class VideoLearningSystem:
    """视频学习系统"""
    
    def __init__(self, videos_dir="data/videos", output_dir="outputs/video_learning"):
        self.videos_dir = videos_dir
        self.output_dir = output_dir
        self.processed_videos = {}
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        # 创建学习数据库目录
        self.database_dir = os.path.join(output_dir, "database")
        os.makedirs(self.database_dir, exist_ok=True)
    
    def discover_videos(self):
        """发现视频文件"""
        print(f"🔍 搜索视频目录: {self.videos_dir}")
        
        if not os.path.exists(self.videos_dir):
            print(f"❌ 视频目录不存在: {self.videos_dir}")
            return []
        
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.m4v']
        video_files = []
        
        for root, dirs, files in os.walk(self.videos_dir):
            for file in files:
                if any(file.lower().endswith(ext) for ext in video_extensions):
                    video_path = os.path.join(root, file)
                    video_files.append(video_path)
        
        print(f"✅ 找到 {len(video_files)} 个视频文件")
        return video_files
    
    def process_video(self, video_path):
        """处理单个视频"""
        print(f"\n{'='*60}")
        print(f"🎬 开始处理视频: {Path(video_path).name}")
        print(f"{'='*60}")
        
        processor = VideoProcessor(video_path, self.output_dir)
        
        # 获取视频信息
        video_info = processor.get_video_info()
        if not video_info:
            print(f"❌ 无法读取视频: {video_path}")
            return False
        
        # 提取视频帧
        frames_info = processor.extract_frames(interval=1.0)  # 每秒1帧
        
        # 提取音频
        audio_info = processor.extract_audio()
        
        # 分析音频
        audio_analysis = {}
        if audio_info:
            audio_path = os.path.join(processor.audio_dir, "audio.wav")
            if os.path.exists(audio_path):
                audio_analysis = processor.analyze_audio(audio_path)
        
        # 分析视频帧
        frame_analysis = processor.analyze_frames(frames_info)
        
        # 生成文档
        doc_path = processor.generate_documentation(
            frames_info, audio_info, frame_analysis, audio_analysis
        )
        
        if doc_path:
            # 记录处理结果
            video_name = Path(video_path).stem
            self.processed_videos[video_name] = {
                "video_path": video_path,
                "documentation": doc_path,
                "frames_count": len(frames_info),
                "has_audio": audio_info is not None,
                "processed_time": datetime.now().isoformat()
            }
            
            return True
        else:
            return False
    
    def build_learning_database(self):
        """构建学习数据库"""
        print(f"\n🧠 构建学习数据库...")
        
        if not self.processed_videos:
            print("⚠️  没有已处理的视频")
            return
        
        database = {
            "metadata": {
                "created_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "total_videos": len(self.processed_videos),
                "total_frames": sum(v["frames_count"] for v in self.processed_videos.values()),
                "videos_with_audio": sum(1 for v in self.processed_videos.values() if v["has_audio"])
            },
            "videos": self.processed_videos,
            "categories": defaultdict(list),
            "features": {
                "visual_features": [],
                "audio_features": [],
                "temporal_features": []
            }
        }
        
        # 为每个视频创建快捷链接
        for video_name, info in self.processed_videos.items():
            # 创建符号链接（如果支持）或复制文档
            doc_path = info["documentation"]
            link_path = os.path.join(self.database_dir, f"{video_name}.json")
            
            try:
                # 复制文档到数据库目录
                shutil.copy2(doc_path, link_path)
                
                # 尝试读取文档内容进行分类
                with open(doc_path, 'r', encoding='utf-8') as f:
                    doc_content = json.load(f)
                
                # 简单分类（可以根据文件名、内容等）
                category = self._categorize_video(video_name, doc_content)
                database["categories"][category].append(video_name)
                
            except Exception as e:
                logger.error(f"处理视频 {video_name} 失败: {e}")
        
        # 保存数据库索引
        db_index_path = os.path.join(self.database_dir, "database_index.json")
        with open(db_index_path, 'w', encoding='utf-8') as f:
            json.dump(database, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 学习数据库构建完成: {db_index_path}")
        return db_index_path
    
    def _categorize_video(self, video_name, doc_content):
        """对视频进行分类"""
        # 简单分类规则
        name_lower = video_name.lower()
        
        if any(word in name_lower for word in ['product', '商品', '物品', '展示']):
            return "product_demo"
        elif any(word in name_lower for word in ['tutorial', '教程', '教学']):
            return "tutorial"
        elif any(word in name_lower for word in ['review', '评测', '评价']):
            return "review"
        elif any(word in name_lower for word in ['live', '直播', '实时']):
            return "live_stream"
        elif any(word in name_lower for word in ['ad', '广告', '推广']):
            return "advertisement"
        else:
            return "general"
    
    def generate_summary_report(self):
        """生成总结报告"""
        if not self.processed_videos:
            return
        
        report_path = os.path.join(self.output_dir, "processing_report.md")
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("# 视频处理总结报告\n\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            f.write("## 处理统计\n")
            f.write(f"- 总视频数: {len(self.processed_videos)}\n")
            total_frames = sum(v["frames_count"] for v in self.processed_videos.values())
            f.write(f"- 总提取帧数: {total_frames}\n")
            f.write(f"- 带音频的视频数: {sum(1 for v in self.processed_videos.values() if v['has_audio'])}\n")
            
            f.write("\n## 已处理视频列表\n")
            for video_name, info in self.processed_videos.items():
                f.write(f"\n### {video_name}\n")
                f.write(f"- 视频文件: {Path(info['video_path']).name}\n")
                f.write(f"- 提取帧数: {info['frames_count']}\n")
                f.write(f"- 音频提取: {'是' if info['has_audio'] else '否'}\n")
                f.write(f"- 处理时间: {info['processed_time']}\n")
                f.write(f"- 文档位置: `{info['documentation']}`\n")
            
            f.write("\n## 输出目录结构\n")
            f.write("```\n")
            self._write_directory_tree(self.output_dir, f)
            f.write("```\n")
        
        print(f"📊 总结报告生成完成: {report_path}")
        return report_path
    
    def _write_directory_tree(self, directory, file_obj, prefix=""):
        """写入目录树"""
        try:
            entries = sorted(os.listdir(directory))
            for i, entry in enumerate(entries):
                path = os.path.join(directory, entry)
                is_last = i == len(entries) - 1
                
                if os.path.isdir(path):
                    file_obj.write(f"{prefix}{'└── ' if is_last else '├── '}{entry}/\n")
                    extension = "    " if is_last else "│   "
                    self._write_directory_tree(path, file_obj, prefix + extension)
                else:
                    file_obj.write(f"{prefix}{'└── ' if is_last else '├── '}{entry}\n")
        except:
            pass


def print_banner():
    """打印横幅"""
    banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║         🚀 智能视频处理与学习系统 v1.0                    ║
    ║      Intelligent Video Processing & Learning System     ║
    ╚══════════════════════════════════════════════════════════╝
    
    ✨ 核心功能：
    • 🎬 自动批量处理视频文件
    • 🖼️  智能提取视频帧
    • 🎵 分离并分析音频
    • 📊 生成结构化学习文档
    • 🧠 构建机器学习数据库
    
    🎯 处理流程：
    1. 扫描 data/videos 目录
    2. 对每个视频提取帧和音频
    3. 分析视频和音频特征
    4. 生成学习文档和数据库
    
    """
    print(banner)


def check_dependencies():
    """检查依赖"""
    print("🔧 检查依赖库...")
    
    dependencies = {
        "opencv-python": "cv2",
        "numpy": "numpy"
    }
    
    missing = []
    for pkg, import_name in dependencies.items():
        try:
            __import__(import_name)
            print(f"✅ {pkg} 已安装")
        except ImportError:
            print(f"❌ {pkg} 未安装")
            missing.append(pkg)
    
    # 可选依赖
    optional_deps = {
        "librosa": "librosa (音频分析)",
        "moviepy": "moviepy (高级视频处理)"
    }
    
    print("\n📦 可选依赖:")
    for pkg, desc in optional_deps.items():
        try:
            __import__(pkg)
            print(f"  ✅ {desc}")
        except ImportError:
            print(f"  ⚠️  {desc} (可选)")
    
    if missing:
        print(f"\n❌ 缺少必要依赖: {', '.join(missing)}")
        print("安装命令: pip install " + " ".join(missing))
        return False
    
    return True


def main():
    """主函数"""
    print_banner()
    
    # 检查依赖
    if not check_dependencies():
        print("\n请先安装依赖库!")
        return
    
    # 创建学习系统
    videos_dir = "data/videos"
    output_dir = "outputs/video_learning"
    
    print(f"\n📁 视频目录: {videos_dir}")
    print(f"📁 输出目录: {output_dir}")
    
    # 检查视频目录
    if not os.path.exists(videos_dir):
        print(f"\n❌ 视频目录不存在: {videos_dir}")
        print("请将视频文件放入该目录")
        
        # 创建示例目录结构
        create_sample = input("是否创建示例目录结构? (y/n): ").lower()
        if create_sample == 'y':
            os.makedirs(videos_dir, exist_ok=True)
            print(f"✅ 已创建视频目录: {videos_dir}")
            print("请将视频文件放入该目录后重新运行")
        return
    
    # 初始化学习系统
    system = VideoLearningSystem(videos_dir, output_dir)
    
    # 发现视频文件
    video_files = system.discover_videos()
    
    if not video_files:
        print("❌ 没有找到视频文件")
        return
    
    # 显示视频列表
    print("\n📋 发现以下视频文件:")
    for i, video_path in enumerate(video_files, 1):
        print(f"  {i}. {Path(video_path).name}")
    
    # 选择处理模式
    print("\n🎯 选择处理模式:")
    print("  1. 处理所有视频")
    print("  2. 选择特定视频处理")
    print("  3. 仅构建数据库（已处理过视频）")
    
    mode = input("请输入选项 (1-3): ").strip()
    
    if mode == '1':
        # 处理所有视频
        for video_path in video_files:
            success = system.process_video(video_path)
            if not success:
                print(f"⚠️  跳过视频: {Path(video_path).name}")
    
    elif mode == '2':
        # 选择特定视频
        choices = input("输入视频编号（用逗号分隔，如 1,3,5）: ").strip()
        try:
            indices = [int(idx.strip()) - 1 for idx in choices.split(',')]
            selected_videos = [video_files[i] for i in indices if 0 <= i < len(video_files)]
            
            for video_path in selected_videos:
                success = system.process_video(video_path)
                if not success:
                    print(f"⚠️  跳过视频: {Path(video_path).name}")
        except:
            print("❌ 输入格式错误")
            return
    
    elif mode == '3':
        print("📊 仅构建数据库...")
    
    else:
        print("❌ 无效选项")
        return
    
    # 构建学习数据库
    print("\n" + "="*60)
    print("🧠 构建学习数据库...")
    print("="*60)
    
    db_path = system.build_learning_database()
    
    # 生成总结报告
    print("\n" + "="*60)
    print("📊 生成总结报告...")
    print("="*60)
    
    report_path = system.generate_summary_report()
    
    print("\n" + "="*60)
    print("🎉 视频处理完成!")
    print("="*60)
    print(f"📁 输出目录: {output_dir}")
    if db_path:
        print(f"🧠 学习数据库: {db_path}")
    if report_path:
        print(f"📊 总结报告: {report_path}")
    
    # 显示目录结构
    print("\n📂 生成的文件结构:")
    print("```")
    system._write_directory_tree(output_dir, sys.stdout)
    print("```")


if __name__ == "__main__":
    main()