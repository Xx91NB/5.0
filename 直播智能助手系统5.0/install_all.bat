@echo off
chcp 65001 > nul
cls

echo.
echo    ╔══════════════════════════════════════════════════════════╗
echo    ║         🚀 一键安装视频处理系统                           ║
echo    ║      One-click Video Processing System Installation     ║
echo    ╚══════════════════════════════════════════════════════════╝
echo.
echo    📦 即将安装以下组件：
echo    • OpenCV (视频处理)
echo    • NumPy (数值计算)
echo    • MoviePy (音频提取)
echo    • Pillow (图像处理)
echo.

echo 📁 检查目录结构...
if not exist "data\videos" mkdir "data\videos"
if not exist "outputs\video_learning_fixed" mkdir "outputs\video_learning_fixed"

echo ✅ 目录检查完成
echo.

echo 🔧 安装Python依赖库...
echo.
pip install opencv-python numpy moviepy pillow

echo.
echo 📥 安装ffmpeg (用于音频提取)...
echo 请根据您的系统选择：
echo.
echo [Windows用户]
echo 1. 访问 https://www.gyan.dev/ffmpeg/builds/
echo 2. 下载 ffmpeg-release-essentials.zip
echo 3. 解压到 C:\ffmpeg
echo 4. 添加 C:\ffmpeg\bin 到系统PATH环境变量
echo.
echo [Mac用户]
echo brew install ffmpeg
echo.
echo [Linux用户]
echo sudo apt install ffmpeg
echo.

echo 🚀 安装完成!
echo.
echo 使用方法：
echo 1. 将视频文件放入 data\videos 目录
echo 2. 运行 python video_processing_fixed.py
echo 3. 选择处理模式
echo.
pause