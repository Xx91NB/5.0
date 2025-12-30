#!/usr/bin/env python3
"""
一键安装和配置脚本
"""
import os
import sys
import subprocess
from pathlib import Path

def print_banner():
    """打印横幅"""
    banner = """
    ╔══════════════════════════════════════════════════╗
    ║      直播智能助手系统 5.0 - 一键安装           ║
    ║       智能商品识别 + 语音控制 + 多模态匹配      ║
    ╚══════════════════════════════════════════════════╝
    """
    print(banner)

def check_python():
    """检查Python环境"""
    print("🐍 检查Python环境...")
    
    if sys.version_info < (3, 8):
        print(f"❌ Python版本过低: {sys.version}")
        print("请安装Python 3.8或更高版本")
        return False
    
    print(f"✅ Python {sys.version}")
    return True

def install_dependencies():
    """安装依赖包"""
    print("\n📦 安装依赖包...")
    
    requirements_file = Path("requirements.txt")
    if requirements_file.exists():
        print("从requirements.txt安装...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
    else:
        print("安装核心依赖...")
        packages = [
            "opencv-python",
            "numpy",
            "pyyaml",
            "pillow",
            "vosk",
            "pyaudio",
            "pyautogui",
            "requests",
            "flask",
            "pandas",
            "sounddevice",
            "soundfile"
        ]
        
        for package in packages:
            print(f"安装 {package}...")
            subprocess.run([sys.executable, "-m", "pip", "install", package])
    
    print("✅ 依赖安装完成")

def create_directories():
    """创建目录结构"""
    print("\n📁 创建目录结构...")
    
    directories = [
        "config",
        "core/product_recognition",
        "core/voice_recognition",
        "integration",
        "managers",
        "utils",
        "data/images_material",
        "data/voice_models",
        "data/temp",
        "outputs/screenshots",
        "outputs/matches",
        "outputs/reports",
        "outputs/products",
        "logs",
        "scripts",
        "docs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"  ✅ {directory}")
    
    print("✅ 目录创建完成")

def create_init_files():
    """创建__init__.py文件"""
    print("\n📝 创建模块包文件...")
    
    init_files = [
        "core/__init__.py",
        "core/product_recognition/__init__.py",
        "core/voice_recognition/__init__.py",
        "integration/__init__.py",
        "managers/__init__.py",
        "utils/__init__.py"
    ]
    
    for init_file in init_files:
        path = Path(init_file)
        if not path.exists():
            path.write_text('"""模块包"""\n\n__all__ = []\n', encoding='utf-8')
            print(f"  ✅ {init_file}")

def download_voice_model():
    """下载语音模型"""
    print("\n🎤 下载语音模型...")
    
    model_dir = Path("data/voice_models/vosk-model-small-cn-0.22")
    if model_dir.exists():
        print("✅ 语音模型已存在")
        return
    
    print("正在下载Vosk中文模型...")
    print("请手动下载: https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip")
    print("解压到: data/voice_models/vosk-model-small-cn-0.22")
    
    # 询问是否自动下载
    auto_download = input("是否尝试自动下载? (y/n): ").lower()
    if auto_download == 'y':
        try:
            import requests
            import zipfile
            
            url = "https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip"
            response = requests.get(url, stream=True)
            
            zip_path = Path("data/voice_models/model.zip")
            with open(zip_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # 解压
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall("data/voice_models")
            
            # 清理
            zip_path.unlink()
            print("✅ 语音模型下载完成")
            
        except Exception as e:
            print(f"❌ 自动下载失败: {e}")
            print("请手动下载并解压")

def create_sample_templates():
    """创建示例商品模板"""
    print("\n🛍️  创建示例商品模板...")
    
    try:
        import cv2
        import numpy as np
        
        output_dir = Path("data/images_material")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        products = [
            ('手机', (100, 50, 50), (150, 200)),
            ('水杯', (50, 100, 50), (120, 180)),
            ('书本', (50, 50, 100), (140, 190)),
            ('耳机', (100, 100, 50), (100, 150)),
            ('键盘', (50, 100, 100), (180, 120))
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
            
            output_file = output_dir / f"{name}.jpg"
            cv2.imwrite(str(output_file), img)
            print(f"  ✅ {name}.jpg")
        
        print("✅ 示例商品模板创建完成")
        
    except ImportError:
        print("⚠️  OpenCV未安装，跳过创建示例模板")

def create_config_files():
    """创建配置文件"""
    print("\n⚙️  创建配置文件...")
    
    config_dir = Path("config")
    config_dir.mkdir(exist_ok=True)
    
    # 创建配置文件内容
    configs = {
        'default.yaml': """# 主配置文件
system:
  name: "直播智能助手系统"
  version: "5.0"
  default_mode: "both"
  debug_mode: false
  auto_save: true

voice_recognition:
  keywords:
    - "添加商品"
    - "识别商品"
    - "拍照"
    - "停止"
    - "帮助"

product_recognition:
  camera_id: 0
  min_matches: 10
  match_ratio: 0.75
""",
        
        'enhanced_config.yaml': """# 增强版配置
system:
  name: "多模态直播助手系统"
  version: "2.0"
  mode: "realtime"
  debug_mode: false

video:
  camera_id: 0
  resolution: [1280, 720]
  fps: 30

audio:
  device_id: 0
  sample_rate: 16000

matching:
  min_confidence: 0.6
  fusion_weight: 0.6

output:
  save_detections: true
  format: "txt"
""",
        
        'voice_config.ini': """[voice_settings]
model_path = data/voice_models/vosk-model-small-cn-0.22
sample_rate = 16000
sensitivity = 0.8
command_cooldown = 2.0
""",
        
        'product_config.ini': """[detector_settings]
nfeatures = 1000
min_matches = 10
match_ratio = 0.75
"""
    }
    
    for filename, content in configs.items():
        config_file = config_dir / filename
        if not config_file.exists():
            config_file.write_text(content, encoding='utf-8')
            print(f"  ✅ {filename}")
    
    print("✅ 配置文件创建完成")

def create_launch_scripts():
    """创建启动脚本"""
    print("\n🚀 创建启动脚本...")
    
    # 创建Windows批处理文件
    launch_bat = Path("launch.bat")
    launch_content = """@echo off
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
"""
    
    launch_bat.write_text(launch_content, encoding='utf-8')
    print("✅ launch.bat")
    
    print("✅ 启动脚本创建完成")

def main():
    """主函数"""
    print_banner()
    
    print("开始一键安装配置...\n")
    
    # 1. 检查Python
    if not check_python():
        return
    
    # 2. 安装依赖
    install_dependencies()
    
    # 3. 创建目录
    create_directories()
    
    # 4. 创建模块包文件
    create_init_files()
    
    # 5. 下载语音模型
    download_voice_model()
    
    # 6. 创建示例模板
    create_sample_templates()
    
    # 7. 创建配置文件
    create_config_files()
    
    # 8. 创建启动脚本
    create_launch_scripts()
    
    print("\n" + "="*60)
    print("🎉 安装配置完成！")
    print("="*60)
    
    print("\n使用说明:")
    print("1. 双击运行 launch.bat")
    print("2. 选择运行模式")
    print("3. 商品检测结果将保存到 outputs/products/ 目录")
    print("\n语音命令:")
    print("  • '添加商品' - 保存当前画面为新商品")
    print("  • '识别商品' - 识别当前摄像头中的商品")
    print("  • '拍照' - 保存截图")
    print("  • '停止' - 退出系统")
    
    input("\n按Enter键结束...")

if __name__ == "__main__":
    main()