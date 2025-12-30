@echo off
chcp 65001 > nul
cls

echo.
echo    ╔══════════════════════════════════════════════════════════╗
echo    ║         🚀 完整直播助手系统 v4.0                          ║
echo    ║      Complete Live Assistant System                      ║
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
python -c "import mss; print('✅ mss 已安装')" 2>nul || (
    echo ❌ mss 未安装，正在安装...
    pip install mss
)

python -c "from PIL import Image; print('✅ Pillow 已安装')" 2>nul || (
    echo ❌ Pillow 未安装，正在安装...
    pip install pillow
)

echo.
echo 🗣️  检查语音模型...
if not exist "data\voice_models\vosk-model-small-cn-0.22" (
    echo ❌ 语音模型未安装
    echo 是否安装语音模型？(y/n): 
    set /p choice=
    if "%choice%"=="y" (
        echo 安装语音模型...
        python install_voice_model.py
    )
) else (
    echo ✅ 语音模型已存在
)

echo.
echo 🚀 启动完整直播助手...
echo.

python full_assistant.py

echo.
echo 📊 程序已退出
echo.
pause