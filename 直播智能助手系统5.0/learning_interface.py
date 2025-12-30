# learning_interface.py
"""
学习系统接口
为AI学习系统提供数据接口
"""
import os
import json
import numpy as np
from pathlib import Path

class LearningDataInterface:
    """学习数据接口"""
    
    def __init__(self, data_dir="outputs/video_learning/database"):
        self.data_dir = data_dir
        self.index_file = os.path.join(data_dir, "database_index.json")
        
        # 加载数据库索引
        self.database = self._load_database()
    
    def _load_database(self):
        """加载数据库"""
        if os.path.exists(self.index_file):
            with open(self.index_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"videos": {}, "categories": {}}
    
    def get_video_list(self):
        """获取视频列表"""
        return list(self.database.get("videos", {}).keys())
    
    def get_video_info(self, video_name):
        """获取视频信息"""
        video_info = self.database.get("videos", {}).get(video_name)
        if not video_info:
            return None
        
        # 加载详细文档
        doc_path = video_info.get("documentation")
        if doc_path and os.path.exists(doc_path):
            with open(doc_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        return video_info
    
    def get_frames(self, video_name, start_time=0, end_time=None):
        """获取视频帧数据"""
        video_info = self.get_video_info(video_name)
        if not video_info:
            return []
        
        frames = video_info.get("frames", [])
        filtered_frames = []
        
        for frame in frames:
            timestamp = frame.get("timestamp", 0)
            if timestamp >= start_time:
                if end_time is None or timestamp <= end_time:
                    frame_path = os.path.join(
                        self.data_dir.replace("database", ""),
                        video_name,
                        "frames",
                        frame["filename"]
                    )
                    if os.path.exists(frame_path):
                        frame["file_path"] = frame_path
                        filtered_frames.append(frame)
        
        return filtered_frames
    
    def get_audio_info(self, video_name):
        """获取音频信息"""
        video_info = self.get_video_info(video_name)
        if not video_info:
            return None
        
        audio_info = video_info.get("audio")
        if not audio_info:
            return None
        
        # 添加完整路径
        audio_path = os.path.join(
            self.data_dir.replace("database", ""),
            video_name,
            "audio",
            audio_info.get("filename", "audio.wav")
        )
        
        if os.path.exists(audio_path):
            audio_info["file_path"] = audio_path
            return audio_info
        
        return None
    
    def get_analysis_data(self, video_name):
        """获取分析数据"""
        video_info = self.get_video_info(video_name)
        if not video_info:
            return {}
        
        return {
            "frame_analysis": video_info.get("frame_analysis", {}),
            "audio_analysis": video_info.get("audio_analysis", {}),
            "video_info": video_info.get("video_info", {})
        }
    
    def get_category_videos(self, category):
        """获取分类下的视频"""
        return self.database.get("categories", {}).get(category, [])
    
    def get_all_categories(self):
        """获取所有分类"""
        categories = self.database.get("categories", {})
        return {
            "categories": list(categories.keys()),
            "video_counts": {cat: len(videos) for cat, videos in categories.items()}
        }
    
    def export_for_training(self, output_format="json"):
        """导出训练数据"""
        training_data = []
        
        for video_name in self.get_video_list():
            video_data = self.get_video_info(video_name)
            if not video_data:
                continue
            
            # 提取特征
            features = {
                "video_name": video_name,
                "frame_count": len(video_data.get("frames", [])),
                "duration": video_data.get("video_info", {}).get("duration", 0),
                "resolution": video_data.get("video_info", {}).get("width", 0),
                "height": video_data.get("video_info", {}).get("height", 0),
                "has_audio": video_data.get("audio") is not None,
                "category": self._get_video_category(video_name)
            }
            
            # 添加分析特征
            frame_analysis = video_data.get("frame_analysis", {}).get("sample_frames", [])
            if frame_analysis:
                features["avg_brightness"] = np.mean([
                    frame.get("brightness", 0) for frame in frame_analysis
                ])
                features["avg_edge_density"] = np.mean([
                    frame.get("edge_density", 0) for frame in frame_analysis
                ])
            
            training_data.append(features)
        
        # 保存训练数据
        if output_format == "json":
            output_path = os.path.join(self.data_dir, "training_data.json")
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(training_data, f, ensure_ascii=False, indent=2)
        
        elif output_format == "csv":
            import pandas as pd
            df = pd.DataFrame(training_data)
            output_path = os.path.join(self.data_dir, "training_data.csv")
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
        
        return training_data
    
    def _get_video_category(self, video_name):
        """获取视频分类"""
        for category, videos in self.database.get("categories", {}).items():
            if video_name in videos:
                return category
        return "unknown"
    
    def generate_data_summary(self):
        """生成数据摘要"""
        summary = {
            "total_videos": len(self.get_video_list()),
            "total_frames": 0,
            "total_duration": 0,
            "categories": self.get_all_categories(),
            "videos_with_audio": 0
        }
        
        for video_name in self.get_video_list():
            video_info = self.get_video_info(video_name)
            if video_info:
                summary["total_frames"] += len(video_info.get("frames", []))
                summary["total_duration"] += video_info.get("video_info", {}).get("duration", 0)
                if video_info.get("audio"):
                    summary["videos_with_audio"] += 1
        
        # 保存摘要
        summary_path = os.path.join(self.data_dir, "data_summary.json")
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        return summary


def main():
    """主函数"""
    print("🧠 学习数据接口")
    print("="*50)
    
    # 初始化接口
    interface = LearningDataInterface()
    
    print(f"📊 数据库状态:")
    print(f"  视频数量: {len(interface.get_video_list())}")
    
    categories = interface.get_all_categories()
    print(f"  分类数量: {len(categories.get('categories', []))}")
    
    # 显示菜单
    while True:
        print("\n" + "="*50)
        print("📋 功能菜单:")
        print("  1. 查看视频列表")
        print("  2. 查看视频详情")
        print("  3. 导出训练数据")
        print("  4. 生成数据摘要")
        print("  5. 退出")
        
        choice = input("\n请选择功能 (1-5): ").strip()
        
        if choice == '1':
            videos = interface.get_video_list()
            print(f"\n📹 视频列表 ({len(videos)}个):")
            for i, video in enumerate(videos, 1):
                print(f"  {i}. {video}")
        
        elif choice == '2':
            video_name = input("输入视频名称: ").strip()
            info = interface.get_video_info(video_name)
            
            if info:
                print(f"\n📋 视频详情: {video_name}")
                print(f"  帧数: {len(info.get('frames', []))}")
                print(f"  时长: {info.get('video_info', {}).get('duration', 0)}秒")
                print(f"  分辨率: {info.get('video_info', {}).get('width', 0)}x{info.get('video_info', {}).get('height', 0)}")
                
                # 显示帧示例
                frames = interface.get_frames(video_name, 0, 10)
                if frames:
                    print(f"  前{len(frames)}帧:")
                    for frame in frames[:3]:  # 显示前3帧
                        print(f"    - {frame['filename']} ({frame['timestamp']:.1f}s)")
            else:
                print(f"❌ 视频不存在: {video_name}")
        
        elif choice == '3':
            print("\n📤 导出训练数据...")
            data = interface.export_for_training("json")
            print(f"✅ 已导出 {len(data)} 条训练数据")
        
        elif choice == '4':
            print("\n📊 生成数据摘要...")
            summary = interface.generate_data_summary()
            print(f"✅ 数据摘要已生成")
            print(f"  总视频: {summary['total_videos']}")
            print(f"  总帧数: {summary['total_frames']}")
            print(f"  总时长: {summary['total_duration']:.1f}秒")
        
        elif choice == '5':
            print("👋 退出程序")
            break
        
        else:
            print("❌ 无效选项")


if __name__ == "__main__":
    main()