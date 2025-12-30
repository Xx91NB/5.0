#!/usr/bin/env python3
"""
系统完整性检测脚本
检查多模态直播助手系统的所有组件
"""
import os
import sys
import json
import yaml
import importlib
import subprocess
import pkg_resources
from pathlib import Path
from typing import Dict, List, Tuple

class SystemChecker:
    """系统完整性检查器"""
    
    # 必需的文件结构
    REQUIRED_DIRS = [
        "config",
        "core",
        "core/product_recognition",
        "core/voice_recognition",
        "integration",
        "managers",
        "utils",
        "data/images_material",
        "data/voice_models",
        "outputs",
        "logs",
        "scripts"
    ]
    
    # 必需的文件
    REQUIRED_FILES = {
        "config": [
            "default.yaml",
            "enhanced_config.yaml",
            "voice_config.ini",
            "product_config.ini",
            "calibration.yaml"
        ],
        "core/product_recognition": [
            "__init__.py",
            "detector.py"
        ],
        "core/voice_recognition": [
            "__init__.py",
            "listener.py",
            "vosk_engine.py"
        ],
        "integration": [
            "__init__.py",
            "orchestrator.py"
        ],
        "root": [
            "main.py",
            "run.py",
            "enhanced_main.py",
            "enhanced_orchestrator.py",
            "multi_modal_matcher.py",
            "video_preprocessor.py",
            "requirements.txt",
            "README.md"
        ]
    }
    
    # 必需的Python包
    REQUIRED_PACKAGES = [
        "opencv-python",
        "numpy",
        "pyyaml",
        "pillow",
        "vosk",
        "pyaudio",
        "pyautogui",
        "pandas",
        "requests",
        "flask"
    ]
    
    def __init__(self):
        self.root_dir = Path.cwd()
        self.issues = []
        self.warnings = []
        self.successes = []
        
    def run_full_check(self):
        """运行完整检查"""
        print("🔍 开始系统完整性检查...")
        print("=" * 60)
        
        # 1. 检查目录结构
        self._check_directories()
        
        # 2. 检查文件
        self._check_files()
        
        # 3. 检查Python包
        self._check_packages()
        
        # 4. 检查语音模型
        self._check_voice_model()
        
        # 5. 检查配置文件
        self._check_config_files()
        
        # 6. 检查代码语法
        self._check_code_syntax()
        
        # 7. 生成报告
        self._generate_report()
        
    def _check_directories(self):
        """检查目录结构"""
        print("\n📁 检查目录结构...")
        
        for dir_path in self.REQUIRED_DIRS:
            full_path = self.root_dir / dir_path
            if full_path.exists():
                self.successes.append(f"目录: {dir_path}")
            else:
                self.issues.append(f"缺失目录: {dir_path}")
                
                # 询问是否创建
                create = input(f"  是否创建目录 '{dir_path}'? (y/n): ").lower()
                if create == 'y':
                    full_path.mkdir(parents=True, exist_ok=True)
                    self.successes.append(f"已创建目录: {dir_path}")
    
    def _check_files(self):
        """检查文件"""
        print("\n📄 检查文件...")
        
        # 检查根目录文件
        for file_name in self.REQUIRED_FILES.get("root", []):
            file_path = self.root_dir / file_name
            if file_path.exists():
                self.successes.append(f"文件: {file_name}")
                
                # 检查文件大小
                if file_path.stat().st_size == 0:
                    self.warnings.append(f"空文件: {file_name}")
            else:
                self.issues.append(f"缺失文件: {file_name}")
        
        # 检查配置文件
        for file_name in self.REQUIRED_FILES.get("config", []):
            file_path = self.root_dir / "config" / file_name
            if file_path.exists():
                self.successes.append(f"配置文件: {file_name}")
            else:
                self.issues.append(f"缺失配置文件: {file_name}")
        
        # 检查核心模块文件
        for module, files in self.REQUIRED_FILES.items():
            if module not in ["config", "root"]:
                for file_name in files:
                    file_path = self.root_dir / module / file_name
                    if file_path.exists():
                        self.successes.append(f"代码文件: {module}/{file_name}")
                    else:
                        self.issues.append(f"缺失代码文件: {module}/{file_name}")
    
    def _check_packages(self):
        """检查Python包"""
        print("\n📦 检查Python包...")
        
        missing_packages = []
        installed_packages = {pkg.key: pkg.version for pkg in pkg_resources.working_set}
        
        for package in self.REQUIRED_PACKAGES:
            if package.lower() in installed_packages:
                version = installed_packages[package.lower()]
                self.successes.append(f"包: {package} ({version})")
            else:
                missing_packages.append(package)
                self.issues.append(f"缺失包: {package}")
        
        if missing_packages:
            print(f"\n⚠️  缺少 {len(missing_packages)} 个包")
            install = input("是否自动安装? (y/n): ").lower()
            if install == 'y':
                self._install_packages(missing_packages)
    
    def _install_packages(self, packages):
        """安装缺少的包"""
        print(f"安装: {', '.join(packages)}")
        
        # 尝试使用pip安装
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install"] + packages)
            print("✅ 安装完成!")
            
            # 重新检查
            for package in packages:
                self.successes.append(f"已安装包: {package}")
            
            # 从issues中移除
            self.issues = [issue for issue in self.issues 
                          if not any(pkg in issue for pkg in packages)]
            
        except subprocess.CalledProcessError as e:
            print(f"❌ 安装失败: {e}")
    
    def _check_voice_model(self):
        """检查语音模型"""
        print("\n🎤 检查语音模型...")
        
        model_paths = [
            "vosk-model-small-cn-0.22",
            "data/voice_models/vosk-model-small-cn-0.22",
            self.root_dir / "data" / "voice_models" / "vosk-model-small-cn-0.22"
        ]
        
        found = False
        for path in model_paths:
            if Path(path).exists():
                self.successes.append(f"语音模型: {path}")
                found = True
                break
        
        if not found:
            self.issues.append("缺失语音模型: vosk-model-small-cn-0.22")
            print("\n⚠️  未找到语音模型")
            print("请下载: https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip")
            
            download = input("是否尝试自动下载? (y/n): ").lower()
            if download == 'y':
                self._download_voice_model()
    
    def _download_voice_model(self):
        """下载语音模型"""
        print("下载语音模型...")
        
        try:
            import requests
            import zipfile
            
            url = "https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip"
            model_dir = self.root_dir / "data" / "voice_models"
            model_dir.mkdir(parents=True, exist_ok=True)
            
            # 下载
            print("正在下载...")
            response = requests.get(url, stream=True)
            total_size = int(response.headers.get('content-length', 0))
            
            zip_path = model_dir / "model.zip"
            with open(zip_path, 'wb') as f:
                for data in response.iter_content(chunk_size=1024):
                    f.write(data)
            
            # 解压
            print("解压文件...")
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(model_dir)
            
            # 清理
            zip_path.unlink()
            
            self.successes.append("已下载语音模型")
            print("✅ 语音模型下载完成!")
            
        except Exception as e:
            print(f"❌ 下载失败: {e}")
            print("请手动下载并解压到 data/voice_models/")
    
    def _check_config_files(self):
        """检查配置文件"""
        print("\n⚙️  检查配置文件...")
        
        # 检查default.yaml
        default_yaml = self.root_dir / "config" / "default.yaml"
        if default_yaml.exists():
            try:
                with open(default_yaml, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                
                required_sections = ['system', 'voice_recognition', 'product_recognition']
                for section in required_sections:
                    if section in config:
                        self.successes.append(f"配置文件包含: {section}")
                    else:
                        self.warnings.append(f"配置文件缺少: {section}")
            
            except Exception as e:
                self.warnings.append(f"配置文件解析错误: {e}")
        
        # 检查INI配置文件
        ini_files = ["voice_config.ini", "product_config.ini"]
        for ini_file in ini_files:
            ini_path = self.root_dir / "config" / ini_file
            if ini_path.exists():
                self.successes.append(f"INI配置: {ini_file}")
            else:
                self.warnings.append(f"缺少INI配置: {ini_file}")
        
        # 创建缺失的配置文件
        if self.warnings:
            create = input("是否创建缺失的配置文件? (y/n): ").lower()
            if create == 'y':
                self._create_missing_configs()
    
    def _create_missing_configs(self):
        """创建缺失的配置文件"""
        config_dir = self.root_dir / "config"
        config_dir.mkdir(exist_ok=True)
        
        # 创建default.yaml
        default_yaml = config_dir / "default.yaml"
        if not default_yaml.exists():
            default_config = {
                'system': {
                    'name': '直播智能助手系统',
                    'version': '5.0',
                    'default_mode': 'both',
                    'debug_mode': False,
                    'auto_save': True
                },
                'voice_recognition': {
                    'keywords': ['添加商品', '识别商品', '拍照', '停止', '帮助']
                },
                'product_recognition': {
                    'camera_id': 0,
                    'min_matches': 10,
                    'match_ratio': 0.75
                }
            }
            
            with open(default_yaml, 'w', encoding='utf-8') as f:
                yaml.dump(default_config, f, default_flow_style=False, allow_unicode=True)
            self.successes.append("已创建 default.yaml")
        
        # 创建INI配置文件
        ini_configs = {
            'voice_config.ini': {
                'voice_settings': {
                    'model_path': 'data/voice_models/vosk-model-small-cn-0.22',
                    'sample_rate': '16000',
                    'sensitivity': '0.8',
                    'command_cooldown': '2.0'
                }
            },
            'product_config.ini': {
                'detector_settings': {
                    'nfeatures': '1000',
                    'min_matches': '10',
                    'match_ratio': '0.75'
                }
            }
        }
        
        for filename, config in ini_configs.items():
            ini_path = config_dir / filename
            if not ini_path.exists():
                with open(ini_path, 'w', encoding='utf-8') as f:
                    for section, options in config.items():
                        f.write(f"[{section}]\n")
                        for key, value in options.items():
                            f.write(f"{key} = {value}\n")
                        f.write("\n")
                self.successes.append(f"已创建 {filename}")
    
    def _check_code_syntax(self):
        """检查代码语法"""
        print("\n📝 检查代码语法...")
        
        # 检查Python文件
        python_files = []
        for root, dirs, files in os.walk(self.root_dir):
            for file in files:
                if file.endswith('.py') and '__pycache__' not in root:
                    python_files.append(Path(root) / file)
        
        # 抽样检查几个重要文件
        important_files = [
            self.root_dir / "main.py",
            self.root_dir / "enhanced_main.py",
            self.root_dir / "enhanced_orchestrator.py",
            self.root_dir / "core" / "product_recognition" / "detector.py",
            self.root_dir / "core" / "voice_recognition" / "listener.py"
        ]
        
        for py_file in important_files:
            if py_file.exists():
                try:
                    # 尝试导入以检查语法
                    import ast
                    with open(py_file, 'r', encoding='utf-8') as f:
                        ast.parse(f.read())
                    self.successes.append(f"语法检查通过: {py_file.name}")
                except SyntaxError as e:
                    self.issues.append(f"语法错误: {py_file.name} (第{e.lineno}行: {e.msg})")
            else:
                self.warnings.append(f"未检查: {py_file.name} (文件不存在)")
    
    def _generate_report(self):
        """生成检查报告"""
        print("\n" + "=" * 60)
        print("📊 系统完整性检查报告")
        print("=" * 60)
        
        # 显示成功项
        if self.successes:
            print(f"\n✅ 成功项 ({len(self.successes)}):")
            for success in self.successes[:10]:  # 只显示前10个
                print(f"  {success}")
            if len(self.successes) > 10:
                print(f"  ... 还有 {len(self.successes) - 10} 个成功项")
        
        # 显示警告
        if self.warnings:
            print(f"\n⚠️  警告 ({len(self.warnings)}):")
            for warning in self.warnings:
                print(f"  {warning}")
        
        # 显示问题
        if self.issues:
            print(f"\n❌ 问题 ({len(self.issues)}):")
            for issue in self.issues:
                print(f"  {issue}")
        
        # 总结
        print("\n" + "=" * 60)
        print("总结:")
        print(f"  总计检查项: {len(self.successes) + len(self.warnings) + len(self.issues)}")
        print(f"  成功: {len(self.successes)}")
        print(f"  警告: {len(self.warnings)}")
        print(f"  问题: {len(self.issues)}")
        
        if not self.issues:
            print("\n🎉 系统完整性检查通过！")
            print("可以正常运行系统。")
        else:
            print("\n⚠️  存在需要修复的问题")
            print("请先解决上述问题再运行系统。")
        
        # 保存报告到文件
        report_data = {
            'timestamp': str(Path.cwd()),
            'successes': self.successes,
            'warnings': self.warnings,
            'issues': self.issues,
            'summary': {
                'total': len(self.successes) + len(self.warnings) + len(self.issues),
                'success': len(self.successes),
                'warnings': len(self.warnings),
                'issues': len(self.issues)
            }
        }
        
        report_file = self.root_dir / "system_check_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n📄 详细报告已保存到: {report_file}")
    
    def check_specific_file(self, file_path: str) -> Dict:
        """检查特定文件"""
        file_info = {}
        full_path = self.root_dir / file_path
        
        if full_path.exists():
            # 检查文件大小
            size = full_path.stat().st_size
            file_info['exists'] = True
            file_info['size'] = size
            file_info['empty'] = size == 0
            
            # 检查Python文件的语法
            if file_path.endswith('.py'):
                try:
                    import ast
                    with open(full_path, 'r', encoding='utf-8') as f:
                        ast.parse(f.read())
                    file_info['syntax'] = 'valid'
                except SyntaxError as e:
                    file_info['syntax'] = f'invalid: {e}'
            
            # 检查配置文件格式
            if file_path.endswith(('.yaml', '.yml')):
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        yaml.safe_load(f)
                    file_info['format'] = 'valid_yaml'
                except Exception as e:
                    file_info['format'] = f'invalid: {e}'
            
            elif file_path.endswith('.json'):
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        json.load(f)
                    file_info['format'] = 'valid_json'
                except Exception as e:
                    file_info['format'] = f'invalid: {e}'
        else:
            file_info['exists'] = False
        
        return file_info


def quick_check():
    """快速检查"""
    print("🚀 快速系统检查")
    print("=" * 40)
    
    checker = SystemChecker()
    
    # 1. 检查关键文件
    key_files = [
        "main.py",
        "enhanced_main.py",
        "enhanced_orchestrator.py",
        "config/default.yaml",
        "core/product_recognition/detector.py",
        "core/voice_recognition/listener.py"
    ]
    
    print("\n📄 关键文件检查:")
    for file in key_files:
        info = checker.check_specific_file(file)
        if info.get('exists'):
            print(f"  ✅ {file}")
        else:
            print(f"  ❌ {file} (缺失)")
    
    # 2. 检查Python环境
    print("\n🐍 Python环境检查:")
    print(f"  Python版本: {sys.version}")
    
    # 3. 检查摄像头
    print("\n📷 摄像头检查:")
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            print("  ✅ 摄像头可用")
            cap.release()
        else:
            print("  ❌ 摄像头不可用")
    except ImportError:
        print("  ⚠️  OpenCV未安装")
    
    # 4. 检查语音模型
    print("\n🎤 语音模型检查:")
    model_paths = [
        "vosk-model-small-cn-0.22",
        "data/voice_models/vosk-model-small-cn-0.22"
    ]
    
    found = False
    for path in model_paths:
        if Path(path).exists():
            print(f"  ✅ 语音模型: {path}")
            found = True
            break
    
    if not found:
        print("  ❌ 语音模型未找到")
    
    print("\n" + "=" * 40)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='系统完整性检查工具')
    parser.add_argument('--mode', choices=['full', 'quick', 'file'], 
                       default='full', help='检查模式')
    parser.add_argument('--file', help='检查特定文件')
    
    args = parser.parse_args()
    
    if args.mode == 'quick':
        quick_check()
    elif args.mode == 'file' and args.file:
        checker = SystemChecker()
        info = checker.check_specific_file(args.file)
        print(f"文件检查结果: {args.file}")
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        checker = SystemChecker()
        checker.run_full_check()


if __name__ == "__main__":
    main()