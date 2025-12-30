@echo off
chcp 65001 > nul
cls

echo.
echo    ╔══════════════════════════════════════════════════════════╗
echo    ║         🚀 智能视频处理与学习系统 v1.0                    ║
echo    ║      Intelligent Video Processing & Learning System     ║
echo    ╚══════════════════════════════════════════════════════════╝
echo.
echo    ✨ 核心功能：
echo    • 🎬 自动批量处理视频文件
echo    • 🖼️  智能提取视频帧
echo    • 🎵 分离并分析音频
echo    • 📊 生成结构化学习文档
echo    • 🧠 构建机器学习数据库
echo.

echo 📁 检查目录结构...
if not exist "data\videos" (
    echo ⚠️  视频目录不存在，正在创建...
    mkdir "data\videos"
    echo ✅ 已创建视频目录: data\videos
    echo 请将视频文件放入该目录后重新运行
    pause
    exit
)

if not exist "outputs\video_learning" mkdir "outputs\video_learning"
echo ✅ 目录检查完成
echo.

echo 🔧 检查依赖库...
python -c "import cv2; print('✅ OpenCV 已安装')" 2>nul || (
    echo ❌ OpenCV 未安装，正在安装...
    pip install opencv-python
)

python -c "import numpy; print('✅ NumPy 已安装')" 2>nul || (
    echo ❌ NumPy 未安装，正在安装...
    pip install numpy
)

echo.
echo 🎯 可选依赖：
python -c "import librosa; print('  ✅ librosa (音频分析)')" 2>nul || (
    echo "  ⚠️  librosa (音频分析) - 可选安装: pip install librosa"
)

python -c "import moviepy; print('  ✅ moviepy (视频处理)')" 2>nul || (
    echo "  ⚠️  moviepy (视频处理) - 可选安装: pip install moviepy"
)

echo.
echo 📁 视频目录内容：
dir /b "data\videos" 2>nul || echo "  目录为空"

echo.
echo 🚀 启动视频处理系统...
echo.

python video_processing_system.py

echo.
pause