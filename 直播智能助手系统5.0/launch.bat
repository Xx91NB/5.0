@echo off
chcp 65001 >nul
title 直播智能助手系统 5.0

echo.
echo ========================================================
echo     直播智能助手系统 5.0
echo     智能商品识别 + 语音控制 + 多模态匹配
echo ========================================================
echo.

echo 请选择运行模式:
echo   1. 🚀 完整模式（商品识别+语音控制）
echo   2. 🎤 仅语音模式
echo   3. 📷 仅商品识别模式
echo   4. 🧠 多模态增强模式
echo   5. 🛠️  系统设置
echo   6. ❌ 退出
echo.

set /p choice="请输入选项 (1-6): "

if "%choice%"=="1" (
    python main.py --mode both
    pause
    exit /b 0
)

if "%choice%"=="2" (
    python main.py --mode voice
    pause
    exit /b 0
)

if "%choice%"=="3" (
    python main.py --mode product
    pause
    exit /b 0
)

if "%choice%"=="4" (
    python enhanced_main.py --mode realtime
    pause
    exit /b 0
)

if "%choice%"=="5" (
    python run.py
    pause
    exit /b 0
)

if "%choice%"=="6" (
    echo 再见！
    timeout /t 2 >nul
    exit /b 0
)

echo 无效选择
pause
