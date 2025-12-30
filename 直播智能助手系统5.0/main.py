#!/usr/bin/env python3
"""
直播智能助手系统 5.0 - 主程序入口
"""
import os
import sys
import argparse
import logging
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

def setup_logging():
    """设置日志系统"""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / "system.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger(__name__)

def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='直播智能助手系统 5.0',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  %(prog)s --mode both                     # 完整模式
  %(prog)s --mode voice                    # 仅语音模式
  %(prog)s --mode product --camera 1       # 仅商品识别，使用摄像头1
  %(prog)s --mode screen --debug           # 屏幕模式，开启调试
        """
    )
    
    parser.add_argument('--mode', 
                       choices=['voice', 'product', 'both', 'screen', 'test'],
                       default='both',
                       help='运行模式 (默认: both)')
    
    parser.add_argument('--camera', 
                       type=int, 
                       default=0,
                       help='摄像头ID (默认: 0)')
    
    parser.add_argument('--config',
                       default='config/default.yaml',
                       help='配置文件路径 (默认: config/default.yaml)')
    
    parser.add_argument('--duration',
                       type=int,
                       help='运行时长(秒)')
    
    parser.add_argument('--debug',
                       action='store_true',
                       help='启用调试模式')
    
    parser.add_argument('--no-gui',
                       action='store_true',
                       help='禁用GUI界面')
    
    parser.add_argument('--log-level',
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       default='INFO',
                       help='日志级别 (默认: INFO)')
    
    return parser.parse_args()

def ensure_directories():
    """确保所有必要的目录存在"""
    directories = [
        'config',
        'logs',
        'outputs/screenshots',
        'outputs/matches',
        'outputs/recordings',
        'outputs/reports',
        'data/images_material',
        'data/learned_samples',
        'data/voice_models',
        'data/config_backup',
        'data/temp',
        'core/product_recognition',
        'core/voice_recognition',
        'integration',
        'managers',
        'utils',
        'docs'
    ]
    
    for dir_path in directories:
        Path(dir_path).mkdir(parents=True, exist_ok=True)

def show_banner():
    """显示系统横幅"""
    banner = """
    ╔══════════════════════════════════════════════════╗
    ║                直播智能助手系统 5.0               ║
    ║          Intelligent Live Assistant System       ║
    ╚══════════════════════════════════════════════════╝
    
    🎯 功能特色:
    • 🎤 智能语音识别 (Vosk引擎)
    • 📷 实时商品识别 (OpenCV)
    • 🤖 自动化操作控制
    • 📊 数据分析与报告
    
    🚀 正在启动系统...
    """
    print(banner)

def main():
    """主函数"""
    # 设置日志
    logger = setup_logging()
    
    # 解析参数
    args = parse_arguments()
    
    # 设置日志级别
    logging.getLogger().setLevel(getattr(logging, args.log_level))
    
    # 确保目录存在
    ensure_directories()
    
    # 显示横幅
    show_banner()
    
    logger.info(f"系统启动 - 模式: {args.mode}, 摄像头: {args.camera}")
    
    try:
        # 导入系统协调器
        from integration.orchestrator import SystemOrchestrator
        
        # 创建协调器实例
        orchestrator = SystemOrchestrator(
            mode=args.mode,
            config_path=args.config,
            camera_id=args.camera,
            debug=args.debug,
            no_gui=args.no_gui
        )
        
        # 初始化系统
        if not orchestrator.initialize():
            logger.error("系统初始化失败")
            return 1
        
        # 显示系统状态
        status = orchestrator.get_status()
        logger.info(f"系统状态: {status}")
        
        print("\n" + "=" * 60)
        print("          系统已就绪，开始运行!")
        print("=" * 60)
        
        # 运行系统
        orchestrator.run(duration=args.duration)
        
        # 获取运行报告
        report = orchestrator.get_report()
        
        # 显示报告
        print("\n" + "=" * 60)
        print("              运行报告")
        print("=" * 60)
        
        if report:
            print(f"运行时长: {report.get('run_time', 'N/A')}")
            print(f"处理帧数: {report.get('frames_processed', 0)}")
            print(f"语音命令: {report.get('voice_commands', 0)}")
            print(f"商品识别: {report.get('products_detected', 0)}")
            print(f"学习次数: {report.get('learning_count', 0)}")
        
        print("=" * 60)
        
        logger.info("系统正常关闭")
        return 0
        
    except KeyboardInterrupt:
        print("\n\n系统被用户中断")
        logger.info("用户中断系统运行")
        return 130
        
    except Exception as e:
        print(f"\n系统运行出错: {e}")
        logger.error(f"系统运行出错: {e}", exc_info=True)
        return 1

if __name__ == "__main__":
    sys.exit(main())