@echo off
chcp 65001 > nul
cls

echo.
echo    ╔══════════════════════════════════════════════════════════╗
echo    ║         🚀 桌面直播助手系统 v3.0                          ║
echo    ║      Desktop Live Assistant System                      ║
echo    ╚══════════════════════════════════════════════════════════╝
echo.
echo    ✨ 核心功能：
echo    • 🖥️  桌面屏幕捕获
echo    • 🎤 音频捕获与语音识别
echo    • 🛍️  商品模板识别
echo    • 📸 自动截图保存
echo.

echo 📁 检查目录结构...
if not exist "data\images_material" mkdir "data\images_material"
if not exist "outputs\screenshots" mkdir "outputs\screenshots"
if not exist "outputs\products" mkdir "outputs\products"

echo ✅ 目录检查完成
echo.

echo 🔧 检查依赖库...
python -c "import mss; print('✅ mss 已安装')" 2>nul || (
    echo ❌ mss 未安装，正在安装...
    pip install mss
)
python -c "import pyaudio; print('✅ pyaudio 已安装')" 2>nul || (
    echo ❌ pyaudio 未安装，正在安装...
    pip install pyaudio
)

echo.
echo 🎧 列出音频设备...
python desktop_assistant.py --list-audio

echo.
echo 🚀 启动桌面助手...
echo.

REM 启动桌面助手，启用音频
python desktop_assistant.py --no-audio

echo.
echo 📊 程序已退出
echo.
pause