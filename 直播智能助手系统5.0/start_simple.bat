@echo off
chcp 65001 > nul
cls

echo ========================================
echo    直播智能助手系统 - 简易启动版
echo ========================================
echo.

echo 请选择启动模式:
echo 1. 商品识别模式 (只使用摄像头)
echo 2. 语音控制模式 (只使用语音)
echo 3. 双模式 (摄像头+语音)
echo 4. 退出
echo.

set /p choice="请输入选项 (1-4): "

if "%choice%"=="1" (
    echo 启动商品识别模式...
    python main.py --mode vision
) else if "%choice%"=="2" (
    echo 启动语音控制模式...
    python main.py --mode voice
) else if "%choice%"=="3" (
    echo 启动双模式...
    python main.py --mode both
) else (
    echo 退出系统
    exit
)

pause