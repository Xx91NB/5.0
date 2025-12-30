@echo off
chcp 65001 > nul
cls

echo.
echo    ╔══════════════════════════════════════════════════════════╗
echo    ║         🚀 完整版直播智能助手                             ║
echo    ║      Complete Live Assistant System                     ║
echo    ╚══════════════════════════════════════════════════════════╝
echo.
echo    ✨ 核心功能：
echo    • 🖱️  鼠标交互选择识别区域
echo    • 🎤 离线语音识别控制
echo    • 🛍️  商品识别与模板管理
echo    • 📸 自动截图保存
echo    • 🇨🇳 完整中文支持
echo.

echo 📁 检查目录结构...
if not exist "data\images_material" mkdir "data\images_material"
if not exist "outputs\screenshots" mkdir "outputs\screenshots"
if not exist "outputs\products" mkdir "outputs\products"
if not exist "data\voice_models" mkdir "data\voice_models"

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

python -c "from PIL import Image; print('✅ Pillow 已安装')" 2>nul || (
    echo ❌ Pillow 未安装，正在安装...
    pip install pillow
)

echo.
echo 🎤 检查语音模型...
if exist "data\voice_models\vosk-model-small-cn-0.22" (
    echo ✅ 语音模型已存在
) else (
    echo ⚠️  语音模型未安装
    echo.
    echo 📥 请按以下步骤安装语音模型：
    echo 1. 访问 https://alphacephei.com/vosk/models
    echo 2. 下载 vosk-model-small-cn-0.22.zip
    echo 3. 解压到 data\voice_models\vosk-model-small-cn-0.22
    echo.
    echo 是否继续运行? (y/n): 
    set /p choice=
    if not "%choice%"=="y" (
        exit
    )
)

echo.
echo 🚀 启动完整版直播助手...
echo.

python complete_assistant.py

echo.
echo 📊 程序已退出
echo.
pause