#!/usr/bin/env python3
"""
Python启动器 - 提供交互式菜单界面
"""
import os
import sys
import subprocess
import platform
from pathlib import Path

def clear_screen():
    """清屏"""
    os.system('cls' if platform.system() == 'Windows' else 'clear')

def print_banner():
    """打印横幅"""
    banner = """
    ┌─────────────────────────────────────────────┐
    │        直播智能助手系统 5.0                 │
    │      Python启动器                           │
    └─────────────────────────────────────────────┘
    """
    print(banner)

def check_python_version():
    """检查Python版本"""
    try:
        version = sys.version_info
        if version.major == 3 and version.minor >= 8:
            return True, f"Python {version.major}.{version.minor}.{version.micro}"
        else:
            return False, f"Python {version.major}.{version.minor}.{version.micro} (需要3.8+)"
    except:
        return False, "无法获取Python版本"

def check_dependencies():
    """检查依赖"""
    dependencies = [
        ("opencv-python", "cv2"),
        ("numpy", "numpy"),
        ("pyyaml", "yaml"),
        ("vosk", "vosk"),
        ("pyaudio", "pyaudio"),
        ("pyautogui", "pyautogui"),
    ]
    
    missing = []
    for package, module in dependencies:
        try:
            __import__(module)
        except ImportError:
            missing.append(package)
    
    return missing

def check_voice_model():
    """检查语音模型"""
    model_paths = [
        "vosk-model-small-cn-0.22",
        "data/voice_models/vosk-model-small-cn-0.22",
        Path.home() / ".cache" / "vosk" / "vosk-model-small-cn-0.22"
    ]
    
    for path in model_paths:
        if Path(path).exists():
            return True, path
    
    return False, None

def install_dependencies():
    """安装依赖"""
    print("\n正在安装依赖...")
    print("这可能需要几分钟，请耐心等待...")
    
    # 升级pip
    subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], 
                   capture_output=True)
    
    # 读取requirements.txt
    requirements_file = Path("requirements.txt")
    if requirements_file.exists():
        print("从requirements.txt安装...")
        result = subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
                               capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ 依赖安装成功！")
        else:
            print(f"❌ 依赖安装失败: {result.stderr}")
    else:
        print("requirements.txt不存在，安装核心依赖...")
        core_packages = [
            "opencv-python",
            "numpy",
            "pyyaml",
            "vosk",
            "pyaudio",
            "pyautogui",
            "flask"
        ]
        
        for package in core_packages:
            print(f"安装 {package}...")
            result = subprocess.run([sys.executable, "-m", "pip", "install", package],
                                   capture_output=True, text=True)
            if result.returncode == 0:
                print(f"  ✅ {package}")
            else:
                print(f"  ❌ {package}: {result.stderr[:100]}")
    
    input("\n按Enter键继续...")

def download_voice_model():
    """下载语音模型"""
    print("\n下载语音识别模型...")
    print("模型大小约40MB，需要网络连接")
    
    model_url = "https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip"
    model_dir = Path("data/voice_models")
    model_dir.mkdir(parents=True, exist_ok=True)
    
    # 检查是否已安装requests
    try:
        import requests
    except ImportError:
        print("需要requests库来下载模型")
        subprocess.run([sys.executable, "-m", "pip", "install", "requests"])
        import requests
    
    try:
        response = requests.get(model_url, stream=True)
        total_size = int(response.headers.get('content-length', 0))
        
        if total_size:
            print(f"下载大小: {total_size / 1024 / 1024:.1f} MB")
        
        zip_path = model_dir / "model.zip"
        with open(zip_path, 'wb') as f:
            for data in response.iter_content(chunk_size=1024):
                f.write(data)
        
        print("✅ 下载完成")
        
        # 解压
        import zipfile
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(model_dir)
        
        # 清理
        zip_path.unlink()
        
        print("✅ 模型已解压到 data/voice_models/")
        
    except Exception as e:
        print(f"❌ 下载失败: {e}")
        print("\n请手动下载：")
        print("1. 访问: https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip")
        print("2. 解压到: data/voice_models/vosk-model-small-cn-0.22")
    
    input("\n按Enter键继续...")

def setup_system():
    """系统设置"""
    while True:
        clear_screen()
        print_banner()
        
        print("系统设置")
        print("=" * 40)
        print("1. 检查摄像头")
        print("2. 测试麦克风")
        print("3. 校准屏幕区域")
        print("4. 配置按钮坐标")
        print("5. 返回主菜单")
        print("=" * 40)
        
        choice = input("\n请选择 (1-5): ").strip()
        
        if choice == "1":
            check_camera()
        elif choice == "2":
            test_microphone()
        elif choice == "3":
            calibrate_screen()
        elif choice == "4":
            configure_coordinates()
        elif choice == "5":
            break
        else:
            print("❌ 无效选择")

def check_camera():
    """检查摄像头"""
    print("\n检查摄像头...")
    
    try:
        import cv2
        
        for i in range(3):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                ret, frame = cap.read()
                if ret:
                    h, w = frame.shape[:2]
                    print(f"✅ 摄像头 {i}: {w}x{h}")
                    cap.release()
                else:
                    print(f"⚠️  摄像头 {i} 无法读取")
            else:
                print(f"❌ 摄像头 {i} 未连接")
    
    except ImportError:
        print("需要OpenCV来检查摄像头")
    except Exception as e:
        print(f"检查摄像头时出错: {e}")
    
    input("\n按Enter键继续...")

def test_microphone():
    """测试麦克风"""
    print("\n测试麦克风...")
    
    try:
        import pyaudio
        
        p = pyaudio.PyAudio()
        print("可用音频设备:")
        
        for i in range(p.get_device_count()):
            dev_info = p.get_device_info_by_index(i)
            if dev_info['maxInputChannels'] > 0:
                print(f"  {i}: {dev_info['name']}")
        
        p.terminate()
        print("✅ 麦克风检查完成")
    
    except ImportError:
        print("需要pyaudio来测试麦克风")
    except Exception as e:
        print(f"测试麦克风时出错: {e}")
    
    input("\n按Enter键继续...")

def calibrate_screen():
    """校准屏幕区域"""
    print("\n屏幕区域校准")
    print("请确保目标窗口已打开并可见")
    
    try:
        import pyautogui
        
        print("\n请将鼠标移动到目标区域左上角，按Enter键...")
        input()
        x1, y1 = pyautogui.position()
        print(f"左上角: ({x1}, {y1})")
        
        print("请将鼠标移动到目标区域右下角，按Enter键...")
        input()
        x2, y2 = pyautogui.position()
        print(f"右下角: ({x2}, {y2})")
        
        width = x2 - x1
        height = y2 - y1
        
        print(f"\n区域: ({x1}, {y1}, {width}, {height})")
        
        # 保存到配置文件
        config_dir = Path("config")
        config_dir.mkdir(exist_ok=True)
        
        with open(config_dir / "screen_calibration.txt", "w") as f:
            f.write(f"{x1},{y1},{width},{height}")
        
        print("✅ 校准已保存")
    
    except ImportError:
        print("需要pyautogui来进行校准")
    except Exception as e:
        print(f"校准时出错: {e}")
    
    input("\n按Enter键继续...")

def configure_coordinates():
    """配置按钮坐标"""
    print("\n配置按钮坐标")
    
    try:
        import pyautogui
        
        print("请将鼠标移动到目标按钮上，按Enter键...")
        input()
        x, y = pyautogui.position()
        print(f"按钮坐标: ({x}, {y})")
        
        # 保存到配置文件
        config_dir = Path("config")
        config_dir.mkdir(exist_ok=True)
        
        with open(config_dir / "button_coords.txt", "w") as f:
            f.write(f"{x},{y}")
        
        print("✅ 坐标已保存")
    
    except ImportError:
        print("需要pyautogui来获取坐标")
    except Exception as e:
        print(f"配置坐标时出错: {e}")
    
    input("\n按Enter键继续...")

def run_system(mode="both"):
    """运行系统"""
    print(f"\n启动系统 - 模式: {mode}")
    
    cmd = [sys.executable, "main.py", "--mode", mode]
    
    try:
        # 检查必要文件
        if not Path("config/default.yaml").exists():
            print("⚠️  配置文件不存在，使用默认配置...")
            create_default_config()
        
        # 运行系统
        subprocess.run(cmd)
    
    except KeyboardInterrupt:
        print("\n系统被中断")
    except Exception as e:
        print(f"运行系统时出错: {e}")

def create_default_config():
    """创建默认配置"""
    import yaml
    
    config = {
        'system': {
            'name': '直播智能助手系统',
            'version': '5.0',
            'mode': 'both'
        },
        'voice': {
            'model': 'data/voice_models/vosk-model-small-cn-0.22',
            'keywords': ['添加商品', '识别商品', '拍照', '停止', '帮助'],
            'sensitivity': 0.8
        },
        'product': {
            'min_matches': 10,
            'match_ratio': 0.75,
            'camera_id': 0
        }
    }
    
    config_dir = Path("config")
    config_dir.mkdir(exist_ok=True)
    
    with open(config_dir / "default.yaml", "w", encoding='utf-8') as f:
        yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
    
    print("✅ 默认配置已创建")

def main():
    """主菜单"""
    while True:
        clear_screen()
        print_banner()
        
        # 系统检查
        py_ok, py_version = check_python_version()
        missing_deps = check_dependencies()
        voice_ok, voice_path = check_voice_model()
        
        print("系统状态:")
        print(f"  Python: {py_version}")
        print(f"  依赖包: {'✅ 完整' if not missing_deps else f'❌ 缺失: {", ".join(missing_deps)}'}")
        print(f"  语音模型: {'✅ 已安装' if voice_ok else '❌ 未安装'}")
        
        print("\n" + "=" * 40)
        print("主菜单:")
        print("1. 🚀 完整启动 (语音 + 商品识别)")
        print("2. 🎤 仅语音模式")
        print("3. 📷 仅商品识别模式")
        print("4. ⚙️  系统设置")
        print("5. 📦 安装依赖")
        print("6. 📥 下载语音模型")
        print("7. 📋 系统信息")
        print("8. ❌ 退出")
        print("=" * 40)
        
        choice = input("\n请选择 (1-8): ").strip()
        
        if choice == "1":
            if not py_ok:
                print("❌ Python版本不符合要求")
                input("按Enter键继续...")
                continue
            if missing_deps:
                print("❌ 依赖包不完整")
                input("按Enter键继续...")
                continue
            run_system("both")
        elif choice == "2":
            run_system("voice")
        elif choice == "3":
            run_system("product")
        elif choice == "4":
            setup_system()
        elif choice == "5":
            install_dependencies()
        elif choice == "6":
            download_voice_model()
        elif choice == "7":
            show_system_info()
        elif choice == "8":
            print("\n再见！")
            break
        else:
            print("❌ 无效选择")
            input("按Enter键继续...")

def show_system_info():
    """显示系统信息"""
    clear_screen()
    print_banner()
    
    import platform
    
    print("系统信息:")
    print("=" * 40)
    print(f"操作系统: {platform.system()} {platform.release()}")
    print(f"Python版本: {platform.python_version()}")
    print(f"Python路径: {sys.executable}")
    print(f"项目目录: {Path.cwd()}")
    
    # 磁盘空间
    import shutil
    total, used, free = shutil.disk_usage(Path.cwd())
    print(f"\n磁盘空间:")
    print(f"  总计: {total // (2**30)} GB")
    print(f"  已用: {used // (2**30)} GB")
    print(f"  可用: {free // (2**30)} GB")
    
    # 文件统计
    image_count = len(list(Path("data/images_material").glob("*.jpg")))
    print(f"\n文件统计:")
    print(f"  商品模板: {image_count} 个")
    
    input("\n按Enter键继续...")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n程序被中断")
    except Exception as e:
        print(f"程序出错: {e}")
        input("按Enter键退出...")