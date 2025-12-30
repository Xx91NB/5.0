@echo off
chcp 65001 >nul
title 直播智能助手系统 - 一键安装

echo.
echo ========================================================
echo   直播智能助手系统 5.0 安装程序
echo          商品识别 + 语音控制 + 多模态匹配
echo ========================================================
echo.

echo [1/8] 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 未检测到Python，请先安装Python 3.8+
    echo 下载地址：https://www.python.org/downloads/
    pause
    exit /b 1
)

python -c "import sys; exit(0) if sys.version_info >= (3, 8) else exit(1)" >nul 2>&1
if errorlevel 1 (
    echo ❌ Python版本低于3.8，请升级
    pause
    exit /b 1
)
echo ✅ Python 3.8+ 已安装

echo.
echo [2/8] 创建目录结构...
mkdir config 2>nul
mkdir logs 2>nul
mkdir outputs 2>nul
mkdir outputs\screenshots 2>nul
mkdir outputs\matches 2>nul
mkdir outputs\recordings 2>nul
mkdir outputs\reports 2>nul
mkdir outputs\products 2>nul
mkdir data 2>nul
mkdir data\images_material 2>nul
mkdir data\learned_samples 2>nul
mkdir data\voice_models 2>nul
mkdir data\temp 2>nul
mkdir core\product_recognition 2>nul
mkdir core\voice_recognition 2>nul
mkdir integration 2>nul
mkdir managers 2>nul
mkdir utils 2>nul
mkdir scripts 2>nul
mkdir docs 2>nul
echo ✅ 目录创建完成

echo.
echo [3/8] 安装Python依赖库...
echo 正在安装核心依赖...
pip install opencv-python opencv-contrib-python numpy pyyaml pillow --user

echo 正在安装语音识别依赖...
pip install vosk pyaudio sounddevice soundfile --user

echo 正在安装其他依赖...
pip install pyautogui keyboard mouse pandas openpyxl python-dateutil --user
pip install requests flask click colorama tqdm psutil --user
echo ✅ Python依赖安装完成

echo.
echo [4/8] 检查语音模型...
if not exist "data\voice_models\vosk-model-small-cn-0.22" (
    echo 正在下载中文语音模型...
    
    REM 使用curl下载
    curl -L "https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip" -o vosk_model.zip 2>nul
    
    if exist vosk_model.zip (
        echo 解压语音模型...
        powershell Expand-Archive vosk_model.zip -DestinationPath data\voice_models
        if exist vosk_model.zip del vosk_model.zip
        echo ✅ 语音模型下载完成
    ) else (
        echo ⚠️ 自动下载失败，请手动下载
        echo 下载地址: https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip
        echo 解压到: data\voice_models\vosk-model-small-cn-0.22
        echo 按Enter键继续...
        pause
    )
) else (
    echo ✅ 语音模型已存在
)

echo.
echo [5/8] 创建配置文件...
echo 正在创建默认配置...
python -c "
import sys
sys.path.append('.')
from utils.config_loader import ConfigLoader
ConfigLoader.create_default_config()
print('默认配置已创建')
"

echo.
echo [6/8] 创建示例商品模板...
python -c "
import cv2, numpy as np, os
os.makedirs('data/images_material', exist_ok=True)

products = [
    ('手机', (100, 50, 50), (150, 200)),
    ('水杯', (50, 100, 50), (120, 180)),
    ('书本', (50, 50, 100), (140, 190)),
    ('耳机', (100, 100, 50), (100, 150)),
    ('键盘', (50, 100, 100), (180, 120)),
]

for name, color, size in products:
    img = np.zeros((250, 250, 3), dtype=np.uint8)
    img[:] = (240, 240, 240)
    
    center_x, center_y = 125, 125
    width, height = size
    
    cv2.rectangle(img,
        (center_x - width//2, center_y - height//2),
        (center_x + width//2, center_y + height//2),
        color, -1)
    
    cv2.putText(img, name,
        (center_x - 30, center_y + 5),
        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    cv2.imwrite(f'data/images_material/{name}.jpg', img)
    print(f'创建示例商品: {name}')
"
echo ✅ 示例商品创建完成

echo.
echo [7/8] 创建启动脚本...
(
echo @echo off
echo chcp 65001 ^>nul
echo title 直播智能助手系统 5.0
echo.
echo echo ========================================================
echo echo     直播智能助手系统 5.0
echo echo     智能商品识别 + 语音控制 + 多模态匹配
echo echo ========================================================
echo echo.
echo echo 请选择运行模式:
echo echo   1. 🚀 完整模式（商品识别+语音控制）
echo echo   2. 🎤 仅语音模式
echo echo   3. 📷 仅商品识别模式
echo echo   4. 🧠 多模态模式（高级）
echo echo   5. 🛠️  系统设置
echo echo   6. ❌ 退出
echo echo.
echo set /p choice=请输入选项 (1-6): 
echo.
echo if \"%%choice%%\"==\"1\" (
echo    echo 启动完整模式...
echo    python main.py --mode both
echo ) else if \"%%choice%%\"==\"2\" (
echo    echo 启动语音模式...
echo    python main.py --mode voice
echo ) else if \"%%choice%%\"==\"3\" (
echo    echo 启动商品识别模式...
echo    python main.py --mode product
echo ) else if \"%%choice%%\"==\"4\" (
echo    echo 启动多模态模式...
echo    python enhanced_main.py --mode realtime
echo ) else if \"%%choice%%\"==\"5\" (
echo    echo 启动系统设置...
echo    python run.py
echo ) else if \"%%choice%%\"==\"6\" (
echo    echo 再见！
echo    timeout /t 2 ^>nul
echo    exit /b 0
echo ) else (
echo    echo 无效选择
echo    timeout /t 2 ^>nul
echo )
) > launch_menu.bat

echo.
echo [8/8] 创建桌面快捷方式...
(
echo Set WshShell = WScript.CreateObject("WScript.Shell")
echo Set shortcut = WshShell.CreateShortcut(WshShell.SpecialFolders("Desktop") ^& "\直播智能助手系统.lnk")
echo shortcut.TargetPath = WshShell.CurrentDirectory ^& "\launch_menu.bat"
echo shortcut.WorkingDirectory = WshShell.CurrentDirectory
echo shortcut.IconLocation = "%SystemRoot%\system32\SHELL32.dll,15"
echo shortcut.Save
) > create_shortcut.vbs 2>nul

if exist create_shortcut.vbs (
    cscript //nologo create_shortcut.vbs
    del create_shortcut.vbs
    echo ✅ 桌面快捷方式已创建
)

echo.
echo ========================================================
echo   🎉 安装完成！
echo ========================================================
echo.
echo 使用方法：
echo 1. 双击运行 launch_menu.bat 或桌面快捷方式
echo 2. 选择运行模式：
echo    1 - 完整模式（推荐）
echo    4 - 多模态模式（高级）
echo.
echo 语音命令：
echo   • 添加商品 - 保存当前画面为商品模板
echo   • 识别商品 - 识别当前摄像头中的商品
echo   • 拍照 - 保存截图
echo   • 停止 - 退出系统
echo.
echo 快捷键：
echo   • Q - 退出程序
echo   • S - 保存截图
echo   • L - 学习当前商品
echo   • P - 暂停/继续
echo.
echo 商品检测结果将自动保存到 outputs/products/ 目录
echo.
pause