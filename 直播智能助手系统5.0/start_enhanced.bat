@echo off
chcp 65001 > nul
cls

echo ========================================
echo    增强版直播助手系统 v2.0
echo    Enhanced Live Assistant
echo ========================================
echo.

echo 正在启动增强版系统...
echo.

echo 📁 检查目录结构...
if not exist "data\images_material" mkdir "data\images_material"
if not exist "outputs\screenshots" mkdir "outputs\screenshots"
if not exist "outputs\products" mkdir "outputs\products"

echo ✅ 目录检查完成
echo.

echo 🚀 启动增强版系统...
echo.

python new_enhanced_main.py

echo.
pause