# quick_process.py
"""
快速视频处理脚本
仅提取关键信息，适合快速处理大量视频
"""
import os
import cv2
import json
from datetime import datetime
from pathlib import Path

def quick_process_video(video_path, output_dir):
    """快速处理单个视频"""
    video_name = Path(video_path).stem
    
    # 创建输出目录
    frames_dir = os.path.join(output_dir, video_name, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    
    print(f"📹 处理: {video_name}")
    
    # 打开视频
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"❌ 无法打开: {video_name}")
        return None
    
    # 获取基本信息
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps if fps > 0 else 0
    
    print(f"  时长: {duration:.1f}秒, 帧数: {total_frames}")
    
    # 提取关键帧（开始、中间、结尾）
    keyframes = []
    key_positions = [0, 0.25, 0.5, 0.75, 1.0]  # 25%、50%、75%、100%
    
    for pos in key_positions:
        frame_num = int(total_frames * pos)
        if frame_num >= total_frames:
            frame_num = total_frames - 1
        
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
        ret, frame = cap.read()
        
        if ret:
            filename = f"keyframe_{len(keyframes):02d}.jpg"
            filepath = os.path.join(frames_dir, filename)
            cv2.imwrite(filepath, frame)
            
            keyframes.append({
                "position": pos,
                "frame": frame_num,
                "time": frame_num / fps,
                "file": filename
            })
    
    cap.release()
    
    # 生成报告
    report = {
        "name": video_name,
        "file": Path(video_path).name,
        "duration": round(duration, 1),
        "fps": round(fps, 1),
        "frames": total_frames,
        "keyframes": len(keyframes),
        "processed": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "keyframe_details": keyframes
    }
    
    # 保存报告
    report_file = os.path.join(output_dir, video_name, "report.json")
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 完成: {len(keyframes)}个关键帧")
    return report

def main():
    """主函数"""
    print("🚀 快速视频处理")
    print("="*50)
    
    # 设置目录
    input_dir = "data/videos"
    output_dir = "outputs/quick_processing"
    
    if not os.path.exists(input_dir):
        print(f"❌ 输入目录不存在: {input_dir}")
        return
    
    os.makedirs(output_dir, exist_ok=True)
    
    # 查找视频文件
    video_files = []
    for ext in ['.mp4', '.avi', '.mov', '.mkv']:
        video_files.extend(Path(input_dir).glob(f"*{ext}"))
        video_files.extend(Path(input_dir).glob(f"*{ext.upper()}"))
    
    if not video_files:
        print("❌ 未找到视频文件")
        return
    
    print(f"📋 找到 {len(video_files)} 个视频:")
    for video in video_files:
        print(f"  • {video.name}")
    
    print(f"\n🎯 开始处理...")
    
    all_reports = []
    for video in video_files:
        report = quick_process_video(str(video), output_dir)
        if report:
            all_reports.append(report)
    
    # 生成总报告
    if all_reports:
        summary = {
            "total_videos": len(all_reports),
            "total_keyframes": sum(r.get("keyframes", 0) for r in all_reports),
            "total_duration": sum(r.get("duration", 0) for r in all_reports),
            "processing_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "videos": all_reports
        }
        
        summary_file = os.path.join(output_dir, "processing_summary.json")
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        print(f"\n📊 总报告: {summary_file}")
        print(f"  处理视频: {len(all_reports)}个")
        print(f"  关键帧总数: {summary['total_keyframes']}个")
        print(f"  总时长: {summary['total_duration']:.1f}秒")
    
    print(f"\n🎉 处理完成!")
    print(f"📁 输出目录: {output_dir}")

if __name__ == "__main__":
    main()