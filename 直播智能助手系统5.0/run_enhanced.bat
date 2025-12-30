@echo off
chcp 65001 > nul
cls

echo.
echo    ╔══════════════════════════════════════════════════════════╗
echo    ║         🚀 增强版直播助手系统 v2.0                        ║
echo    ║      Enhanced Live Assistant System                      ║
echo    ╚══════════════════════════════════════════════════════════╝
echo.
echo    ✨ 核心功能：
echo    • 🎥 实时商品识别
echo    • 📸 自动/手动截图保存
echo    • 🛍️  商品模板管理
echo    • 🧠 智能检测算法
echo.

echo 📁 检查目录结构...
if not exist "data\images_material" mkdir "data\images_material"
if not exist "outputs\screenshots" mkdir "outputs\screenshots"
if not exist "outputs\products" mkdir "outputs\products"

echo ✅ 目录检查完成
echo.

echo 📷 测试摄像头...
python -c "import cv2; cap = cv2.VideoCapture(1); print('✅ 摄像头 1 可用' if cap.isOpened() else '❌ 摄像头 1 不可用'); cap.release()"
echo.

echo 🚀 启动增强版系统...
echo.

REM 运行增强版系统，使用摄像头索引1
python enhanced_fixed.py --camera 1

echo.
echo 📊 程序已退出
echo.
pause