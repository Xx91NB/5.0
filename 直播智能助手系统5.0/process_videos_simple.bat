@echo off
chcp 65001 > nul
cls

echo.
echo    ╔══════════════════════════════════════════════════════════╗
echo    ║         🚀 简易视频处理系统                               ║
echo    ║      Simple Video Processing System                      ║
╚══════════════════════════════════════════════════════════╝
echo.
echo    ✨ 功能特点：
echo    • 🎬 自动提取视频关键帧
echo    • 📊 生成JSON报告
echo    • 🔧 无需复杂依赖
echo.

echo 📁 检查目录...
if not exist "data\videos" (
    echo ⚠️  视频目录不存在，正在创建...
    mkdir "data\videos"
    echo ✅ 已创建: data\videos
    echo 请将视频文件放入该目录后重新运行
    pause
    exit
)

echo 🔍 扫描视频文件...
dir /b "data\videos\*.mp4" "data\videos\*.avi" "data\videos\*.mov" 2>nul
echo.

echo 🚀 开始处理视频...
echo.

python video_processing_fixed.py

echo.
echo 📊 处理完成!
echo 输出文件在: outputs\video_learning_fixed\
echo.
pause