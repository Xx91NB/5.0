# quick_download_model.py
"""
快速下载语音模型 - 使用国内镜像
"""
import os
import requests
import zipfile
import sys

def download_model():
    """下载语音模型"""
    print("🗣️  快速下载语音模型...")
    
    # 国内镜像源
    urls = [
        "https://hub.fgit.ml/alphacep/vosk-api/releases/download/v0.22/vosk-model-small-cn-0.22.zip",
        "https://github.com/alphacep/vosk-api/releases/download/v0.22/vosk-model-small-cn-0.22.zip"
    ]
    
    model_dir = "data/voice_models"
    zip_file = os.path.join(model_dir, "model.zip")
    
    os.makedirs(model_dir, exist_ok=True)
    
    for url in urls:
        print(f"\n尝试从 {url} 下载...")
        
        try:
            # 下载文件
            response = requests.get(url, stream=True, timeout=30)
            total_size = int(response.headers.get('content-length', 0))
            
            if response.status_code == 200:
                with open(zip_file, 'wb') as f:
                    downloaded = 0
                    chunk_size = 8192
                    
                    for data in response.iter_content(chunk_size=chunk_size):
                        downloaded += len(data)
                        f.write(data)
                        
                        # 显示进度
                        done = int(50 * downloaded / total_size)
                        sys.stdout.write(f"\r[{'█' * done}{'░' * (50-done)}] {downloaded/1024/1024:.1f}/{total_size/1024/1024:.1f} MB")
                        sys.stdout.flush()
                
                print(f"\n✅ 下载完成")
                
                # 解压文件
                print("📦 解压文件...")
                with zipfile.ZipFile(zip_file, 'r') as zip_ref:
                    zip_ref.extractall(model_dir)
                
                # 查找解压目录
                for item in os.listdir(model_dir):
                    item_path = os.path.join(model_dir, item)
                    if os.path.isdir(item_path) and "vosk-model" in item:
                        target_path = os.path.join(model_dir, "vosk-model-small-cn-0.22")
                        
                        if item_path != target_path:
                            if os.path.exists(target_path):
                                import shutil
                                shutil.rmtree(target_path)
                            
                            os.rename(item_path, target_path)
                        
                        break
                
                # 删除zip文件
                os.remove(zip_file)
                
                print(f"✅ 模型安装完成: {target_path}")
                return True
                
        except Exception as e:
            print(f"❌ 下载失败: {e}")
            continue
    
    print("\n❌ 所有下载源都失败")
    return False

def main():
    """主函数"""
    print("="*60)
    print("语音模型快速下载")
    print("="*60)
    
    if download_model():
        print("\n🎉 下载成功！")
        print("现在可以运行完整版助手了:")
        print("python complete_assistant.py")
    else:
        print("\n❌ 下载失败")
        print("请手动下载:")
        print("1. 访问: https://alphacephei.com/vosk/models")
        print("2. 下载: vosk-model-small-cn-0.22.zip")
        print("3. 解压到: data/voice_models/vosk-model-small-cn-0.22")
    
    print("="*60)

if __name__ == "__main__":
    main()