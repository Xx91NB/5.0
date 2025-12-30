@echo off
chcp 65001 >nul
title 系统检测与修复工具

echo.
echo ========================================================
echo     直播智能助手系统 - 检测与修复工具
echo ========================================================
echo.

echo 请选择操作:
echo   1. 🔍 检查系统完整性
echo   2. 🔧 自动修复系统
echo   3. 🚀 快速检查
echo   4. ❌ 退出
echo.

set /p choice="请输入选项 (1-4): "

if "%choice%"=="1" (
    echo.
    echo 运行完整检查...
    python check_system.py
    pause
    exit /b 0
)

if "%choice%"=="2" (
    echo.
    echo 运行自动修复...
    python fix_system.py
    pause
    exit /b 0
)

if "%choice%"=="3" (
    echo.
    echo 运行快速检查...
    python check_system.py --mode quick
    pause
    exit /b 0
)

if "%choice%"=="4" (
    echo 再见!
    timeout /t 2 >nul
    exit /b 0
)

echo 无效选择
pause