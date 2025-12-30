# install_voice_model_fast.py
"""
快速安装语音模型 - 使用国内镜像加速
"""
import os
import zipfile
import requests
import sys
import time
from tqdm import tqdm

def download_with_progress(url, save_path):
    """带进度条的下载函数"""
    print(f"下载: {url}")
    print(f"保存到: {save_path}")
    
    try:
        # 使用stream方式下载
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()
        
        # 获取文件大小
        total_size = int(response.headers.get('content-length', 0))
        block_size = 1024  # 1KB
        
        # 创建进度条
        progress_bar = tqdm(total=total_size, unit='iB', unit_scale=True, desc="下载进度")
        
        with open(save_path, 'wb') as f:
            for data in response.iter_content(block_size):
                progress_bar.update(len(data))
                f.write(data)
        
        progress_bar.close()
        
        if total_size != 0 and progress_bar.n != total_size:
            print("❌ 下载不完整")
            return False
        
        print("✅ 下载完成")
        return True
        
    except requests.exceptions.Timeout:
        print("❌ 下载超时，请检查网络连接")
        return False
    except requests.exceptions.RequestException as e:
        print(f"❌ 下载失败: {e}")
        return False

def download_voice_model():
    """下载语音模型 - 使用多个源尝试"""
    print("🗣️  下载中文语音识别模型...")
    
    # 多个下载源（主源和备用源）
    sources = [
        # 主源
        "https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip",
        # 备用源1
        "https://github.com/alphacep/vosk-api/releases/download/v0.22/vosk-model-small-cn-0.22.zip",
        # 备用源2 (国内镜像)
        "https://hub.fgit.ml/alphacep/vosk-api/releases/download/v0.22/vosk-model-small-cn-0.22.zip",
    ]
    
    model_dir = "data/voice_models"
    zip_path = os.path.join(model_dir, "vosk-model-small-cn-0.22.zip")
    
    # 创建目录
    os.makedirs(model_dir, exist_ok=True)
    
    # 如果已经有模型文件，跳过下载
    if os.path.exists(os.path.join(model_dir, "vosk-model-small-cn-0.22")):
        print("✅ 语音模型已存在，跳过下载")
        return True
    
    # 如果已经有zip文件，直接解压
    if os.path.exists(zip_path):
        print(f"📦 找到已下载的压缩包: {zip_path}")
        return extract_model(zip_path, model_dir)
    
    print("📡 尝试从多个源下载...")
    
    for i, url in enumerate(sources, 1):
        print(f"\n尝试源 {i}/{len(sources)}: {url}")
        
        try:
            # 测试连接
            test_response = requests.head(url, timeout=5)
            if test_response.status_code != 200:
                print(f"源 {i} 不可用，状态码: {test_response.status_code}")
                continue
            
            print("源可用，开始下载...")
            
            # 下载
            if download_with_progress(url, zip_path):
                # 解压
                return extract_model(zip_path, model_dir)
                
        except Exception as e:
            print(f"源 {i} 失败: {e}")
            continue
    
    print("\n❌ 所有下载源都失败")
    print("\n请手动下载:")
    print("1. 访问: https://alphacephei.com/vosk/models")
    print("2. 下载: vosk-model-small-cn-0.22.zip")
    print(f"3. 解压到: {model_dir}")
    return False

def extract_model(zip_path, model_dir):
    """解压模型文件"""
    print(f"\n📦 解压文件: {zip_path}")
    
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            # 显示解压进度
            file_list = zip_ref.namelist()
            print(f"包含 {len(file_list)} 个文件")
            
            # 创建进度条
            progress_bar = tqdm(total=len(file_list), desc="解压进度")
            
            for file in file_list:
                zip_ref.extract(file, model_dir)
                progress_bar.update(1)
            
            progress_bar.close()
        
        # 检查解压结果
        extracted_dir = os.path.join(model_dir, "vosk-model-small-cn-0.22")
        if os.path.exists(extracted_dir):
            print(f"✅ 模型已解压到: {extracted_dir}")
            
            # 删除zip文件
            os.remove(zip_path)
            print("🗑️  已删除压缩文件")
            
            return True
        else:
            print("❌ 解压后未找到模型目录")
            return False
            
    except zipfile.BadZipFile:
        print("❌ 压缩文件损坏，请重新下载")
        os.remove(zip_path)
        return False
    except Exception as e:
        print(f"❌ 解压失败: {e}")
        return False

def check_dependencies():
    """检查依赖"""
    print("🔧 检查依赖...")
    
    dependencies = [
        ("requests", "requests"),
        ("tqdm", "tqdm"),
        ("vosk", "vosk"),
        ("pyaudio", "pyaudio")
    ]
    
    missing = []
    for package, import_name in dependencies:
        try:
            __import__(import_name)
            print(f"✅ {package} 已安装")
        except ImportError:
            print(f"❌ {package} 未安装")
            missing.append(package)
    
    if missing:
        print(f"\n缺少依赖: {', '.join(missing)}")
        print("安装命令: pip install " + " ".join(missing))
        return False
    
    return True

def main():
    """主函数"""
    print("="*60)
    print("语音模型快速安装脚本")
    print("="*60)
    
    # 检查依赖
    if not check_dependencies():
        print("\n正在安装依赖...")
        for package in ["requests", "tqdm"]:
            os.system(f"pip install {package}")
    
    print()
    
    # 下载模型
    if download_voice_model():
        print("\n" + "="*60)
        print("🎉 安装完成!")
        print("现在可以运行完整版直播助手了:")
        print("python full_assistant.py")
        print("="*60)
    else:
        print("\n" + "="*60)
        print("⚠️  安装失败，请尝试手动安装")
        print("="*60)

if __name__ == "__main__":
    main()