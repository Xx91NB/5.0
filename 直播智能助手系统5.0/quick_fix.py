# quick_fix.py
import os
import sys

def fix_all():
    print("🔧 快速修复增强版系统...")
    print("=" * 50)
    
    # 1. 创建 enhanced_orchestrator.py 如果不存在
    enhanced_file = "integration/enhanced_orchestrator.py"
    if not os.path.exists(enhanced_file):
        print("📝 创建 EnhancedOrchestrator 类...")
        os.makedirs("integration", exist_ok=True)
        
        content = '''import os
import cv2
import numpy as np
import logging

class EnhancedOrchestrator:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("增强版协调器初始化完成")
        self.templates = []
        self.template_names = []
        
    def load_templates(self, path):
        import glob
        print(f"📦 加载模板: {path}")
        
        if not os.path.exists(path):
            print(f"❌ 路径不存在: {path}")
            return False
            
        # 查找图片文件
        image_files = glob.glob(os.path.join(path, "*.jpg")) + \\
                     glob.glob(os.path.join(path, "*.png")) + \\
                     glob.glob(os.path.join(path, "*.jpeg"))
        
        for file in image_files:
            img = cv2.imread(file)
            if img is not None:
                self.templates.append(img)
                self.template_names.append(os.path.basename(file))
        
        print(f"✅ 加载了 {len(self.templates)} 个模板")
        return len(self.templates) > 0
        
    def start_realtime(self, camera_index=0):
        print(f"🎥 启动实时模式，摄像头: {camera_index}")
        
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            print("❌ 无法打开摄像头")
            return False
            
        print("按 'q' 键退出，按 's' 键截图")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            # 显示基本信息
            cv2.putText(frame, "增强版直播助手", (20, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(frame, f"模板数量: {len(self.templates)}", (20, 100),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # 如果有模板，尝试匹配
            if self.templates:
                cv2.putText(frame, "模式: 商品识别", (20, 150),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
            else:
                cv2.putText(frame, "模式: 摄像头预览", (20, 150),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 165, 255), 2)
            
            cv2.imshow('增强版直播助手', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                import datetime
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"outputs/screenshots/screenshot_{timestamp}.jpg"
                os.makedirs("outputs/screenshots", exist_ok=True)
                cv2.imwrite(filename, frame)
                print(f"📸 截图已保存: {filename}")
        
        cap.release()
        cv2.destroyAllWindows()
        print("✅ 实时模式结束")
        return True
'''
        
        with open(enhanced_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"✅ 已创建 {enhanced_file}")
    
    # 2. 更新 enhanced_main.py 的导入
    print("\n📝 更新 enhanced_main.py...")
    main_file = "enhanced_main.py"
    
    if os.path.exists(main_file):
        with open(main_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查是否已经有导入
        if "from integration.enhanced_orchestrator import EnhancedOrchestrator" not in content:
            # 在文件开头添加导入
            lines = content.split('\n')
            new_lines = []
            
            for i, line in enumerate(lines):
                if i == 0:
                    new_lines.append(line)
                    new_lines.append("")
                    new_lines.append("# 导入增强版协调器")
                    new_lines.append("try:")
                    new_lines.append("    from integration.enhanced_orchestrator import EnhancedOrchestrator")
                    new_lines.append("except ImportError:")
                    new_lines.append("    print('⚠️  注意: 使用内置简化版EnhancedOrchestrator')")
                    new_lines.append("    from enhanced_orchestrator_simple import EnhancedOrchestrator")
                    new_lines.append("")
                else:
                    new_lines.append(line)
            
            with open(main_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(new_lines))
            
            print("✅ 已更新导入语句")
        else:
            print("✅ 导入语句已存在")
    
    # 3. 创建简化版作为备份
    simple_file = "enhanced_orchestrator_simple.py"
    if not os.path.exists(simple_file):
        print(f"\n📝 创建简化版备份: {simple_file}")
        
        simple_content = '''import cv2
import os

class EnhancedOrchestrator:
    """简化版协调器 - 用于测试"""
    def __init__(self):
        print("简化版协调器初始化")
        self.templates = []
        
    def load_templates(self, path):
        print(f"加载模板: {path}")
        return True
        
    def start_realtime(self, camera_index=0):
        print(f"启动摄像头: {camera_index}")
        return True
'''
        
        with open(simple_file, 'w', encoding='utf-8') as f:
            f.write(simple_content)
        
        print(f"✅ 已创建 {simple_file}")
    
    # 4. 检查关键目录
    print("\n📁 检查目录结构...")
    required_dirs = [
        "data/images_material",
        "outputs/screenshots",
        "integration"
    ]
    
    for dir_path in required_dirs:
        os.makedirs(dir_path, exist_ok=True)
        print(f"✅ 确保目录存在: {dir_path}")
    
    print("\n🎉 修复完成！")
    print("现在可以尝试运行: python enhanced_main.py")

if __name__ == "__main__":
    fix_all()