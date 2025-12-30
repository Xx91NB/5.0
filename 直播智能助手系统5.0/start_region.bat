@echo off
chcp 65001 > nul
cls

echo.
echo    ╔══════════════════════════════════════════════════════════╗
echo    ║         🚀 交互式区域选择助手 v1.0                        ║
echo    ║      Interactive Region Selection Assistant              ║
echo    ╚══════════════════════════════════════════════════════════╝
echo.
echo    ✨ 核心功能：
echo    • 🖱️  鼠标拖拽选择屏幕识别区域
echo    • 💾 保存和加载常用区域设置
echo    • 🛍️  区域内容商品识别
echo    • 📸 自动/手动截图保存
echo.

echo 📁 检查目录结构...
if not exist "data\images_material" mkdir "data\images_material"
if not exist "outputs\screenshots" mkdir "outputs\screenshots"
if not exist "outputs\products" mkdir "outputs\products"
if not exist "config" mkdir "config"

echo ✅ 目录检查完成
echo.

echo 🔧 检查依赖库...
python -c "import mss; print('✅ mss 已安装')" 2>nul || (
    echo ❌ mss 未安装，正在安装...
    pip install mss
)
python -c "import cv2; print('✅ OpenCV 已安装')" 2>nul || (
    echo ❌ OpenCV 未安装，正在安装...
    pip install opencv-python
)
python -c "import numpy; print('✅ numpy 已安装')" 2>nul || (
    echo ❌ numpy 未安装，正在安装...
    pip install numpy
)

echo.
echo 🚀 启动交互式区域助手...
echo.

python region_assistant.py

echo.
echo 📊 程序已退出
echo.
pause